"""
Component Learning Engine

This module acts as a lightweight tracking database. It monitors incoming 
DOM patterns that the analyzer fails to recognize. If an unknown pattern 
appears frequently enough across the estate, the engine attempts to auto-guess 
its component type and saves it to a persistent JSON file for future runs.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LEARNING_FILE = BASE_DIR / "data" / "component_learning.json"

def load_learning(user_id: str, supabase_client) -> dict:
    """
    Fetches the user's personalized component knowledge from the database 
    and formats it for the heuristic engine.
    """
    learning_dict = {}
    if not user_id:
        return learning_dict

    try:
        supabase_client.table("component_knowledge").upsert(
            user_learning_array, 
            on_conflict="user_id,pattern"  # Tells PostgREST to use the composite unique constraint
        ).execute()
        for row in (response.data or []):
            learning_dict[row["pattern"]] = {
                "count": row["count"],
                "component": row["component"],
                "confidence": row["confidence"]
            }
    except Exception as e:
        print(f"❌ Failed to save component learning: {e}")

        
        
    return learning_dict

def save_learning(user_id: str, user_learning_dict: dict, supabase_client) -> None:
    if not user_learning_dict:
        return
        
    user_learning_array = []
    
    for pattern, data in user_learning_dict.items():
        user_learning_array.append({
            "user_id": user_id,
            "pattern": pattern,
            "component": data.get("component"),
            "count": data.get("count", 0),
            "confidence": data.get("confidence", 0.0)
        })
        
    try:
        # Use the EXACT constraint name from your Supabase logs!
        supabase_client.table("component_knowledge").upsert(
            user_learning_array, 
            on_conflict="component_knowledge_user_id_pattern_key"
        ).execute()
    except Exception as e:
        print(f"❌ Failed to save component learning: {e}")


# Utility patterns, generic tags, and layout noise to ignore entirely
NOISE_PATTERNS = {
    "div", "span", "p", "section", "article", "header", "footer", "main", "nav", 
    "html", "body", "unknown", ":root", "focus-visible", "focus-not-obscured", "video"
}

def is_noisy_pattern(pattern: str | None) -> bool:
    """
    Evaluates whether a simplified selector is framework noise, 
    a generic HTML tag, or a CSS utility class that shouldn't be learned.
    """
    if not pattern:
        return True
        
    s = pattern.strip().lower()

    # 1. Check generic tags and root markers
    if s in NOISE_PATTERNS or s.startswith("/html"):
        return True

    # 2. Check for Material UI, Base UI, or HubSpot dynamic hashes
    if any(token in s for token in {"mui-style-", "base-ui-", "hs-web-interactives"}):
        return True

    # 3. Catch CSS utility classes and color/position shorthand (e.g. .mt3, .red, .left-0)
    if re.match(r"^\.([mp][tblrxy]?-\d+|\w{1,3}\d+|red|blue|green|left|right|top|bottom|next)$", s):
        return True

    # 4. Catch elementor element hashes without a real name
    if "elementor-element-" in s and len(s.split("-")[-1]) > 5:
        return True

    return False


def update_learning(pattern: str, user_learning_dict: dict) -> None:
    """
    Updates the user learning dictionary with new patterns, 
    filtering out noise and auto-guessing components when the threshold is met.
    """
    if not pattern or pattern == "frame" or is_noisy_pattern(pattern):
        return

    if pattern not in user_learning_dict:
        user_learning_dict[pattern] = {
            "count": 0,
            "component": None,
            "confidence": 0.0,
        }

    user_learning_dict[pattern]["count"] += 1

    if user_learning_dict[pattern]["count"] >= 20 and not user_learning_dict[pattern]["component"]:
        user_learning_dict[pattern]["component"] = auto_guess(pattern)
        user_learning_dict[pattern]["confidence"] = 0.7


def auto_guess(pattern: str) -> str:
    """
    Heuristic fallback used to classify high-frequency unknown patterns 
    based on common CSS naming conventions.
    """
    p = pattern.lower()

    if any(x in p for x in ["col", "grid", "row", "large-", "small-", "medium-"]):
        return "grid"
    if any(x in p for x in ["nav", "menu", "footer", "header", "home", "news"]):
        return "navigation"
    if any(x in p for x in ["btn", "button", "cta"]):
        return "button"
    if any(x in p for x in ["form", "input", "field", "user", "pass", "city", "name", "terms"]):
        return "form"
    if any(x in p for x in ["text", "title", "label"]):
        return "text"

    return "other"