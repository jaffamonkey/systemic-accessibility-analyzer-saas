"""
HTMLCS Aliases
Maps raw HTML_CodeSniffer rule strings to Canonical Rules using a 
technique-first and criterion-fallback resolution engine.
"""

import re

# Mapping of specific WCAG technique codes to canonical rules
TECHNIQUE_MAP = {
    # 1.1.1 Non-text Content
    "h30": "link-name",
    "h37": "missing-alt",
    "h67": "decorative-image",
    "g94": "missing-alt",
    
    # 1.3.1 Info and Relationships
    "h39": "table-header",
    "h42": "heading-hierarchy",
    "h43": "table-header",
    "h44": "form-label",
    "h48": "list-structure",
    "h49": "emphasis-semantics",
    "h63": "table-header",
    "h71": "fieldset-legend",
    "h85": "form-structure",
    "g141": "heading-hierarchy",

    # 1.4.1 Use of Color
    "g14": "color-alone",

    # 1.4.3 / 1.4.6 Contrast
    "g18": "color-contrast",
    "g145": "color-contrast",
    "g17": "color-contrast-enhanced",

    # 1.4.10 Reflow
    "c32": "reflow",
    "g206": "reflow",

    # Keyboard, Navigation & Bypass Blocks
    "g90": "keyboard",
    "g1": "bypass-blocks",
    "g123": "bypass-blocks",
    "h64": "frame-title",
    "h25": "page-title",
    "h59": "page-location",

    # Forms & Change Management
    "h32": "on-input",
    "g200": "change-on-request",
    "h83": "change-on-request",

    # Parsing, ARIA & Names
    "f77": "parsing",
    "f96": "accessible-name",
    "h91": "widget-name",
}

# Fallback defaults keyed by WCAG success criterion
CRITERION_DEFAULTS = {
    "1.1.1": "missing-alt",
    "1.3.1": "structure-info",
    "2.2.2": "pause-stop-hide",
    "1.4.1": "use-of-color",
    "1.4.3": "color-contrast",
    "1.4.6": "color-contrast-enhanced",
    "1.4.10": "reflow",
    "2.1.1": "keyboard",
    "2.4.1": "bypass-blocks",
    "2.4.2": "page-title",
    "2.4.4": "link-name",
    "2.4.8": "page-breadcrumbs",
    "2.5.3": "accessible-name",
    "3.2.2": "on-input",
    "3.2.5": "change-on-request",
    "3.3.2": "form-label",
    "4.1.1": "parsing",
    "4.1.2": "widget-name",
}

def resolve_canonical_rule(rule: str | None) -> str:
    """
    Resolves raw HTML_CodeSniffer rule identifiers to canonical rules 
    ignoring case, version prefixes, and modifier suffixes.
    """
    if not rule:
        return "unknown"

    cleaned = str(rule).strip().lower()
    if not cleaned:
        return "unknown"

    # 1. Look for recognized technique codes anywhere in the string (e.g. h37, g18, h48)
    tokens = re.findall(r'\b([hgfc]\d+)\b', cleaned)
    for token in tokens:
        if token in TECHNIQUE_MAP:
            return TECHNIQUE_MAP[token]

    # 2. Fall back to matching the WCAG criterion (e.g. 1.4.3 or 1_4_3)
    match = re.search(r'(\d)[._](\d)[._](\d+)', cleaned)
    if match:
        criterion = f"{match.group(1)}.{match.group(2)}.{match.group(3)}"
        if criterion in CRITERION_DEFAULTS:
            return CRITERION_DEFAULTS[criterion]

    # Return original string if no patterns match
    return cleaned