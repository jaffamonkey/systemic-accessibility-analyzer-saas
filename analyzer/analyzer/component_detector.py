"""
Component Detector

The heuristic engine responsible for translating raw, messy DOM strings 
and CSS selectors into standardized Design System components. It uses a 
waterfall approach: checking explicit HTML tags, contextual hierarchy, 
historical learned patterns, and finally token-based keyword matching.
"""

import re
from analyzer.analyzer.utils import clean_dynamic_selectors, simplify_pattern
from analyzer.analyzer.component_config import COMPONENT_PATTERNS

DESIGN_SYSTEM_PATTERNS = {
    "landmarks": ["header", "nav", "main", "footer", "aside", "section", "article"],
    "interactive": ["btn", "button", "cta", "trigger", "toggle", "menu", "dropdown", "modal", "dialog"],
    "navigation": ["breadcrumb", "pagination", "tabs", "navbar", "sidebar"],
    "feedback": ["alert", "error", "success", "warning", "hint", "tooltip", "status"],
    "forms": ["input", "select", "textarea", "checkbox", "radio", "fieldset", "legend"]
}


def get_emerging_patterns(user_learning_dict: dict = None) -> list:
    """Surfaces high-frequency, unclassified DOM patterns for the dashboard."""
    learning = user_learning_dict or {}
    results = []

    for pattern, data in learning.items():
        if data.get("count", 0) < 5:
            continue

        results.append({
            "pattern": pattern,
            "count": data.get("count", 0),
            "component": data.get("component"),
            "confidence": data.get("confidence", 0)
        })

    return sorted(results, key=lambda x: x["count"], reverse=True)[:20]


def detect_design_system(pattern: str) -> str | None:
    """Uses regex boundaries to determine if a pattern belongs to a core design system category."""
    if not pattern:
        return None

    p = pattern.lower()

    for group, keywords in DESIGN_SYSTEM_PATTERNS.items():
        for k in keywords:
            if k.endswith('-') or k.endswith('_'):
                regex = rf'\b{re.escape(k)}'
            else:
                regex = rf'\b{re.escape(k)}\b'
            
            if re.search(regex, p):
                return group

    return None


def parse_pattern(pattern: str) -> list:
    """
    Breaks a standard CSS selector into hierarchy parts.
    Example: 'nav > ul > li.menu-item > a' -> ['nav', 'ul', 'li.menu-item', 'a']
    """
    if not pattern:
        return []
    parts = re.split(r'\s*(?:>|\+|~|\s)\s*', pattern.strip())
    return [p for p in parts if p and p not in {'>', '+', '~'}]


def _get_base_tag(element_selector: str) -> str:
    """Extracts the base HTML tag from a complex element selector (e.g., 'a.btn#id' -> 'a')."""
    if not element_selector:
        return ""
    cleaned = element_selector.lstrip('*')
    match = re.match(r'^([a-zA-Z0-9]+)', cleaned)
    return match.group(1).lower() if match else ""


def detect_component(dom: str, selector: str = None, user_learning_dict: dict = None) -> str:
    """
    The primary waterfall pipeline for identifying a UI component.
    Evaluates in order: Exclusions -> Explicit Target -> Hierarchy -> Machine Learning -> Token Keywords.
    """

    dom = clean_dynamic_selectors(dom)
    selector = clean_dynamic_selectors(selector)

    text = f"{dom or ''} {selector or ''}".lower().strip()

    if "alfa-opaque-node-hash" in text:
        return "third_party"

    pattern = simplify_pattern(text)
    parts = parse_pattern(pattern)

    if not parts:
        return "other"

    # Isolate the exact element targeted by the rule
    last_element = parts[-1]
    base_tag = _get_base_tag(last_element)

    # 1. PRIORITY: HTML Base Tag (Expanded with Headings & Tables)
    if base_tag == "a": return "link"
    if base_tag == "button": return "button"
    if base_tag in ["input", "textarea", "select", "fieldset", "legend"]: return "form"
    if base_tag in ["img", "svg", "picture", "figure"]: return "image"
    if base_tag in ["h1", "h2", "h3", "h4", "h5", "h6"]: return "heading"
    if base_tag == "table": return "table"
    if base_tag in ["li", "ul", "ol"]: return "list"
    if base_tag in ["iframe", "frame", "frameset"]: return "frame"

    # 2. CONTEXT-AWARE BOOST (Looking up the parsed DOM tree)
    if "nav" in parts: return "navigation"
    if "ul" in parts or "ol" in parts: return "list"
    if "table" in parts: return "table"
    if "form" in parts: return "form"

    # 3. MACHINE LEARNING OVERRIDE
    if user_learning_dict and pattern in user_learning_dict and user_learning_dict[pattern].get("component"):
        return user_learning_dict[pattern]["component"]

    # 4. TOKENIZED KEYWORD MATCH (Prevents substring false positives like '.blink' matching 'link')
    pattern_tokens = set(re.findall(r'[\w-]+', pattern))
    for comp, keywords in COMPONENT_PATTERNS.items():
        if any(k in pattern_tokens for k in keywords):
            return comp

    # 5. FALLBACK
    if len(parts) == 1 and base_tag in ["div", "section", "container", "header", "main", "footer"]:
        return "layout"

    return "other"


def detect_root_cause(rule: str, component: str, message: str) -> str:
    """Provides a human-readable explanation of why a systemic issue is occurring."""
    text = f"{rule} {component} {message}".lower()
    comp = (component or "").lower()

    if "contrast" in text: return "Design system color palette or theme tokens"
    if comp in {"button", "buttons"}: return "Shared button component implementation"
    if comp in {"form", "forms"}: return "Form field component missing accessible label pattern"
    if comp in {"image", "images"}: return "Image component missing alt attribute or CMS content issue"
    if comp in {"table", "tables"}: return "Table component missing headers or scope attributes"
    if "aria" in text: return "ARIA attributes incorrectly implemented in component"
    if "label" in text: return "Form labels not programmatically associated"

    return "Likely reusable component or template issue"