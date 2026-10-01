"""
Alfa Aliases
Maps raw Siteimprove Alfa rule IDs (sia-r*) to Canonical Rules.
"""

ALFA_ALIASES = {
    # -------------------------------------------------------------------------
    # Document, Language & Meta
    # -------------------------------------------------------------------------
    "sia-r1": "page-title",
    "sia-r3": "html-has-lang",
    "sia-r4": "html-lang-valid",
    "sia-r5": "html-xml-lang-match",
    "sia-r85": "meta-refresh",
    "sia-r86": "meta-viewport",
    "sia-r4": "document",

    # -------------------------------------------------------------------------
    # Images & Media
    # -------------------------------------------------------------------------
    "sia-r2": "missing-alt",
    "sia-r14": "missing-alt",
    "sia-r28": "missing-alt",
    "sia-r15": "video-caption",

    # -------------------------------------------------------------------------
    # Forms, Controls & Links
    # -------------------------------------------------------------------------
    "sia-r11": "link-name",
    "sia-r12": "button-name",
    "sia-r41": "identical-links-purpose",
    "sia-r59": "autocomplete-valid",
    "sia-r81": "identical-links-context",
    "sia-r84": "form-label",

    # -------------------------------------------------------------------------
    # Visual, Contrast & Typography
    # -------------------------------------------------------------------------
    "sia-r62": "color-contrast",
    "sia-r66": "color-contrast",
    "sia-r67": "color-contrast-enhanced",
    "sia-r68": "color-contrast",
    "sia-r69": "color-contrast",
    "sia-r71": "no-justified-text",
    "sia-r73": "line-height",
    "sia-r74": "absolute-font-size",
    "sia-r80": "absolute-line-height",
    "sia-r83": "text-spacing",

    # -------------------------------------------------------------------------
    # Structure, Navigation & Layout
    # -------------------------------------------------------------------------
    "sia-r13": "frame-title",
    "sia-r20": "table-header",
    "sia-r42": "bypass-blocks",
    "sia-r43": "landmark-one-main",
    "sia-r44": "orientation",
    "sia-r53": "heading-hierarchy",
    "sia-r77": "table-header",
    "sia-r87": "skip-to-main",

    # -------------------------------------------------------------------------
    # ARIA, Roles & Focus Management
    # -------------------------------------------------------------------------
    "sia-r6": "aria-required-children",
    "sia-r7": "aria-required-parent",
    "sia-r8": "aria-required-attr",
    "sia-r9": "aria-allowed-attr",
    "sia-r10": "aria-valid-attr-value",
    "sia-r16": "aria-valid-attr",
    "sia-r17": "aria-allowed-role",
    "sia-r18": "aria-hidden-body",
    "sia-r19": "aria-hidden-focus",
    "sia-r21": "role-supports-aria",
    "sia-r25": "aria-valid-role",
    "sia-r65": "visible-focus",
    "sia-r90": "focus-management",
    "sia-r109": "aria-valid-attr",
    "sia-r111": "target-size",

    # -------------------------------------------------------------------------
    # MISC Bugfixes
    # -------------------------------------------------------------------------
    "sia-r11": "link-has-accessible-name",
    "sia-r4": "page-has-lang-attribute",
    "sia-r61": "page-starts-with-heading-level-1",
    "sia-r53": "headings-are-structured",
    "sia-r78": "content-between-headings-of-same-level",
    "sia-r2": "missing-alt",
    "sia-r4": "document-lang",
    "sia-r8": "page-has-heading-one",
    "sia-r11": "landmark-one-main",
    "sia-r39": "identical-links-same-purpose",
    "sia-r41": "identical-links-same-purpose",
    "sia-r57": "link-name",
    "sia-r59": "link-name",
    "sia-r61": "link-in-text-block",
    "sia-r65": "focus-visible",
    "sia-r66": "color-contrast-enhanced",
    "sia-r69": "color-contrast",
    "sia-r70": "html-has-lang",
    "sia-r73": "line-height",
    "sia-r74": "text-formatting",
    "sia-r81": "identical-links-same-purpose",
    "sia-r87": "skip-link",
    "sia-r111": "target-size",
    "sia-r113": "target-size",
}
