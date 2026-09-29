"""
Canonical Rules Dictionary

This module acts as the "Encyclopedia" of normalized accessibility rules.
Instead of surfacing 50 different tool-specific descriptions for the same issue, 
this dictionary provides a single, rich, canonical object containing a clear 
name, description, category, and related WCAG 2.x criteria.
"""

CANONICAL_RULES = {
    # --- INTERACTIVE & WIDGETS ---
    "widget-name": {
        "name": "Widget Name",
        "description": "Interactive controls (buttons, toggles, accordions) must have an accessible name.",
        "component_category": "Interactive",
        "related_wcag2": ["4.1.2"]
    },
    "link-name": {
        "name": "Link Name",
        "description": "Links must have discernible, meaningful text.",
        "component_category": "Interactive",
        "related_wcag2": ["2.4.4", "4.1.2"]
    },
    "button-name": {
        "name": "Button Name",
        "description": "Buttons must have discernible text or an accessible name.",
        "component_category": "Interactive",
        "related_wcag2": ["4.1.2"]
    },
    "target-size": {
        "name": "Target Size (Minimum)",
        "description": "Touch and pointer targets must meet minimum size requirements (at least 24x24 CSS pixels).",
        "component_category": "Interactive",
        "related_wcag2": ["2.5.8"]
    },
    "target-size-enhanced": {
        "name": "Target Size (Enhanced)",
        "description": "Touch targets must be at least 44 by 44 CSS pixels.",
        "component_category": "Interactive",
        "related_wcag2": ["2.5.5"]
    },
    "identical-links-purpose": {
        "name": "Identical Link Purpose",
        "description": "Links with the same text must point to the same destination unless context differentiates them.",
        "component_category": "Interactive",
        "related_wcag2": ["2.4.4"]
    },
    "identical-links-context": {
        "name": "Identical Link Context",
        "description": "Links with identical text should be understandable from their surrounding context.",
        "component_category": "Interactive",
        "related_wcag2": ["2.4.4", "2.4.9"]
    },

    # --- FORMS ---
    "form-label": {
        "name": "Form Label",
        "description": "Form inputs must have a programmatically associated label.",
        "component_category": "Forms",
        "related_wcag2": ["1.3.1", "3.3.2", "4.1.2"]
    },
    "fieldset-legend": {
        "name": "Fieldset Legend",
        "description": "Related form controls grouped in a fieldset must have a legend element.",
        "component_category": "Forms",
        "related_wcag2": ["1.3.1"]
    },
    "form-structure": {
        "name": "Form Structure",
        "description": "Form controls and group containers must follow valid structural patterns.",
        "component_category": "Forms",
        "related_wcag2": ["1.3.1"]
    },
    "autocomplete-valid": {
        "name": "Autocomplete Attribute",
        "description": "Form fields predicting user data should use valid autocomplete values.",
        "component_category": "Forms",
        "related_wcag2": ["1.3.5"]
    },

    # --- MEDIA ---
    "missing-alt": {
        "name": "Missing Alternative Text",
        "description": "Meaningful images must have alternative text; decorative images must be hidden.",
        "component_category": "Media",
        "related_wcag2": ["1.1.1"]
    },
    "decorative-image": {
        "name": "Decorative Image Presentation",
        "description": "Decorative images must be correctly marked up with an empty alt attribute or aria-hidden.",
        "component_category": "Media",
        "related_wcag2": ["1.1.1"]
    },
    "redundant-alt": {
        "name": "Redundant Alternative Text",
        "description": "Alternative text should not repeat nearby text or use phrases like 'image of'.",
        "component_category": "Media",
        "related_wcag2": ["1.1.1"]
    },
    "video-caption": {
        "name": "Video Captions",
        "description": "Prerecorded audio in synchronized media must have captions.",
        "component_category": "Media",
        "related_wcag2": ["1.2.2"]
    },

    # --- KEYBOARD & FOCUS ---
    "focus-management": {
        "name": "Focus Management",
        "description": "Hidden elements must not receive focus, and scrollable regions must be accessible via keyboard.",
        "component_category": "Keyboard",
        "related_wcag2": ["2.1.1", "2.4.3"]
    },
    "visible-focus": {
        "name": "Focus Visible",
        "description": "Any keyboard operable user interface must have a mode of operation where the focus indicator is visible.",
        "component_category": "Keyboard",
        "related_wcag2": ["2.4.7"]
    },
    "focus-not-obscured": {
        "name": "Focus Not Obscured",
        "description": "When an item receives keyboard focus, it must not be entirely hidden by author-created content (e.g. sticky headers or popups).",
        "component_category": "Keyboard",
        "related_wcag2": ["2.4.11", "2.4.12"]
    },
    "content-on-hover": {
        "name": "Content on Hover or Focus",
        "description": "Additional content triggered by hover or focus must be dismissible, hoverable, and persistent.",
        "component_category": "Keyboard",
        "related_wcag2": ["1.4.13"]
    },

    # --- STRUCTURE & SEMANTICS ---
    "heading-hierarchy": {
        "name": "Heading Hierarchy",
        "description": "Headings must be present, not empty, and logically ordered.",
        "component_category": "Structure",
        "related_wcag2": ["1.3.1", "2.4.6"]
    },
    "landmarks": {
        "name": "Landmarks",
        "description": "Pages must use ARIA landmarks or HTML5 sectioning elements correctly.",
        "component_category": "Structure",
        "related_wcag2": ["1.3.1", "2.4.1"]
    },
    "landmark-one-main": {
        "name": "Main Landmark",
        "description": "Document must have exactly one main landmark region.",
        "component_category": "Structure",
        "related_wcag2": ["1.3.1", "2.4.1"]
    },
    "list-structure": {
        "name": "List Structure",
        "description": "Lists and list items must be constructed correctly.",
        "component_category": "Structure",
        "related_wcag2": ["1.3.1"]
    },
    "table-header": {
        "name": "Table Header Structure",
        "description": "Data tables must use appropriate th headers and scope attributes.",
        "component_category": "Structure",
        "related_wcag2": ["1.3.1"]
    },
    "language": {
        "name": "Page Language",
        "description": "The document must have a valid language attribute.",
        "component_category": "Structure",
        "related_wcag2": ["3.1.1"]
    },
    "html-has-lang": {
        "name": "HTML Language Attribute",
        "description": "The root html element must have a lang attribute.",
        "component_category": "Structure",
        "related_wcag2": ["3.1.1"]
    },
    "html-lang-valid": {
        "name": "HTML Valid Language",
        "description": "The lang attribute on the html element must contain a valid language tag.",
        "component_category": "Structure",
        "related_wcag2": ["3.1.1"]
    },
    "html-xml-lang-match": {
        "name": "Language Tag Parity",
        "description": "The lang and xml:lang attributes on the root element must match.",
        "component_category": "Structure",
        "related_wcag2": ["3.1.1"]
    },
    "page-title": {
        "name": "Page Title",
        "description": "The document must have a meaningful title.",
        "component_category": "Structure",
        "related_wcag2": ["2.4.2"]
    },
    "frame-title": {
        "name": "Frame Title",
        "description": "Iframes must have an accessible name/title.",
        "component_category": "Structure",
        "related_wcag2": ["4.1.2"]
    },
    "bypass-blocks": {
        "name": "Bypass Blocks",
        "description": "A mechanism must be available to bypass blocks of content that are repeated on multiple web pages.",
        "component_category": "Structure",
        "related_wcag2": ["2.4.1"]
    },
    "skip-to-main": {
        "name": "Skip to Content Link",
        "description": "A working skip-to-content link must be available for keyboard users.",
        "component_category": "Structure",
        "related_wcag2": ["2.4.1"]
    },

    # --- VISUAL & TYPOGRAPHY ---
    "color-contrast": {
        "name": "Color Contrast",
        "description": "Text must meet minimum contrast ratios against its background.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.3", "1.4.6"]
    },
    "color-contrast-enhanced": {
        "name": "Color Contrast (Enhanced)",
        "description": "Text must meet strict 7:1 (or 4.5:1 for large text) contrast ratios.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.6"]
    },
    "color-contrast-review": {
        "name": "Color Contrast Review",
        "description": "Contrast requires manual verification due to gradients, background images, or alpha channels.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.3"]
    },
    "use-of-color": {
        "name": "Use of Color",
        "description": "Color should not be used as the sole visual means of conveying information.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.1"]
    },
    "color-alone": {
        "name": "Color Alone",
        "description": "Links and state indicators must be distinguishable without relying exclusively on color.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.1"]
    },
    "reflow": {
        "name": "Reflow",
        "description": "Content must be presentable without loss of information or horizontal scrolling down to 320px width.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.10"]
    },
    "text-spacing": {
        "name": "Text Spacing",
        "description": "Text line height, letter spacing, and word spacing must adjust without content clipping.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.12"]
    },
    "line-height": {
        "name": "Line Height",
        "description": "Line height must meet minimum relative bounds to ensure readability.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.12"]
    },
    "absolute-line-height": {
        "name": "Absolute Line Height",
        "description": "Avoid fixed px line heights that prevent text scaling or reflow.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.12"]
    },
    "absolute-font-size": {
        "name": "Absolute Font Size",
        "description": "Font sizes should use relative units rather than absolute pixel locks.",
        "component_category": "Visual",
        "related_wcag2": ["1.4.4"]
    },
    "no-justified-text": {
        "name": "Justified Text",
        "description": "Text should not be fully justified (aligned to both left and right margins).",
        "component_category": "Visual",
        "related_wcag2": ["1.4.8"]
    },
    "orientation": {
        "name": "Orientation",
        "description": "Content must not restrict view and operation to a single display orientation.",
        "component_category": "Visual",
        "related_wcag2": ["1.3.4"]
    },

    # --- TECHNICAL / ARIA ---
    "aria-validity": {
        "name": "ARIA Validity",
        "description": "ARIA attributes must be valid, allowed on the element, and have valid values.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "duplicate-id": {
        "name": "Duplicate ID",
        "description": "ID attributes must be unique across the DOM.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.1"]
    },
    "aria-required-children": {
        "name": "ARIA Required Children",
        "description": "Roles must contain their required child roles.",
        "component_category": "Technical",
        "related_wcag2": ["1.3.1", "4.1.2"]
    },
    "aria-required-parent": {
        "name": "ARIA Required Parent",
        "description": "Roles must be contained within their required parent roles.",
        "component_category": "Technical",
        "related_wcag2": ["1.3.1", "4.1.2"]
    },
    "aria-required-attr": {
        "name": "ARIA Required Attributes",
        "description": "Elements with ARIA roles must supply mandatory attributes for that role.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "aria-valid-attr": {
        "name": "ARIA Valid Attribute Name",
        "description": "ARIA attributes must use correct, standardized attribute names.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "aria-valid-attr-value": {
        "name": "ARIA Valid Attribute Value",
        "description": "ARIA attributes must contain valid values.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "aria-allowed-attr": {
        "name": "ARIA Allowed Attribute",
        "description": "ARIA attributes must be permitted on the role or HTML element.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "aria-valid-role": {
        "name": "ARIA Valid Role",
        "description": "Elements must use a valid ARIA role string.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "aria-hidden-focus": {
        "name": "ARIA Hidden Focus",
        "description": "Focusable elements must not be included within aria-hidden subtrees.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2", "2.4.3"]
    },
    "aria-hidden-body": {
        "name": "ARIA Hidden Body",
        "description": "aria-hidden='true' must not be applied to the document body.",
        "component_category": "Technical",
        "related_wcag2": ["4.1.2"]
    },
    "pause-stop-hide": {
        "name": "Pause, Stop, Hide"",
        "description": "Let users control content changes that occur in parallel with other content.",
        "component_category": "Technical",
        "related_wcag2": ["2.2.2"]
    }
}

def is_canonical_rule(rule_id: str) -> bool:
    """Checks if a given string matches a recognized, high-level canonical rule."""
    return rule_id in CANONICAL_RULES