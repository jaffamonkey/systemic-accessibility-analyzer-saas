"""
IBM Aliases
Maps raw IBM Equal Access Accessibility Checker rule IDs to Canonical Rules.
"""

IBM_ALIASES = {
    # -------------------------------------------------------------------------
    # Contrast & Visual Presentation
    # -------------------------------------------------------------------------
    "text_contrast_sufficient": "color-contrast",
    "style_color_misuse": "use-of-color",
    "target_spacing_sufficient": "target-size",
    "text_sensory_misuse": "sensory-instructions",

    # -------------------------------------------------------------------------
    # Forms, Names & Labels
    # -------------------------------------------------------------------------
    "input_label_exists": "form-label",
    "input_label_visible": "form-label",
    "aria_form_label_unique": "form-label",
    "input_checkboxes_grouped": "fieldset-legend",
    "a_text_purpose": "link-name",
    "form_submit_button_exists": "button-name",

    # -------------------------------------------------------------------------
    # Images & Media
    # -------------------------------------------------------------------------
    "img_alt_valid": "missing-alt",
    "area_alt_exists": "missing-alt",
    "imagemap_alt_exists": "missing-alt",
    "img_alt_redundant": "redundant-alt",
    "svg_graphics_labelled": "missing-alt",
    "frame_title_exists": "frame-title",

    # -------------------------------------------------------------------------
    # Tables, Headings & Page Structure
    # -------------------------------------------------------------------------
    "table_headers_exists": "table-header",
    "text_block_heading": "heading-hierarchy",
    "html_lang_exists": "html-has-lang",
    "html_lang_valid": "html-lang-valid",
    "page_title_exists": "page-title",

    # -------------------------------------------------------------------------
    # Landmarks & Bypass Blocks
    # -------------------------------------------------------------------------
    "skip_main_exists": "skip-to-main",
    "html_skipnav_exists": "skip-to-main",
    "aria_content_in_landmark": "landmarks",
    "aria_complementary_labelled": "landmarks",
    "aria_landmark_name_unique": "landmarks",

    # -------------------------------------------------------------------------
    # ARIA & Technical Validation
    # -------------------------------------------------------------------------
    "aria_descendant_valid": "aria-valid-role",
    "element_tabbable_role_valid": "aria-valid-role",
    "aria_role_valid": "aria-valid-role",
    "aria_required_parent": "aria-required-parent",
    "aria_required_children": "aria-required-children",
    "aria_attribute_valid": "aria-valid-attr",
    "element_id_unique": "duplicate-id",
    "aria_id_unique": "duplicate-id",

    # -------------------------------------------------------------------------
    # Keyboard & Focus Management
    # -------------------------------------------------------------------------
    "aria_hidden_nontabbable": "aria-hidden-focus",
    "aria-hidden-focusable": "aria-hidden-focus",
    "element_tabbable_visible": "visible-focus",
    "style_focus_visible": "visible-focus",
    "element_tabbable_unobscured": "focus-not-obscured",
    "widget_tabbable_single": "focus-management",

    # -------------------------------------------------------------------------
    # Content Visibility & Runner Mappings (Fixes Anomalies)
    # -------------------------------------------------------------------------
    "hidden-content": "hidden-content",
    "fail_no_alt": "missing-alt",
    "fail_contrast": "color-contrast",
    "text_contrast_sufficient": "color-contrast",
    "fail_acc_name": "missing-alt",
    "input_label_exists": "label",
    "inputs-missing-label": "label",
    "html_lang_valid": "html-has-lang",
    "html_lang_exists": "html-has-lang",
    "table_headers_exists": "table-header",
    "table_headers_related": "table-header",
    "aria_complementary_labelled": "landmark-complementary-top-level",
    "aria_hidden_nontabbable": "aria-hidden-content",
    "a_text_purpose": "link-name",
    
    # Newly identified runner string variants:
    "fail-label-not-unique": "landmarks",
    "fail-acc-name": "missing-alt",
    "fail-1": "visible-label",

    # -------------------------------------------------------------------------
    # ARIA & Attributes
    # -------------------------------------------------------------------------
    "aria_prohibited_attr": "aria-valid-attr",
    "aria_allowed_attr": "aria-valid-attr",
    "aria_invalid_value": "aria-valid-attr-value",

    # -------------------------------------------------------------------------
    # Names, Labels & Content
    # -------------------------------------------------------------------------
    "label_content_exists": "label-in-name",
    "form_label_unique": "form-label",
    "aria_navigation_label_unique": "landmarks",
}