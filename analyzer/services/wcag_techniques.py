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

        # -------------------------------------------------------------------------
    # ARIA Techniques (ARIA)
    # -------------------------------------------------------------------------
    "ARIA1": {
        "title": "Using aria-describedby for descriptive labels",
        "description": "Programmatically associate detailed descriptive text with user interface controls.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "ARIA4": {
        "title": "Using aria-empty roles for decorative elements",
        "description": "Hide elements from assistive technologies when they serve only a decorative purpose.",
        "wcag": "1.1.1",
        "level": "A",
    },
    "ARIA5": {
        "title": "Using aria-labelledby to provide names for controls",
        "description": "Use existing visible text on the page to provide an accessible name for an interactive widget.",
        "wcag": "4.1.2",
        "level": "A",
    },
    "ARIA6": {
        "title": "Using aria-label to provide labels",
        "description": "Provide an invisible text label directly on an element when no visible label exists.",
        "wcag": "4.1.2",
        "level": "A",
    },
    "ARIA11": {
        "title": "Using ARIA landmarks to identify page regions",
        "description": "Structure layouts using roles like banner, main, navigation, and contentinfo for easy keyboard navigation.",
        "wcag": "2.4.1",
        "level": "A",
    },
    "ARIA18": {
        "title": "Using aria-alertdialog for modal alerts",
        "description": "Ensure crucial, disruptive notifications immediately attract assistive technology focus.",
        "wcag": "4.1.2",
        "level": "A",
    },

    # -------------------------------------------------------------------------
    # Additional HTML & CSS Techniques (H / C)
    # -------------------------------------------------------------------------
    "H2": {
        "title": "Combining adjacent image and text links",
        "description": "Combine an image and its text descriptor into a single anchor tag to prevent redundant tab stops.",
        "wcag": "2.4.4",
        "level": "A",
    },
    "H57": {
        "title": "Language attribute on html element",
        "description": "Define the primary language of the document using the lang attribute on the opening html tag.",
        "wcag": "3.1.1",
        "level": "A",
    },
    "H69": {
        "title": "Providing heading elements at section starts",
        "description": "Allow screen reader users to quickly bypass content blocks using semantic heading keys.",
        "wcag": "2.4.1",
        "level": "A",
    },
    "H93": {
        "title": "Ensuring id attributes are unique",
        "description": "Prevent structural parsing bugs by ensuring element IDs are unique across the entire DOM tree.",
        "wcag": "4.1.1",
        "level": "A",
    },
    "C7": {
        "title": "Using CSS to hide visibility of text content",
        "description": "Safely provide offscreen text purely for screen readers without using display:none.",
        "wcag": "1.3.1",
        "level": "A",
    },

    # -------------------------------------------------------------------------
    # Additional Official WCAG Failures (F)
    # -------------------------------------------------------------------------
    "F2": {
        "title": "Failure due to hiding text and not providing alternative",
        "description": "Hiding elements using visibility:hidden or display:none without an accessible alternative.",
        "wcag": "1.1.1",
        "level": "A",
    },
    "F3": {
        "title": "Failure due to using CSS to break content order",
        "description": "Positioning elements visually via CSS in a way that directly conflicts with the physical DOM tab order.",
        "wcag": "1.3.2",
        "level": "A",
    },
    "F16": {
        "title": "Failure due to styling borders/text to look like headers",
        "description": "Making structural headers visually bold without applying actual h1-h6 semantic tags.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "F43": {
        "title": "Failure due to using structural markup for layout visual effects",
        "description": "Using tables, blockquotes, or headings solely for spacing, indentation, or visual formatting.",
        "wcag": "1.3.1",
        "level": "A",
    },
    "F52": {
        "title": "Failure due to missing a visible keyboard focus indicator",
        "description": "Disabling the browser focus outline (outline: none) without providing a custom visual focus state.",
        "wcag": "2.4.7",
        "level": "AA",
    },
    "F65": {
        "title": "Failure due to omitting alt attribute on img",
        "description": "Failing to add an alt attribute entirely to an img element, forcing screen readers to read the file name.",
        "wcag": "1.1.1",
        "level": "A",
    },
    "F70": {
        "title": "Failure due to using text styling to imply links",
        "description": "Coloring non-interactive plain text as bright blue or underlined, tricking standard users.",
        "wcag": "1.4.1",
        "level": "A",
    },
    "F77": {
        "title": "Failure due to duplicate IDs in the DOM",
        "description": "Reusing an identical id attribute on multiple elements on the exact same page path.",
        "wcag": "4.1.1",
        "level": "A",
    },
    "F89": {
        "title": "Failure due to using reset buttons without clear labeling",
        "description": "Providing standard interactive options that accidentally wipe user input data without warnings.",
        "wcag": "3.3.2",
        "level": "A",
    },
        # -------------------------------------------------------------------------
    # WCAG 2.2 New Criteria & Specific Focus/Input Techniques
    # -------------------------------------------------------------------------
    "G220": {
        "title": "Providing a visible focus indicator that is not obscured",
        "description": "Ensure layout items, sticky banners, or fixed cookie notices do not entirely cover up focused items during keyboard traversal.",
        "wcag": "2.4.11",
        "level": "AA",
    },
    "G221": {
        "title": "Providing an enhanced visible focus indicator",
        "description": "Ensure the entire focused element remains completely visible and un-obscured by user interface overlays.",
        "wcag": "2.4.12",
        "level": "AAA",
    },
    "G223": {
        "title": "Providing a highly visible focus appearance",
        "description": "Ensure the focus indicator meets a specific minimum pixel perimeter area and a contrast ratio of at least 3:1.",
        "wcag": "2.4.13",
        "level": "AAA",
    },
    "G215": {
        "title": "Providing a pointer alternative for dragging movements",
        "description": "Ensure that any task requiring path-dependent dragging (like a slider or kanban board) can also be operated via single clicks or taps.",
        "wcag": "2.5.7",
        "level": "AA",
    },
    "C44": {
        "title": "Using CSS to ensure target sizes are at least 44 by 44 CSS pixels",
        "description": "Provide a broad, safe interactive bounding size to prevent accidental misses on touch displays.",
        "wcag": "2.5.5",
        "level": "AAA",
    },
    "G222": {
        "title": "Ensuring interactive targets meet minimum sizing requirements",
        "description": "Provide a minimum size of at least 24 by 24 CSS pixels, or ensure adjacent padding separates small targets.",
        "wcag": "2.5.8",
        "level": "AA",
    },
    "G219": {
        "title": "Providing a mechanism to locate consistent help",
        "description": "Ensure help features, contact links, or chat icons appear in the exact same relative location across multiple pages.",
        "wcag": "3.2.6",
        "level": "A",
    },
    "G218": {
        "title": "Auto-populating redundant entry information",
        "description": "Ensure information previously entered by the user in a multi-step checkout or form workflow is auto-populated or selectable.",
        "wcag": "3.3.7",
        "level": "A",
    },
    "G224": {
        "title": "Providing an accessible authentication alternative",
        "description": "Ensure login structures do not rely on cognitive function tests (like memorizing text, solving math, or resolving puzzles) without a simple password-paste option or object recognition alternative.",
        "wcag": "3.3.8",
        "level": "AA",
    },
    "G225": {
        "title": "Enhanced accessible authentication strategies",
        "description": "Ensure security mechanisms avoid any cognitive function tests without providing alternative mechanisms that bypass human memory retention loops entirely.",
        "wcag": "3.3.9",
        "level": "AAA",
    },


}