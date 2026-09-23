"""
WCAG Mapper & Fallback Engine

Not all accessibility testing tools explicitly link their findings to an official
WCAG Success Criterion. This module acts as a robust fallback, using regex and 
heuristic keyword matching against error messages and rule descriptions to 
infer the correct WCAG ID when it is missing from the raw report.
"""

import re
from analyzer.services.wcag_refs import RULE_WCAG_MAP, resolve_rule_wcag, WCAG_SUCCESS_CRITERIA

# Compiled regex for matching standard WCAG IDs (excluding version dates like 2026.07.13)
WCAG_ID_REGEX = re.compile(r"\b[1-4]\.\d+\.\d+\b")

# Heuristic keyword rules mapped to WCAG IDs (evaluated in order of specificity)
HEURISTIC_RULES = [
    # Visuals & Contrast (Strict/Enhanced first)
    (["color-contrast-enhanced", "7:1"], "1.4.6"),
    (["non-text-contrast", "graphics-contrast"], "1.4.11"),
    (["color-contrast", "text_contrast_sufficient"], "1.4.3"),
    (["style_color_misuse", "color is not used as the only visual means"], "1.4.1"),
    (["text_spacing_valid", "text spacing", "avoid-inline-spacing"], "1.4.12"),
    (["reflow", "320px", "horizontal scroll"], "1.4.10"),
    (["content on hover", "hover or focus"], "1.4.13"),
    (["orientation"], "1.3.4"),

    # Input & Pointer Interactions
    (["target-size-enhanced", "enhanced contrast", "44px"], "2.5.5"),
    (["target-size", "touch target", "target spacing", "24px", "target_spacing_sufficient"], "2.5.8"),
    (["pointer gestures", "multipoint"], "2.5.1"),
    (["dragging", "drag and drop"], "2.5.7"),

    # Keyboard, Focus & Obscuration
    (["element_tabbable_unobscured", "focus-not-obscured", "obscured", "unobscured"], "2.4.11"),
    (["element_tabbable_visible", "visible when it has keyboard focus", "style_focus_visible", "focus visible", "visible focus"], "2.4.7"),
    (["tab order", "focus order"], "2.4.3"),

    # Structure & Semantics
    (["landmark", "banner", "listitem", "table_headers_exists", "table-has-no-headers", "table-header-cell-has-no-scope", "table header", "layout with spaces", "consecutive spaces"], "1.3.1"),
    (["headings-not-nested-properly", "document has no headings", "heading"], "2.4.6"),
    (["table header", "table headers"], "1.3.1"),
    (["reading order"], "1.3.2"),
    (["autocomplete", "input-purpose"], "1.3.5"),

    # Forms, Labels & Errors
    (["label_ref_valid", "input_label_exists"], "3.3.2"),
    (["form-field-has-no-description", "form field"], "3.3.2"),
    (["checkbox", "group"], "1.3.1"),
    (["nested-interactive", "nested interactive", "aria-command-name", "button-name", "select-name", "form-field-name-missing", "command name", "accessible name"], "4.1.2"),
    (["error identification", "page-errors"], "3.3.1"),
    (["error suggestion"], "3.3.3"),
    (["error prevention"], "3.3.4"),

    # Navigation & Links
    (["html_skipnav_exists", "skip_main_exists", "skip link", "bypass", "frame-title-unique"], "2.4.1"),
    (["bookmarks-missing", "bookmark"], "2.4.5"),
    (["link-in-text-block", "link-name", "link-annotation-missing-alt-text", "a_text_purpose", "link"], "2.4.4"),
    (["frame", "iframe"], "2.4.1"),

    # Media & Documents
    (["image-alt", "image-alt-text-missing", "figure-missing-alt", "area_alt_exists", "area-alt", "imagemap_alt_exists", "alt text"], "1.1.1"),
    (["document is not tagged", "document-is-not-tagged", "tagged pdf", "text_quoted_correctly"], "1.3.1"),
    (["document-metadata-is-missing-language-property", "document-language-is-not-set", "document language", "language is not set", "html_lang_exists", "html-has-lang"], "3.1.1"),
    (["document-metadata-is-missing-title-property", "document-has-no-title", "document-title-is-missing", "document title", "title property", "page_title_exists"], "2.4.2"),
    (["caption_track_exists", "video-caption"], "1.2.2"),

    # ARIA & Status
    (["status message", "aria-live"], "4.1.3"),
    (["duplicate-id-active", "element_id_unique"], "4.1.1"),
]


def extract_wcag_from_text(text: str | None) -> str | None:
    """Uses regex to scrape standard WCAG IDs directly from text, excluding version dates."""
    if not text:
        return None

    match = WCAG_ID_REGEX.search(str(text))
    if match:
        wcag_id = match.group(0)
        if wcag_id in WCAG_SUCCESS_CRITERIA:
            return wcag_id

    return None


def guess_wcag_from_message(message: str | None) -> str | None:
    """A heuristic fallback searching for known terminology inside a message."""
    if not message:
        return None

    msg = str(message).lower()
    for keywords, wcag_id in HEURISTIC_RULES:
        if any(kw in msg for kw in keywords):
            return wcag_id

    return None


def ensure_wcag(row: dict) -> str | None:
    """
    The main resolution pipeline for determining a WCAG criteria.
    Attempts strict mapping first, then falls back to heuristic string matching.
    """
    rule = str(
        row.get("ruleId")
        or row.get("rule_id")
        or row.get("rule")
        or ""
    ).strip().lower()

    # 1. Attempt exact rule mapping
    mapped = resolve_rule_wcag(rule)
    if mapped:
        return mapped
    if rule in RULE_WCAG_MAP:
        return RULE_WCAG_MAP[rule]

    # 2. Attempt exact rule mapping with underscores/hyphens normalized
    normalized_rule = rule.replace("-", "_")
    mapped = resolve_rule_wcag(normalized_rule)
    if mapped:
        return mapped

    # 3. Attempt to extract a valid raw WCAG ID from the rule string itself
    match = WCAG_ID_REGEX.search(rule)
    if match:
        wcag_id = match.group(0)
        if wcag_id in WCAG_SUCCESS_CRITERIA:
            return wcag_id

    # 4. Fallback: Concatenate all available text and perform heuristic keyword mapping
    message = str(row.get("message", "") or "")
    help_url = str(row.get("help", "") or row.get("helpUrl", "") or "")
    description = str(row.get("description", "") or "")
    combined = f"{rule} {normalized_rule} {message} {description} {help_url}".lower()

    for keywords, wcag_id in HEURISTIC_RULES:
        if any(kw in combined for kw in keywords):
            return wcag_id

    # 5. Final pass using validated standard string extractors
    return (
        extract_wcag_from_text(message)
        or extract_wcag_from_text(help_url)
        or extract_wcag_from_text(description)
        or guess_wcag_from_message(message)
        or guess_wcag_from_message(description)
    )