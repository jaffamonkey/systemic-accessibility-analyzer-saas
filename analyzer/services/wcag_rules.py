"""
Rule Formatter

Provides a clean mapping from highly technical, tool-specific rule slugs 
(e.g., 'aria_hidden_nontabbable' or 'svg_graphics_labelled') to standard 
WCAG reference codes. This ensures the deduplicate engine correctly merges 
findings from different tools into the same cluster.
"""

WCAG_RULE_MAP = {
    # -------------------
    # Canonical Aliases (from ibm_aliases.py)
    # -------------------
    "page-has-lang-attribute": "3.1.1",
    "color-contrast": "1.4.3",
    "use-of-color": "1.4.1",
    "target-size": "2.5.8",
    "sensory-instructions": "1.3.3",
    "form-label": "3.3.2",
    "fieldset-legend": "1.3.1",
    "link-name": "2.4.4",
    "button-name": "4.1.2",
    "missing-alt": "1.1.1",
    "redundant-alt": "1.1.1",
    "frame-title": "4.1.2",
    "table-header": "1.3.1",
    "heading-hierarchy": "2.4.6",
    "html-has-lang": "3.1.1",
    "html-lang-valid": "3.1.1",
    "page-title": "2.4.2",
    "skip-to-main": "2.4.1",
    "landmarks": "1.3.1",
    "aria-valid-role": "4.1.2",
    "aria-required-parent": "4.1.2",
    "aria-required-children": "4.1.2",
    "aria-valid-attr": "4.1.2",
    "duplicate-id": "4.1.1",
    "aria-hidden-focus": "4.1.2",
    "visible-focus": "2.4.7",
    "focus-not-obscured": "2.4.11",
    "focus-management": "2.1.1",
    "hidden-content": "1.3.1",

    # -------------------
    # WCAG 1.1.1 Non-text Content
    # -------------------
    "svg_graphics_labelled": "1.1.1",
    "image-alt": "1.1.1",
    "svg-img-alt": "1.1.1",
    "area-alt": "1.1.1",
    "area_alt_exists": "1.1.1",
    "object-alt": "1.1.1",
    "input-image-alt": "1.1.1",
    "img_alt_valid": "1.1.1",
    "imagemap_alt_exists": "1.1.1",
    "image-alt-text-missing": "1.1.1",
    "figure-missing-alt": "1.1.1",

    # -------------------
    # WCAG 1.2.x Media (Audio/Video)
    # -------------------
    "video-caption": "1.2.2",
    "caption_track_exists": "1.2.2",

    # -------------------
    # WCAG 1.3.1 Info and Relationships
    # -------------------
    "aria_navigation_label_unique": "1.3.1",
    "input_label_exists": "1.3.1",
    "input_label_before": "1.3.1",
    "aria-required-children": "1.3.1",
    "landmark-one-main": "1.3.1",
    "landmark-unique": "1.3.1",
    "landmark-no-duplicate-banner": "1.3.1",
    "aria_banner_label_unique": "1.3.1",
    "region": "1.3.1",
    "label": "1.3.1",
    "aria-required-attr": "1.3.1",
    "aria-required-parent": "1.3.1",
    "table-header": "1.3.1",
    "scope-attr-valid": "1.3.1",
    "definition-list": "1.3.1",
    "list": "1.3.1",
    "listitem": "1.3.1",
    "fieldset": "1.3.1",
    "page-has-heading-one": "1.3.1",
    "input_checkboxes_grouped": "1.3.1",
    "document-not-tagged": "1.3.1",
    "table-has-no-headers": "1.3.1",
    "table-header-cell-has-no-scope": "1.3.1",
    "table_headers_exists": "1.3.1",
    "text_quoted_correctly": "1.3.1",
    "pdf-layout-with-spaces": "1.3.1",

    # -------------------
    # WCAG 1.3.2 Meaningful Sequence
    # -------------------
    "focus-order-semantics": "1.3.2",
    "#sibling*": "1.3.2",
    "document-reading-order-is-incorrect": "1.3.2",

    # -------------------
    # WCAG 1.3.5 Identify Input Purpose
    # -------------------
    "autocomplete-valid": "1.3.5",

    # -------------------
    # WCAG 1.4.1 Use of Color
    # -------------------
    "color-only": "1.4.1",
    "style_color_misuse": "1.4.1",

    # -------------------
    # WCAG 1.4.3 Contrast (Minimum)
    # -------------------
    "text_contrast_sufficient": "1.4.3",
    "color-contrast": "1.4.3",
    "contrast": "1.4.3",
    "text-contrast": "1.4.3",

    # -------------------
    # WCAG 1.4.4 Resize Text
    # -------------------
    "text-resize": "1.4.4",
    "meta-viewport": "1.4.4",
    "meta-viewport-large": "1.4.4",

    # -------------------
    # WCAG 1.4.6 Contrast (Enhanced)
    # -------------------
    "color-contrast-enhanced": "1.4.6",

    # -------------------
    # WCAG 1.4.10 Reflow
    # -------------------
    "reflow": "1.4.10",

    # -------------------
    # WCAG 1.4.11 Non-text Contrast
    # -------------------
    "non-text-contrast": "1.4.11",

    # -------------------
    # WCAG 1.4.12 Text Spacing
    # -------------------
    "text_spacing_valid": "1.4.12",
    "avoid-inline-spacing": "1.4.12",

    # -------------------
    # WCAG 2.1.1 Keyboard
    # -------------------
    "keyboard": "2.1.1",
    "keyboard-access": "2.1.1",
    "focusable-no-keyboard": "2.1.1",
    "scrollable-region-focusable": "2.1.1",

    # -------------------
    # WCAG 2.1.2 No Keyboard Trap
    # -------------------
    "keyboard-trap": "2.1.2",

    # -------------------
    # WCAG 2.2.1 Timing Adjustable
    # -------------------
    "time-limit": "2.2.1",

    # -------------------
    # WCAG 2.3.1 Three Flashes
    # -------------------
    "flash": "2.3.1",

    # -------------------
    # WCAG 2.4.1 Bypass Blocks
    # -------------------
    "skip_main_exists": "2.4.1",
    "bypass": "2.4.1",
    "skip-link": "2.4.1",
    "frame-title-unique": "2.4.1",
    "html_skipnav_exists": "2.4.1",

    # -------------------
    # WCAG 2.4.2 Page Titled
    # -------------------
    "document-title": "2.4.2",
    "page-title": "2.4.2",
    "page_title_exists": "2.4.2",
    "document-metadata-is-missing-title-property": "2.4.2",
    "document-has-no-title": "2.4.2",
    "document-title-is-missing": "2.4.2",
    "document-title-not-showing-in-window-title-bar": "2.4.2",

    # -------------------
    # WCAG 2.4.3 Focus Order
    # -------------------
    "focus-order": "2.4.3",
    "document-tab-order-does-not-match-structure": "2.4.3",

    # -------------------
    # WCAG 2.4.4 Link Purpose
    # -------------------
    "link-has-accessible-name": "2.4.4",
    "link-name": "2.4.4",
    "link-purpose": "2.4.4",
    "link-in-text-block": "2.4.4",
    "a_text_purpose": "2.4.4",
    "link-annotation-missing-alt-text": "2.4.4",
    "oobee-accessible-label": "2.4.4",

    # -------------------
    # WCAG 2.4.5 Multiple Ways
    # -------------------
    "bookmarks-missing": "2.4.5",

    # -------------------
    # WCAG 2.4.6 Headings and Labels
    # -------------------
    "headings-are-structured": "1.3.1",
    "heading-order": "2.4.6",
    "heading-levels": "2.4.6",
    "headings-not-nested-properly": "2.4.6",
    "document-has-no-headings": "2.4.6",

    # -------------------
    # WCAG 2.4.7 Focus Visible
    # -------------------
    "focus-visible": "2.4.7",
    "element_tabbable_visible": "2.4.7",
    "style_focus_visible": "2.4.7",

    # -------------------
    # WCAG 2.4.11 Focus Not Obscured (Minimum)
    # -------------------
    "focus-not-obscured": "2.4.11",

    # -------------------
    # WCAG 2.5.3 Label in Name
    # -------------------
    "label-in-name": "2.5.3",

    # -------------------
    # WCAG 2.5.5 Target Size (Enhanced)
    # -------------------
    "target-size-enhanced": "2.5.5",

    # -------------------
    # WCAG 2.5.8 Target Size (Minimum)
    # -------------------
    "target-size": "2.5.8",
    "target_spacing_sufficient": "2.5.8",

    # -------------------
    # WCAG 3.1.1 Language of Page
    # -------------------
    "html-has-lang": "3.1.1",
    "html-lang": "3.1.1",
    "html_lang_exists": "3.1.1",
    "document-language-is-not-set": "3.1.1",
    "html-lang-valid": "3.1.1",

    # -------------------
    # WCAG 3.1.2 Language of Parts
    # -------------------
    "valid-lang": "3.1.2",

    # -------------------
    # WCAG 3.2.2 On Input
    # -------------------
    "change-on-input": "3.2.2",

    # -------------------
    # WCAG 3.3.1 Error Identification
    # -------------------
    "error-message": "3.3.1",
    "page-errors": "3.3.1",

    # -------------------
    # WCAG 3.3.2 Labels or Instructions
    # -------------------
    "form-label": "3.3.2",
    "form_label_unique": "3.3.2",
    "input-label": "3.3.2",
    "label_ref_valid": "3.3.2",
    "form-field-has-no-description": "3.3.2",

    # -------------------
    # WCAG 3.3.3 Error Suggestion
    # -------------------
    "error-suggestion": "3.3.3",

    # -------------------
    # WCAG 4.1.1 Parsing
    # -------------------
    "duplicate-id": "4.1.1",
    "duplicate-id-active": "4.1.1",
    "aria-id-unique": "4.1.1",
    "file-upload": "4.1.1",

    # -------------------
    # WCAG 4.1.2 Name Role Value
    # -------------------
    "aria_hidden_nontabbable": "4.1.2",
    "aria-valid-attr": "4.1.2",
    "aria-valid-attr-value": "4.1.2",
    "aria-hidden-nontabbable": "4.1.2",
    "aria-allowed-role": "4.1.2",
    "aria-role": "4.1.2",
    "aria_eventhandler_role_valid": "4.1.2",
    "frame_title_exists": "4.1.2",
    "select-name": "4.1.2",
    "frame-title": "4.1.2",
    "frame-tested": "4.1.2",
    "button-name": "4.1.2",
    "aria-command-name": "4.1.2",
    "nested-interactive": "4.1.2",
    "form-field-name-missing": "4.1.2",

    # -------------------
    # WCAG 4.1.3 Status Messages
    # -------------------
    "status-messages": "4.1.3",

    # --- Alfa Scanner Rules ---
    "sia-r4": "3.1.1",
    "sia-r47": "1.4.4",
    "sia-r75": "Best Practice",
    "sia-r77": "1.3.1",
    "sia-r79": "4.1.2",

    # --- IBM Equal Access Rules ---
    "fail_no_text_alternative": "1.1.1",

    # --- A11yHawk Descriptive Rules ---
    "`<object>` elements do not have alternate text": "1.1.1",
    '`[user-scalable="no"]` is used in the `<meta name="viewport">` element or the `[maximum-scale]` attribute is less than 5.': "1.4.4",

# --- Alfa & UUV Additional Canonical Mappings ---
    "html-xml-lang-match": "3.1.1",
    "meta-refresh": "2.2.1",
    "identical-links-purpose": "2.4.4",
    "identical-links-context": "2.4.4",
    "color-contrast-review": "1.4.3",
    "no-justified-text": "1.4.8",
    "line-height": "1.4.8",
    "absolute-font-size": "1.4.4",
    "absolute-line-height": "1.4.8",
    "text-spacing": "1.4.12",
    "aria-hidden-body": "4.1.2",
    "role-supports-aria": "4.1.2",
    "widget-name": "4.1.2",

    # --- Pa11y Additional Canonical Mappings ---
    "1.1.1 [H30]": "1.1.1",
    "4.1.2 [H91]": "4.1.2",
    "1.4.1": "1.4.1",
    "1.4.3 [G18]": "1.4.3",
    "1.3.1 [H48]": "1.3.1",
}

def format_rule_label(rule_id: str) -> str:
    """Takes a raw rule ID and returns its mapped WCAG string, normalizing hyphens and underscores."""
    if not rule_id:
        return ""

    cleaned = str(rule_id).strip().lower()

    mapped = (
        WCAG_RULE_MAP.get(cleaned)
        or WCAG_RULE_MAP.get(cleaned.replace("-", "_"))
        or WCAG_RULE_MAP.get(cleaned.replace("_", "-"))
    )

    return mapped if mapped else rule_id