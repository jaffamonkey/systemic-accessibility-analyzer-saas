"""
WCAG Techniques Reference

A lookup table for official W3C accessibility techniques and failures 
(e.g., G18, H37). Used primarily to decode tools like HTML CodeSniffer 
which embed technique codes directly into their error strings.
"""

WCAG_TECHNIQUES = {
    # -------------------------------------------------------------------------
    # General Techniques (G)
    # -------------------------------------------------------------------------
    "G1": {
        "title": "Adding a link at the top of each page to main content",
        "description": "Provide a mechanism to skip repeated blocks of navigation content.",
        "wcag": "2.4.1",
        "level": "A",
    },
    "G14": {
        "title": "Color not sole means",
        "description": "Ensure information conveyed by color is also available in text or visible indicators.",
        "wcag": "1.4.1",
        "level": "A",
    },
    "G17": {
        "title": "Contrast ratio at least 7:1",
        "description": "Ensure text has an enhanced contrast ratio of at least 7:1 against its background.",
        "wcag": "1.4.6",
        "level": "AAA",
    },
    "G18": {
        "title": "Contrast ratio at least 4.5:1",
        "description": "Ensure text has sufficient minimum contrast against its background.",
        "wcag": "1.4.3",
        "level": "AA",
    },
    "G94": {
        "title": "Providing short text alternative for non-text content",
        "description": "Provide alt text that serves the equivalent purpose as the graphic.",
        "wcag": "1.1.1",
        "level": "A",
    },
    "G123": {
        "title": "Adding a link at the start of a block of repeated content",
        "description": "Allow keyboard users to bypass blocks of repeated elements.",
        "wcag": "2.4.1",
        "level": "A",
    },
    "G124": {
        "title": "Page location links",
        "description": "Provide navigation links to skip directly to different page regions.",
        "wcag": "2.4.1",
        "level": "A",
    },
    "G145": {
        "title": "Contrast ratio at least 3:1 for large text",
        "description": "Ensure large-scale text (18pt / 14pt bold) has a contrast ratio of at least 3:1.",
        "wcag": "1.4.3",
        "level": "AA",
    },
    "G206": {
        "title": "Reflow content without 2D scrolling",
        "description": "Ensure layout reflows seamlessly down to 320px width without horizontal scrollbars.",
        "wcag": "1.4.10",
        "level": "AA",
    },

    # -------------------------------------------------------------------------
    # HTML Techniques (H)
    # -------------------------------------------------------------------------
    "H25": {
        "title": "Title element in head",
        "description": "Provide a descriptive, non-empty page title within the HTML head.",
        "wcag": "2.4.2",
        "level": "A",
    },
    "H30": {
        "title": "Descriptive link text",
        "description": "Provide link text that clearly describes the purpose and destination of a link.",
        "wcag": "2.4.4",
        "level": "A",
    },
    "H37": {
        "title": "Alt attributes on img elements",
        "description": "Use alt attributes on img elements to convey meaningful text alternatives.",
        "wcag": "1.1.1",
        "level": "A",
    },
    "H42": {
        "title": "Using h1-h6 for headings",
        "description": "Use heading markup to convey logical document structure and hierarchy.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "H43": {
        "title": "Table headers and id/headers attributes",
        "description": "Associate data cells with header cells in complex data tables using id/headers attributes.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "H44": {
        "title": "Explicit form control labels",
        "description": "Use the label element with a for attribute explicitly matching the input id.",
        "wcag": "3.3.2",
        "level": "A",
    },
    "H48": {
        "title": "List structures (ol, ul, dl)",
        "description": "Use appropriate HTML list elements for items presented as ordered or unordered lists.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "H63": {
        "title": "Table headers using scope attribute",
        "description": "Use the scope attribute to associate header cells with rows or columns in simple data tables.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "H64": {
        "title": "Frame and iframe title attributes",
        "description": "Use the title attribute on frame/iframe elements to describe their content.",
        "wcag": "2.4.1",
        "level": "A",
    },
    "H67": {
        "title": "Decorative images ignored by AT",
        "description": "Use empty alt attributes (alt='') or aria-hidden on decorative graphics.",
        "wcag": "1.1.1",
        "level": "A",
    },
    "H71": {
        "title": "Grouping form controls with fieldset and legend",
        "description": "Group related form controls (e.g. radio buttons) inside fieldsets with legends.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "H85": {
        "title": "Grouping select options with optgroup",
        "description": "Group related options inside select controls using optgroup elements.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "H91": {
        "title": "HTML form controls and ARIA roles",
        "description": "Ensure form widgets (buttons, links, inputs) have accessible names and correct roles.",
        "wcag": "4.1.2",
        "level": "A",
    },

    # -------------------------------------------------------------------------
    # CSS & Scripting Techniques (C / SCR)
    # -------------------------------------------------------------------------
    "C31": {
        "title": "CSS media queries for reflow",
        "description": "Use media queries to adapt layout without forcing horizontal scrolling.",
        "wcag": "1.4.10",
        "level": "AA",
    },
    "C32": {
        "title": "CSS responsive layout positioning",
        "description": "Use fluid CSS layout mechanisms to prevent fixed structural overflow.",
        "wcag": "1.4.10",
        "level": "AA",
    },
    "C33": {
        "title": "CSS relative units for dimensions",
        "description": "Use rem, em, or percentage units for widths and boundaries to allow reflow.",
        "wcag": "1.4.10",
        "level": "AA",
    },
    "C38": {
        "title": "CSS text break rules",
        "description": "Apply CSS word-break or overflow-wrap to prevent long content strings breaking layout.",
        "wcag": "1.4.10",
        "level": "AA",
    },
    "SCR34": {
        "title": "Responsive layout scripting",
        "description": "Use script logic dynamically to recalculate layout geometry for viewport changes.",
        "wcag": "1.4.10",
        "level": "AA",
    },

    # -------------------------------------------------------------------------
    # Official WCAG Failures (F)
    # -------------------------------------------------------------------------
    "F24": {
        "title": "Failure due to insufficient contrast",
        "description": "Text or images of text do not provide sufficient contrast against the background.",
        "wcag": "1.4.3",
        "level": "AA",
    },
}