"""
fal.ai Model Lookup & Crawler - 1,094 models
============================================

Usage:
    from fal_models import get_model, search, refresh_models, FAL_MODELS
    
    # Lookup
    info = get_model("fal-ai/flux/dev")
    print(info["api_docs"])  # https://fal.ai/models/fal-ai/flux/dev/api
    
    # Search
    results = search("video generation")
    
    # Refresh data from fal.ai (re-crawl)
    refresh_models()
"""

import json
import urllib.request
import ssl
import time
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "fal_model_lookup.json"

# Load existing data
def _load():
    if DATA_FILE.exists():
        with open(DATA_FILE) as f:
            return json.load(f)
    return {}

FAL_MODELS = _load()

# ============== LOOKUP FUNCTIONS ==============

def get_model(model_id: str) -> dict:
    """Get info for a specific model ID."""
    return FAL_MODELS.get(model_id, {})

def get_api_docs(model_id: str) -> str:
    """Get API documentation URL."""
    return f"https://fal.ai/models/{model_id}/api"

def list_by_category(category: str) -> list:
    """List all models in a category."""
    return [{"model_id": k, **v} for k, v in FAL_MODELS.items() if v.get("category") == category]

def search(query: str) -> list:
    """Search models by title, description, or model_id."""
    q = query.lower()
    return [{"model_id": k, **v} for k, v in FAL_MODELS.items()
            if q in k.lower() or q in v.get("title", "").lower() or q in v.get("description", "").lower()]

def get_categories() -> list:
    """Get all available categories."""
    return list(set(v.get("category") for v in FAL_MODELS.values()))

# ============== CRAWLER FUNCTION ==============

CATEGORIES = [
    "3d-to-3d", "audio-to-audio", "audio-to-text", "audio-to-video",
    "image-to-3d", "image-to-image", "image-to-json", "image-to-video",
    "json", "llm", "speech-to-speech", "speech-to-text", "text-to-3d",
    "text-to-audio", "text-to-image", "text-to-json", "text-to-speech",
    "text-to-text", "text-to-video", "training", "unknown",
    "video-to-audio", "video-to-text", "video-to-video", "vision"
]

def refresh_models(save=True, verbose=True):
    """
    Re-crawl fal.ai to get latest models.
    Uses their internal API, queries by category to avoid pagination issues.
    """
    global FAL_MODELS
    
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    all_models = {}
    
    for cat in CATEGORIES:
        url = f"https://fal.ai/api/models?limit=500&categories={cat}"
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, context=ssl_context, timeout=30) as response:
                data = json.loads(response.read().decode())
                items = data.get('items', [])
                for m in items:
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
                if verbose:
                    print(f"✓ {cat}: {len(items)} models (total: {len(all_models)})")
        except Exception as e:
            if verbose:
                print(f"✗ {cat}: {e}")
        time.sleep(0.1)
    
    FAL_MODELS = all_models
    
    if save:
        with open(DATA_FILE, 'w') as f:
            json.dump(all_models, f, indent=2, ensure_ascii=False)
        if verbose:
            print(f"\n✅ Saved {len(all_models)} models to {DATA_FILE}")
    
    return all_models

# ============== CLI ==============

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "refresh":
        refresh_models()
    else:
        print(f"fal.ai Models: {len(FAL_MODELS)} loaded")
        print(f"Categories: {len(get_categories())}")
        print("\nUsage:")
        print("  python fal_models.py refresh    # Re-crawl fal.ai")
        print("\nOr import in Python:")
        print("  from fal_models import get_model, search, refresh_models")
