"""
Problem Type Taxonomy

This module maps highly specific, canonical rule IDs into broad, human-readable 
"Problem Types" (e.g., 'accessible-name', 'keyboard', 'contrast'). 

This is primarily used to power the high-level analytical charts on the 
dashboard, allowing stakeholders to see macro-trends like "40% of our 
accessibility debt is related to Keyboard navigation."
"""

PROBLEM_TYPE_MAP = {
    # --- Accessible Names & Labels ---
    "widget-name": "accessible-name",
    "link-name": "accessible-name",
    "button-name": "accessible-name",
    "form-label": "accessible-name",

    # --- Images & Media ---
    "missing-alt": "image",
    "redundant-alt": "image",
    "decorative-image": "image",
    "video-caption": "media",

    # --- Contrast & Visual Presentation ---
    "color-contrast": "contrast",
    "color-contrast-enhanced": "contrast",
    "color-contrast-review": "contrast",
    "use-of-color": "use-of-color",
    "color-alone": "use-of-color",
    "reflow": "reflow",
    "text-spacing": "text-spacing",
    "line-height": "text-spacing",
    "absolute-line-height": "text-spacing",
    "absolute-font-size": "text-spacing",
    "no-justified-text": "visual",

    # --- Keyboard, Focus & Interactive ---
    "focus-management": "keyboard",
    "keyboard": "keyboard",
    "focus-order": "focus-order",
    "focus-visible": "keyboard",
    "visible-focus": "keyboard",
    "focus-not-obscured": "keyboard",
    "content-on-hover": "keyboard",
    "target-size": "target-size",
    "target-size-enhanced": "target-size",

    # --- Page Structure & Navigation ---
    "landmarks": "landmark",
    "landmark-one-main": "landmark",
    "heading-hierarchy": "heading",
    "list-structure": "structure",
    "form-structure": "structure",
    "fieldset-legend": "structure",
    "table-header": "table-header",
    "page-title": "page-title",
    "frame-title": "frame-title",
    "language": "language",
    "html-has-lang": "language",
    "html-lang-valid": "language",
    "html-xml-lang-match": "language",
    "reading-order": "reading-order",
    "consistent-navigation": "navigation",
    "bypass-blocks": "bypass-blocks",
    "skip-to-main": "bypass-blocks",
    "identical-links-purpose": "navigation",
    "identical-links-context": "navigation",
    "autocomplete-valid": "forms",

    # --- ARIA & Technical ---
    "aria-validity": "technical",
    "duplicate-id": "technical",
    "aria-role": "technical",
    "aria-required-children": "technical",
    "aria-required-parent": "technical",
    "aria-required-attr": "technical",
    "aria-allowed-attr": "technical",
    "aria-valid-attr-value": "technical",
    "aria-valid-attr": "technical",
    "aria-allowed-role": "technical",
    "aria-hidden-body": "technical",
    "aria-hidden-focus": "technical",
    "role-supports-aria": "technical",
    "aria-valid-role": "technical",

    # --- Visibility & Interaction ---
    "hidden-content": "hidden-content",

    # --- Miscellaneous ---
    "orientation": "orientation",
    "meta-refresh": "navigation",
    "meta-viewport": "visual",
    "sensory-instructions": "sensory-instructions",

    # --- Technical / Scraper Artifacts ---
    "summary": "summary",
    "technical-noise": "technical",
}