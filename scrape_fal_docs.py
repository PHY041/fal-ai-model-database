import os
import json
import requests
import sys

# Configuration
DATA_FILE = 'data/fal_model_lookup.json'
OUTPUT_BASE_DIR = 'scraped_docs'

# Target models to scrape
TARGET_MODELS = [
    "fal-ai/nano-banana-pro/edit",
    "xai/grok-imagine-image/edit"
]

def load_model_data():
    """Load the local database of models to find categories."""
    if not os.path.exists(DATA_FILE):
        print(f"Error: {DATA_FILE} not found. Please run 'python fal_models.py refresh' first.")
        return {}
    
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading data file: {e}")
        return {}

def ensure_dir(directory):
    """Create directory if it doesn't exist."""
    if not os.path.exists(directory):
        os.makedirs(directory)

def save_file(path, content, is_json=False):
    """Save content to file, formatting JSON if needed."""
    try:
        with open(path, 'w', encoding='utf-8') as f:
            if is_json and isinstance(content, (dict, list)):
                json.dump(content, f, indent=2)
            elif is_json and isinstance(content, str):
                # Try to parse string as JSON to reformat it pretty
                try:
                    parsed = json.loads(content)
                    json.dump(parsed, f, indent=2)
                except:
                    f.write(content)
            else:
                f.write(content)
        print(f"  Saved: {path}")
    except Exception as e:
        print(f"  Error saving {path}: {e}")

def scrape_model_docs(model_id, model_data):
    """
    Scrape documentation for a single model.
    1. Fetches llms.txt
    2. Fetches openapi.json
    3. Saves to Category/model_id/ folder
    """
    print(f"Processing: {model_id}...")
    
    # Determine Category
    # If the model is in our DB, use its category. Otherwise default to 'unknown_category'
    info = model_data.get(model_id)
    category = info.get('category', 'unknown_category') if info else 'unknown_category'
    
    # Create Output Path: scraped_docs/{category}/{model_id}/
    # Note: model_id often contains slashes (e.g. fal-ai/foo), which creates nested folders naturally.
    output_dir = os.path.join(OUTPUT_BASE_DIR, category, model_id)
    ensure_dir(output_dir)
    
    # --- Task 1: Fetch LLM Docs (Markdown/Txt) ---
    llm_url = f"https://fal.ai/models/{model_id}/llms.txt"
    try:
        resp = requests.get(llm_url)
        if resp.status_code == 200:
            save_file(os.path.join(output_dir, "llms.txt"), resp.text)
        else:
            print(f"  Failed to fetch llms.txt (Status: {resp.status_code})")
    except Exception as e:
        print(f"  Error fetching llms.txt: {e}")

    # --- Task 2: Fetch OpenAPI JSON ---
    openapi_url = f"https://fal.ai/api/openapi/queue/openapi.json?endpoint_id={model_id}"
    try:
        resp = requests.get(openapi_url)
        if resp.status_code == 200:
            # We treat this as text initially but save_file handles the pretty printing
            save_file(os.path.join(output_dir, "openapi.json"), resp.text, is_json=True)
        else:
            print(f"  Failed to fetch openapi.json (Status: {resp.status_code})")
    except Exception as e:
        print(f"  Error fetching openapi.json: {e}")

def main():
    # Load database for category lookup
    print("Loading model database...")
    db = load_model_data()
    
    if not db:
        print("Warning: Database empty or missing. All models will go to 'unknown_category'.")

    # Run scraper for defined targets
    print(f"Starting scrape for {len(TARGET_MODELS)} models...")
    for model_id in TARGET_MODELS:
        scrape_model_docs(model_id, db)
        
    print("\nDone.")

if __name__ == "__main__":
    main()
