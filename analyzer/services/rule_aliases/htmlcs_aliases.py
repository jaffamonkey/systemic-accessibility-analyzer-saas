"""
HTMLCS Aliases
Maps raw HTML_CodeSniffer rule strings to Canonical Rules.
"""

import re

HTMLCS_ALIASES = {
    # -------------------------------------------------------------------------
    # WCAG Criterion + Technique Bracket Format
    # -------------------------------------------------------------------------
    "1.1.1 [H30]": "link-name",
    "1.1.1 [H37]": "missing-alt",
    "1.1.1 [H67]": "decorative-image",
    "1.1.1 [G94]": "missing-alt",
    
    "1.3.1 [H39]": "table-header",
    "1.3.1 [H42]": "heading-hierarchy",
    "1.3.1 [H43]": "table-header",
    "1.3.1 [H44]": "label",
    "1.3.1 [H48]": "list-structure",
    "1.3.1 [H49]": "emphasis-semantics",
    "1.3.1 [H63]": "table-header",
    "1.3.1 [H71]": "fieldset-legend",
    "1.3.1 [H85]": "form-structure",
    "1.3.1 [G141]": "heading-hierarchy",

 
    "1.4.1": "use-of-color",
    "1.4.1 [G14]": "color-alone",

    "1.4.3": "color-contrast",
    "1.4.3 [G18]": "color-contrast",
    "1.4.3 [G145]": "color-contrast",

    "1.4.6 [G17]": "color-contrast-enhanced",
    "1.4.6 [G18]": "color-contrast-enhanced",
    "1.4.6 [G18]": "color-contrast-enhanced",

    "1.4.10 [C32]": "reflow",
    "1.4.10 [G206]": "reflow",

    "2.1.1": "keyboard",
    "2.1.1 [G90]": "keyboard",

    "2.4.1 [G1]": "bypass-blocks",
    "2.4.1 [G123]": "bypass-blocks",
    "2.4.1 [H64]": "frame-title",

    "2.4.2 [H25]": "page-title",

    "2.4.4 [H30]": "link-name",

    "3.2.2 [H32]": "on-input",
    "3.2.5 [G200]": "change-on-request",
    "3.2.5 [H83]": "change-on-request",

    "3.3.2 [H44]": "form-label",

    "4.1.1": "parsing",

    "4.1.2 [H91]": "widget-name",
    "1.3.1 [g141]": "heading-hierarchy",
    "1.3.1-g141": "heading-hierarchy",

    # Additional G141 variants and fallbacks
    "1.3.1 (G141)": "heading-hierarchy",
    "1.3.1 (g141)": "heading-hierarchy",
    "1.3.1-G141": "heading-hierarchy",
    "G141": "heading-hierarchy",
    "g141": "heading-hierarchy",

    # -------------------------------------------------------------------------
    # Normalised short-code mappings
    # -------------------------------------------------------------------------
    "htmlcs-1_1_1-h37": "missing-alt",
    "htmlcs-h37": "missing-alt",
    "htmlcs-1_1_1-h67": "decorative-image",
    "htmlcs-h67": "decorative-image",
    "htmlcs-1_3_1-h42": "heading-hierarchy",
    "htmlcs-h42": "heading-hierarchy",
    "htmlcs-1_3_1-h43": "table-header",
    "htmlcs-h43": "table-header",
    "htmlcs-1_3_1-h63": "table-header",
    "htmlcs-h63": "table-header",
    "htmlcs-1_3_1-h48": "list-structure",
    "htmlcs-h48": "list-structure",
    "htmlcs-1_3_1-h71": "fieldset-legend",
    "htmlcs-h71": "fieldset-legend",
    "htmlcs-1_3_1-h85": "form-structure",
    "htmlcs-h85": "form-structure",
    "htmlcs-1_4_3-g18": "color-contrast",
    "htmlcs-g18": "color-contrast",
    "htmlcs-1_4_3-g145": "color-contrast",
    "htmlcs-g145": "color-contrast",
    "htmlcs-1_4_6-g17": "color-contrast-enhanced",
    "htmlcs-g17": "color-contrast-enhanced",
    "htmlcs-2_4_1-h64": "frame-title",
    "htmlcs-h64": "frame-title",
    "htmlcs-2_4_2-h25": "page-title",
    "htmlcs-h25": "page-title",
    "htmlcs-3_3_2-h44": "form-label",
    "htmlcs-h44": "form-label",
    "htmlcs-4_1_2-h91": "widget-name",
    "htmlcs-h91": "widget-name",
    "htmlcs-1_3_1-g141": "heading-hierarchy",
    "htmlcs-g141": "heading-hierarchy",

    # Under Normalised short-code mappings:
    "htmlcs-1_3_1-g141": "heading-hierarchy",
    "htmlcs-g141": "heading-hierarchy",

    # Under Raw HTMLCS output intercepts (Structure & Info 1.3.1):
    "wcag2a.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    "wcag2aa.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    "wcag2aaa.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    # -------------------------------------------------------------------------
    # Raw HTMLCS output intercepts (WCAG2A / WCAG2AA / WCAG2AAA)
    # -------------------------------------------------------------------------
    # Non-text Content (1.1.1)
    "wcag2a.principle1.guideline1_1.1_1_1.h37": "missing-alt",
    "wcag2aa.principle1.guideline1_1.1_1_1.h37": "missing-alt",
    "wcag2aaa.principle1.guideline1_1.1_1_1.h37": "missing-alt",
    "wcag2a.principle1.guideline1_1.1_1_1.h67.2": "decorative-image",
    "wcag2aa.principle1.guideline1_1.1_1_1.h67.2": "decorative-image",
    "wcag2aaa.principle1.guideline1_1.1_1_1.h67.2": "decorative-image",

    # Structure & Info (1.3.1)
    "wcag2a.principle1.guideline1_3.1_3_1.h42": "heading-hierarchy",
    "wcag2aa.principle1.guideline1_3.1_3_1.h42": "heading-hierarchy",
    "wcag2aaa.principle1.guideline1_3.1_3_1.h42": "heading-hierarchy",
    "wcag2a.principle1.guideline1_3.1_3_1.h48": "list-structure",
    "wcag2aa.principle1.guideline1_3.1_3_1.h48": "list-structure",
    "wcag2aaa.principle1.guideline1_3.1_3_1.h48": "list-structure",
    "wcag2a.principle1.guideline1_3.1_3_1.h71.samename": "fieldset-legend",
    "wcag2aa.principle1.guideline1_3.1_3_1.h71.samename": "fieldset-legend",
    "wcag2aaa.principle1.guideline1_3.1_3_1.h71.samename": "fieldset-legend",
    "wcag2a.principle1.guideline1_3.1_3_1.h85.2": "form-structure",
    "wcag2aa.principle1.guideline1_3.1_3_1.h85.2": "form-structure",
    "wcag2aaa.principle1.guideline1_3.1_3_1.h85.2": "form-structure",
    "wcag2a.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    "wcag2aa.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",

    # Contrast & Visuals (1.4.3 / 1.4.6 / 1.4.10)
    "wcag2aa.principle1.guideline1_4.1_4_3.g18.fail": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g17.fail": "color-contrast-enhanced",
    "wcag2aa.principle1.guideline1_4.1_4_3.g18.bgimage": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g17.bgimage": "color-contrast",
    "wcag2aa.principle1.guideline1_4.1_4_3.g145.bgimage": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g145.bgimage": "color-contrast",
    "wcag2aa.principle1.guideline1_4.1_4_3_f24.f24.fgcolour": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_3_f24.f24.fgcolour": "color-contrast",
    "wcag2aa.principle1.guideline1_4.1_4_3_f24.f24.bgcolour": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_3_f24.f24.bgcolour": "color-contrast",
    "wcag2aa.principle1.guideline1_4.1_4_3.g18.abs": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g17.abs": "color-contrast-enhanced",
    "wcag2aa.principle1.guideline1_4.1_4_3.g18.alpha": "color-contrast",
    "wcag2aa.principle1.guideline1_4.1_4_10.c32,c31,c33,c38,scr34,g206": "reflow",
    "wcag2aaa.principle1.guideline1_4.1_4_10.c32,c31,c33,c38,scr34,g206": "reflow",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g18.fail": "color-contrast-enhanced",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g18.bgimage": "color-contrast",
    "wcag2aaa.principle1.guideline1_4.1_4_6.g18.abs": "color-contrast-enhanced",
    "WCAG2AAA.Principle1.Guideline1_3.1_3_1_AAA.G141": "heading-hierarchy",

    # Navigable / Bypass Blocks (2.4.1 / 2.4.2 / 2.4.4)
    "wcag2a.principle2.guideline2_4.2_4_1.g1,g123,g124.nosuchid": "bypass-blocks",
    "wcag2aa.principle2.guideline2_4.2_4_1.g1,g123,g124.nosuchid": "bypass-blocks",
    "wcag2aaa.principle2.guideline2_4.2_4_1.g1,g123,g124.nosuchid": "bypass-blocks",
    "wcag2a.principle2.guideline2_4.2_4_2.h25.1": "page-title",
    "wcag2aa.principle2.guideline2_4.2_4_2.h25.1": "page-title",
    "wcag2aaa.principle2.guideline2_4.2_4_2.h25.1": "page-title",

    # Name, Role, Value / Form & Link Names (4.1.2)
    "wcag2a.principle4.guideline4_1.4_1_2.h91.a.nocontent": "link-name",
    "wcag2aa.principle4.guideline4_1.4_1_2.h91.a.nocontent": "link-name",
    "wcag2aaa.principle4.guideline4_1.4_1_2.h91.a.nocontent": "link-name",
    "wcag2a.principle4.guideline4_1.4_1_2.h91.a.placeholder": "link-name",
    "wcag2aa.principle4.guideline4_1.4_1_2.h91.a.placeholder": "link-name",
    "wcag2aaa.principle4.guideline4_1.4_1_2.h91.a.placeholder": "link-name",
    "wcag2a.principle4.guideline4_1.4_1_2.h91.inputtext.name": "form-label",
    "wcag2aa.principle4.guideline4_1.4_1_2.h91.inputtext.name": "form-label",
    "wcag2aaa.principle4.guideline4_1.4_1_2.h91.inputtext.name": "form-label",
    "wcag2a.principle4.guideline4_1.4_1_2.h91.select.value": "form-label",
    "wcag2aa.principle4.guideline4_1.4_1_2.h91.select.value": "form-label",
    "wcag2aaa.principle4.guideline4_1.4_1_2.h91.select.value": "form-label",
    
    # 1.3.1 [G141] & [H48] variants with suffixes
    "wcag2a.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    "wcag2aa.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    "wcag2aaa.principle1.guideline1_3.1_3_1.g141": "heading-hierarchy",
    "wcag2a.principle1.guideline1_3.1_3_1.h48.2": "list-structure",
    "wcag2aa.principle1.guideline1_3.1_3_1.h48.2": "list-structure",
    "wcag2aaa.principle1.guideline1_3.1_3_1.h48.2": "list-structure",

    # 2.4.8 [H59] (Page Location / Breadcrumbs)
    "wcag2a.principle2.guideline2_4.2_4_8.h59.1": "page-location",
    "wcag2aa.principle2.guideline2_4.2_4_8.h59.1": "page-location",
    "wcag2aaa.principle2.guideline2_4.2_4_8.h59.1": "page-location",

    # 2.5.3 [F96] (Label in Name)
    "wcag2a.principle2.guideline2_5.2_5_3.f96": "accessible-name",
    "wcag2aa.principle2.guideline2_5.2_5_3.f96": "accessible-name",
    "wcag2aaa.principle2.guideline2_5.2_5_3.f96": "accessible-name",

    # 4.1.1 [F77] (Parsing / Duplicate IDs)
    "wcag2a.principle4.guideline4_1.4_1_1.f77": "parsing",
    "wcag2aa.principle4.guideline4_1.4_1_1.f77": "parsing",
    "wcag2aaa.principle4.guideline4_1.4_1_1.f77": "parsing",

    # Formats appearing in your debug log:
    "wcag2aaa.principle1.guideline1_3.1_3_1.h48.2": "list-structure",
    "wcag2aaa.principle4.guideline4_1.4_1_1.f77": "parsing",
    "wcag2aaa.principle2.guideline2_5.2_5_3.f96": "accessible-name",
    "wcag2aaa.principle2.guideline2_4.2_4_8.h59.1": "page-breadcrumbs",
    "WCAG2A.Principle1.Guideline1_3.1_3_1.G141": "heading-hierarchy",
    "WCAG2AA.Principle1.Guideline1_3.1_3_1.G141": "heading-hierarchy",
    "WCAG2AAA.Principle1.Guideline1_3.1_3_1.G141": "heading-hierarchy",
    "WCAG2AAA.Principle1.Guideline1_3.1_3_1.H48.2": "list-structure",
    "wcag2aa.principle1.guideline1_3.1_3_1.h49": "emphasis-semantics",
    "wcag2aa.principle2.guideline2_4.2_4_2.h25": "page-title",

    # -------------------------------------------------------------------------
    # Uppercase fallbacks (Pa11y / custom wrappers)
    # -------------------------------------------------------------------------
    "WCAG2A.Principle1.Guideline1_1.1_1_1.H37": "missing-alt",
    "WCAG2AA.Principle1.Guideline1_4.1_4_3.G18.Fail": "color-contrast",
    "WCAG2AA.Principle1.Guideline1_4.1_4_3.G145.Fail": "color-contrast",
    "WCAG2AAA.Principle1.Guideline1_4.1_4_6.G17.Fail": "color-contrast-enhanced",
    "WCAG2AA.Principle4.Guideline4_1.4_1_2.H91.A.NoContent": "link-name",

    # -------------------------------------------------------------------------
    # ARIA Validity Flags
    # -------------------------------------------------------------------------
    "invalidrole": "aria-validity",
    "deprecatedrole": "aria-validity",
    "unsupportedrole": "aria-validity",
    "abstractrole": "aria-validity",
}

