#!/usr/bin/env python3
"""
fal.ai Models MCP Server
========================
Provides tools for Claude to lookup and search fal.ai models.

Tools:
- search_fal_models: Search by keyword
- get_fal_model: Get info for specific model
- list_fal_category: List models in a category
- refresh_fal_models: Re-crawl fal.ai for latest data
"""

import json
import urllib.request
import ssl
import time
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# Initialize MCP server
mcp = FastMCP("fal-ai-models")

DATA_FILE = Path(__file__).parent / "data" / "fal_model_lookup.json"

CATEGORIES = [
    "3d-to-3d", "audio-to-audio", "audio-to-text", "audio-to-video",
    "image-to-3d", "image-to-image", "image-to-json", "image-to-video",
    "json", "llm", "speech-to-speech", "speech-to-text", "text-to-3d",
    "text-to-audio", "text-to-image", "text-to-json", "text-to-speech",
    "text-to-text", "text-to-video", "training", "unknown",
    "video-to-audio", "video-to-text", "video-to-video", "vision"
]

def load_models():
    if DATA_FILE.exists():
        with open(DATA_FILE) as f:
            return json.load(f)
    return {}

MODELS = load_models()

@mcp.tool()
def search_fal_models(query: str, limit: int = 10) -> str:
    """
    Search fal.ai models by keyword.
    Searches model_id, title, and description.
    
    Args:
        query: Search keyword (e.g., "video generation", "flux", "upscale")
        limit: Max results to return (default 10)
    
    Returns:
        Matching models with their api_docs URLs
    """
    q = query.lower()
    results = []
    for model_id, info in MODELS.items():
        if (q in model_id.lower() or 
            q in info.get("title", "").lower() or 
            q in info.get("description", "").lower() or
            any(q in tag.lower() for tag in info.get("tags", []))):
            results.append({
                "model_id": model_id,
                "title": info.get("title"),
                "category": info.get("category"),
                "api_docs": info.get("api_docs"),
                "pricing": info.get("pricing")
            })
        if len(results) >= limit:
            break
    
    if not results:
        return f"No models found for '{query}'. Try different keywords."
    
    return json.dumps(results, indent=2)

@mcp.tool()
def get_fal_model(model_id: str) -> str:
    """
    Get detailed info for a specific fal.ai model.
    
    Args:
        model_id: The model ID (e.g., "fal-ai/flux/dev", "fal-ai/kling-video/v2.5-turbo/pro/image-to-video")
    
    Returns:
        Model info including api_docs URL, pricing, description
    """
    info = MODELS.get(model_id)
    if not info:
        # Try partial match
        matches = [k for k in MODELS.keys() if model_id.lower() in k.lower()]
        if matches:
            return f"Model '{model_id}' not found. Did you mean: {', '.join(matches[:5])}"
        return f"Model '{model_id}' not found."
    
    return json.dumps({"model_id": model_id, **info}, indent=2)

@mcp.tool()
def list_fal_category(category: str, limit: int = 20) -> str:
    """
    List fal.ai models in a specific category.
    
    Args:
        category: Category name (e.g., "text-to-image", "image-to-video", "text-to-speech")
        limit: Max results to return (default 20)
    
    Available categories:
        text-to-image, image-to-video, text-to-video, image-to-image,
        video-to-video, text-to-speech, text-to-audio, image-to-3d,
        training, vision, audio-to-audio, audio-to-video, 3d-to-3d, etc.
    
    Returns:
        Models in that category with api_docs URLs
    """
    results = []
    for model_id, info in MODELS.items():
        if info.get("category") == category:
            results.append({
                "model_id": model_id,
                "title": info.get("title"),
                "api_docs": info.get("api_docs"),
                "pricing": info.get("pricing")
            })
        if len(results) >= limit:
            break
    
    if not results:
        return f"No models in category '{category}'. Available: {', '.join(CATEGORIES)}"
    
    return json.dumps({"category": category, "count": len(results), "models": results}, indent=2)

@mcp.tool()
def get_fal_categories() -> str:
    """
    Get all available fal.ai model categories with counts.
    
    Returns:
        List of categories and model counts
    """
    counts = {}
    for info in MODELS.values():
        cat = info.get("category", "unknown")
        counts[cat] = counts.get(cat, 0) + 1
    
    sorted_cats = sorted(counts.items(), key=lambda x: -x[1])
    return json.dumps({"total_models": len(MODELS), "categories": dict(sorted_cats)}, indent=2)

@mcp.tool()
def refresh_fal_models() -> str:
    """
    Re-crawl fal.ai to get the latest model list.
    Takes about 5 seconds.
    
    Returns:
        Summary of refreshed data
    """
    global MODELS
    
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    all_models = {}
    errors = []
    
    for cat in CATEGORIES:
        url = f"https://fal.ai/api/models?limit=500&categories={cat}"
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, context=ssl_context, timeout=30) as response:
                data = json.loads(response.read().decode())
                for m in data.get('items', []):
                    model_id = m.get('id')
                    if model_id and model_id not in all_models:
                        all_models[model_id] = {
                            'title': m.get('title', ''),
                            'category': m.get('category', ''),
                            'description': m.get('shortDescription', ''),
                            'api_docs': f"https://fal.ai/models/{model_id}/api",
                            'pricing': m.get('pricingInfoOverride') or m.get('billingMessage') or None,
                            'tags': m.get('tags', [])
                        }
        except Exception as e:
            errors.append(f"{cat}: {e}")
        time.sleep(0.1)
    
    MODELS = all_models
    
    with open(DATA_FILE, 'w') as f:
        json.dump(all_models, f, indent=2, ensure_ascii=False)
    
    return json.dumps({
        "status": "success",
        "total_models": len(all_models),
        "errors": errors if errors else None
    }, indent=2)

if __name__ == "__main__":
    mcp.run()
