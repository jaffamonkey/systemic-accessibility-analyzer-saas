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
        response = supabase_client.table("component_knowledge").select("*").eq("user_id", user_id).execute()
        for row in (response.data or []):
            learning_dict[row["pattern"]] = {
                "count": row["count"],
                "component": row["component"],
                "confidence": row["confidence"]
            }
    except Exception as e:
        print(f"❌ Failed to load component learning for user {user_id}: {e}")
        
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
        supabase_client.table("component_knowledge").upsert(
            user_learning_array, 
            on_conflict="user_id,pattern"
        ).execute()
    except Exception as e:
        print(f"❌ Failed to save component learning: {e}")

def is_noisy_pattern(pattern: str) -> bool:
    """
    A filter to prevent the learning engine from filling up with useless junk.
    Blocks MS Word artifacts, 32-character hashes, raw HTML snippets, and tracking scripts.
    """
    if not pattern or not pattern.strip():
        return True

    p = pattern.lower()

    # Block 32-character hashes
    if re.match(r"^[a-f0-9]{32}$", p):
        return True

    # Block raw HTML snippet artifacts (< and ="), while allowing CSS child combinators (>)
    if "<" in p or '="' in p:
        return True

    # Block MS Word / Office VML shape IDs and inline MSO CSS properties
    if "mso" in p or "_x0000_" in p or "mso-" in p:
        return True

    # Block raw CSS declarations or style rules that aren't CSS selectors
    if "font-family:" in p or "font-size:" in p or "margin:" in p or "style:" in p:
        return True

    # Block known tracking scripts and dynamic noise
    noise_keywords = [
        "beacon",
        "batbeacon",
        "tracking",
        "analytics",
        "nth-child",
        "alfa-opaque-node",
        "jvectormap",
    ]
    if any(k in p for k in noise_keywords):
        return True

    # Block long numeric IDs (e.g. dynamic session tokens)
    if re.search(r"\d{6,}", p):
        return True

    return False


def update_learning(pattern: str, user_learning_dict: dict) -> None:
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