CRITERION_DEFAULTS = {
    "1.1.1": "missing-alt",
    "1.3.1": "structure-info",
    "1.4.1": "use-of-color",
    "1.4.3": "color-contrast",
    "1.4.6": "color-contrast-enhanced",
    "1.4.10": "reflow",
    "2.1.1": "keyboard",
    "2.4.1": "bypass-blocks",
    "2.4.2": "page-title",
    "2.4.4": "link-name",
    "2.5.3": "accessible-name",
    "3.2.2": "on-input",
    "3.3.2": "form-label",
    "4.1.1": "parsing",
    "4.1.2": "widget-name",
}

def resolve_canonical_rule(rule: str | None) -> str:
    if not rule:
        return "unknown"

    cleaned = str(rule).strip()
    if not cleaned:
        return "unknown"

    # 1. Check exact dictionary match
    if cleaned in HTMLCS_ALIASES:
        return HTMLCS_ALIASES[cleaned]

    lowered = cleaned.lower()
    if lowered in HTMLCS_ALIASES:
        return HTMLCS_ALIASES[lowered]

    # 2. Dynamic Fallback: Extract WCAG success criterion (e.g. 1.4.10 or 1_4_10)
    match = re.search(r"(\d)[._](\d)[._](\d+)", lowered)
    if match:
        criterion = f"{match.group(1)}.{match.group(2)}.{match.group(3)}"
        if criterion in CRITERION_DEFAULTS:
            return CRITERION_DEFAULTS[criterion]

    return cleaned