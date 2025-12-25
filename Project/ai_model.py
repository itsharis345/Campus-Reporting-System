import json
import os
import time
from huggingface_hub import InferenceClient

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, 'data_users.json')
REPORTS_FILE = os.path.join(BASE_DIR, 'data_reports.json')

# Model configurations
SUMMARIZATION_MODELS = ["facebook/bart-large-cnn", "sshleifer/distilbart-cnn-12-6"]
CLASSIFICATION_MODEL = "facebook/bart-large-mnli"
REQUEST_TIMEOUT = 30

# --- HUGGING FACE API SETUP ---
HF_API_KEY = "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"  # Your key
client = InferenceClient(token=HF_API_KEY)

# --- JSON HELPERS (Your original functions) ---
def load_json(filename):
    if not os.path.exists(filename): return []
    try:
        with open(filename, 'r') as f: return json.load(f)
    except: return []

def save_json(filename, data):
    with open(filename, 'w') as f: json.dump(data, f, indent=4)

def load_users(): return load_json(USERS_FILE)
def save_users(users): save_json(USERS_FILE, users)
def load_reports(): return load_json(REPORTS_FILE)
def save_reports(reports): save_json(REPORTS_FILE, reports)

# --- CLASSIFICATION LOGIC ---
def ai_classify_report(text):
    """Classify report using zero-shot classification with fallback logic."""
    text_lower = text.lower()
    
    # 1. HARD RULES (The "Safety Net")
    danger_words = ["bully", "bullying", "harass", "kill", "suicide", 
                   "weapon", "gun", "knife", "fight", "attack", "fire", "explosion", "blood"]
    
    if any(word in text_lower for word in danger_words):
        print("Hard Rule Triggered: High Priority assigned via keywords.")
        category = "Security Threat"
        if "bully" in text_lower or "harass" in text_lower:
            category = "Harassment/Bullying"
        return {"category": category, "priority": "High"}

    # 2. AI CLASSIFICATION
    labels = ["Maintenance Issue", "Security Threat", "Medical Emergency", "IT Support", "General Inquiry"]
    
    try:
        result = client.zero_shot_classification(text, labels, model=CLASSIFICATION_MODEL)
        
        if not result or 'labels' not in result:
            raise ValueError("Invalid API response")
            
        top_category = result['labels'][0]
        
        # Assign priority based on category
        priority_map = {
            "Security Threat": "High",
            "Medical Emergency": "High",
            "Maintenance Issue": "Medium",
            "IT Support": "Medium",
            "General Inquiry": "Low"
        }
        
        return {"category": top_category, "priority": priority_map.get(top_category, "Low")}
        
    except Exception as e:
        print(f"AI Classification Error: {e}")
        return {"category": "Unclassified", "priority": "Medium"}

# --- SUMMARIZATION LOGIC ---
def ai_summarize_text(text):
    """Summarize text using InferenceClient with fallback models."""
    if len(text) < 30:
        return "Text too short to summarize."

    print("Requesting Summary via InferenceClient...")
    
    # Try multiple models in order of preference
    for model in SUMMARIZATION_MODELS:
        try:
            # Simple call without extra parameters
            result = client.summarization(text, model=model)
            
            if result:
                if isinstance(result, dict) and 'summary_text' in result:
                    return result['summary_text']
                elif isinstance(result, str):
                    return result
                else:
                    return str(result)
                
        except Exception as e:
            print(f"Model {model} failed: {e}")
            continue
    
    # If all else fails, return a simple extractive summary
    words = text.split()
    if len(words) > 20:
        return " ".join(words[:20]) + "..."
    else:
        return text