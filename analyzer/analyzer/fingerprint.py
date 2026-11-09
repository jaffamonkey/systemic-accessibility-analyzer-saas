"""
Fingerprint Generator

Creates a highly stable, unique identifier for a specific DOM node. 
This is used by the clustering engine to realize that an issue found by Axe 
and an issue found by HTMLCS are actually pointing to the exact same element.
"""

import re
from analyzer.analyzer.component_detector import detect_component
from analyzer.services.processing_engine import clean_dynamic_selectors

def _coerce_value(value) -> str:
    """Safely extracts a string from mixed-type selector payloads."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, (list, tuple, set)):
        parts = []
        for item in value:
            if item is None:
                continue
            if isinstance(item, dict):
                extracted = ""
                for key in ("xpath", "selector", "target", "css", "path", "html", "dom"):
                    candidate = item.get(key)
                    if candidate:
                        extracted = str(candidate)
                        break
                if not extracted:
                    extracted = str(item)
                parts.append(extracted)
            else:
                parts.append(str(item))
        return " ".join(p for p in parts if p).strip()

    if isinstance(value, dict):
        for key in ("xpath", "selector", "target", "css", "path", "html", "dom"):
            candidate = value.get(key)
            if candidate:
                return str(candidate).strip()
        return str(value).strip()

    return str(value).strip()


def _clean_transient_attributes(dom_str: str) -> str:
    """
    Strips transient, dynamic, and framework-specific attributes inside brackets 
    while preserving stable semantic attributes (id, name, role, aria-label, type).
    """
    if not dom_str:
        return ""

    def replace_bracket(match):
        attr_content = match.group(1)
        attr_lower = attr_content.lower()
        stable_prefixes = ("id", "name", "role", "aria-label", "type")
        if any(attr_lower.startswith(prefix) for prefix in stable_prefixes):
            return f"[{attr_content}]"
        return ""

    return re.sub(r"\[(.*?)\]", replace_bracket, dom_str)


def normalize_selector_combinators(selector: str) -> str:
    """
    Standardizes CSS selector combinators across disparate testing tools.
    Converts direct child operators (>), sibling operators (+, ~), and 
    varied whitespace into a uniform space-separated hierarchy.
    """
    if not selector:
        return ""
    
    s = str(selector).strip().lower()
    s = re.sub(r":nth-child\(\d+\)", "", s)
    s = re.sub(r":nth-of-type\(\d+\)", "", s)
    s = re.sub(r"\[\d+\]", "", s)
    s = re.sub(r"\s*(?:>|\+|~)\s*", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def build_fingerprint(dom: str, selector: str, rule_id: str = None) -> str:
    """
    Generates a normalized fingerprint by standardizing combinators, refining 
    attribute preservation, and applying flexible depth-limited ancestor matching.
    """
    dom = _coerce_value(dom)
    selector = _coerce_value(selector)

    # Prevent blank DOMs from collapsing into a single generic fingerprint
    if not dom:
        safe_rule = str(rule_id or "page-level-issue").strip().lower()
        return f"document_metadata::{safe_rule}"

    dom = clean_dynamic_selectors(dom).lower()

    # --- 1. NORMALIZATION & COMBINATOR ALIGNMENT ---
    normalized_selector = normalize_selector_combinators(selector)
    normalized_dom = normalize_selector_combinators(dom)

    # Strip fragile positional identifiers
    normalized_dom = re.sub(r"nth-child\(\d+\)", "nth-child(*)", normalized_dom)
    normalized_dom = re.sub(r"-\d+", "", normalized_dom)
    
    # Selective attribute cleaning
    cleaned_dom = _clean_transient_attributes(normalized_dom)

    parts = cleaned_dom.split(" ")
    parts = [p.strip() for p in parts if p.strip()]

    # Filter out common layout wrappers to isolate semantic targets
    ignore = {"div", "span", "section", "container", "wrapper"}
    meaningful = [p for p in parts if p not in ignore]
    
    # --- 2. FLEXIBLE ANCESTOR MATCHING & DEPTH LIMITING ---
    # Bounded depth limiting: anchor the target (last node) and keep up to 2 meaningful ancestors.
    # If flattened wrappers differ between tools, this bounded window prevents fracture.
    if meaningful:
        target_node = meaningful[-1]
        ancestors = meaningful[-3:-1] if len(meaningful) >= 3 else meaningful[:-1]
        dom_part = "/".join(ancestors + [target_node]) if ancestors else target_node
    else:
        dom_part = "unknown"

    # --- 3. SELECTOR CLEANUP ---
    selector_part = ""
    if normalized_selector:
        selector_part = normalized_selector.split(" ")[0]

    # --- 4. COMPONENT SIGNAL ---
    component = detect_component(dom, selector)

    # --- 5. FINAL FINGERPRINT ---
    base = f"{dom_part}|{selector_part}" if selector_part else dom_part
    return f"{component}::{base}"