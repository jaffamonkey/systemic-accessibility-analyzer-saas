"""
Problem Type Taxonomy (Optimized)

Maps specific accessibility rule IDs or components into high-level, 
human-readable UI categories for macro-level dashboard reporting.
"""

PROBLEM_TYPE_MAP = {
    # --- FORMS ---
    "form": "Forms",
    "form_field": "Forms",
    "search": "Forms",
    "file_upload": "Forms",
    "label": "Forms",
    "select-name": "Forms",
    "input-button-name": "Forms",

    # --- INTERACTIVE ---
    "button": "Interactive",
    "pseudo_button": "Interactive",
    "button-name": "Interactive",
    "theme_toggle": "Interactive",
    "modal": "Interactive",
    "dialog": "Interactive",
    "accordion": "Interactive",
    "carousel": "Interactive",
    "tooltip": "Interactive",
    "target-size": "Interactive",

    # --- NAVIGATION ---
    "link": "Navigation",
    "link-name": "Navigation",
    "navigation": "Navigation",
    "navbar": "Navigation",
    "dropdown_menu": "Navigation",
    "breadcrumb": "Navigation",
    "tabs": "Navigation",
    "pagination": "Navigation",
    "skip-link": "Navigation",
    "bypass": "Navigation",
    "bypass-blocks": "Navigation",

    # --- CONTENT & SEMANTICS ---
    "heading": "Content",
    "heading-order": "Content",
    "text": "Content",
    "list": "Content",
    "listitem": "Content",
    "card": "Content",
    "product_card": "Content",
    "alert": "Content",
    "selectable_list": "Content",
    "document-title": "Content",
    "html-has-lang": "Content",
    "valid-lang": "Content",

    # --- LANDMARKS & STRUCTURE ---
    "layout": "Structure",
    "grid": "Structure",
    "frame": "Structure",
    "iframe_embed": "Structure",
    "table": "Structure",
    "data_table": "Structure",
    "document_metadata": "Structure",
    "frame-title": "Structure",
    "reflow": "Structure",
    "region": "Structure",
    "landmark": "Structure",

    # --- MEDIA & IMAGES ---
    "image": "Media",
    "icon": "Media",
    "image-alt": "Media",
    "img-redundant-alt": "Media",
    "svg-img-alt": "Media",

    # --- KEYBOARD & FOCUS ---
    "scrollable-region-focusable": "Keyboard & Focus",
    "keyboard": "Keyboard & Focus",
    "focus-order": "Keyboard & Focus",
    "tabindex": "Keyboard & Focus",

    # --- VISUALS & CONTRAST ---
    "color-contrast-review": "Visuals & Contrast",
    "color-contrast": "Visuals & Contrast",
    "use-of-color": "Visuals & Contrast",
    "non-text-contrast": "Visuals & Contrast",

    # --- ARIA ---
    "aria": "ARIA",
    "aria-allowed-attr": "ARIA",
    "aria-required-attr": "ARIA",
    "aria-required-children": "ARIA",
    "aria-required-parent": "ARIA",
    "aria-roles": "ARIA",
    "aria-prohibited-attr": "ARIA",
    "aria-hidden-body": "ARIA",

    # --- THIRD-PARTY ---
    "third_party": "Third-Party Noise",
    "third-party": "Third-Party Noise",

    # --- FALLBACK ---
    "other": "Other",
}