"""
WCAG Mapper & Fallback Engine

Not all accessibility testing tools explicitly link their findings to an official
WCAG Success Criterion. This module acts as a robust fallback, using regex and 
heuristic keyword matching against error messages and rule descriptions to 
infer the correct WCAG ID when it is missing from the raw report.
"""

import re
from analyzer.services.wcag_refs import RULE_WCAG_MAP, resolve_rule_wcag, WCAG_SUCCESS_CRITERIA


def extract_wcag_from_text(text: str | None) -> str | None:
    """Uses regex to scrape standard WCAG IDs (e.g., '1.4.3', '1.4.10', '2.4.11') directly from text, excluding version dates."""
    if not text:
        return None

    # Restrict match to valid WCAG principle prefixes [1-4] to prevent matching date stamps like 2026.07.13
    match = re.search(r"\b[1-4]\.\d+\.\d+\b", str(text))
    if match:
        wcag_id = match.group(0)
        if wcag_id in WCAG_SUCCESS_CRITERIA:
            return wcag_id

    return None


def guess_wcag_from_message(message: str | None) -> str | None:
    """
    A brute-force heuristic fallback. Searches for known terminology inside
    a tool's error message to guess the most likely WCAG criterion.
    """
    if not message:
        return None

    msg = str(message).lower()

    # Visuals & Contrast
    if "enhanced contrast" in msg or "7:1" in msg or "color-contrast-enhanced" in msg: return "1.4.6"
    if "non-text contrast" in msg or "ui component contrast" in msg: return "1.4.11"
    if "contrast" in msg: return "1.4.3"
    if "reflow" in msg or "320px" in msg or "horizontal scroll" in msg: return "1.4.10"
    if "text spacing" in msg or "spacing must be adjustable" in msg or "inline spacing" in msg: return "1.4.12"
    if "content on hover" in msg or "hover or focus" in msg: return "1.4.13"
    if "orientation" in msg: return "1.3.4"

    # Input & Pointer Interactions
    if "target size (enhanced)" in msg or "44px" in msg: return "2.5.5"
    if "target size" in msg or "touch target" in msg or "target spacing" in msg or "24px" in msg: return "2.5.8"
    if "pointer gestures" in msg or "multipoint" in msg: return "2.5.1"
    if "dragging" in msg or "drag and drop" in msg: return "2.5.7"

    # Keyboard, Focus & Obscuration
    if "obscured" in msg or "unobscured" in msg or "focus-not-obscured" in msg: return "2.4.11"
    if "focus visible" in msg or "visible focus" in msg: return "2.4.7"
    if "tab order" in msg or "focus order" in msg: return "2.4.3"

    # Structure & Semantics
    if "heading" in msg: return "2.4.6"
    if "table header" in msg or "table headers" in msg: return "1.3.1"
    if "reading order" in msg: return "1.3.2"
    if "autocomplete" in msg or "input purpose" in msg: return "1.3.5"

    # Forms, Labels & Errors
    if "label" in msg and "form" not in msg: return "3.3.2"
    if "form field" in msg and "description" in msg: return "3.3.2"
    if "checkbox" in msg and "group" in msg: return "1.3.1"
    if "command name" in msg or "accessible name" in msg: return "4.1.2"
    if "nested interactive" in msg or "interactive controls must not be nested" in msg: return "4.1.2"
    if "error identification" in msg: return "3.3.1"
    if "error suggestion" in msg: return "3.3.3"
    if "error prevention" in msg: return "3.3.4"

    # Navigation & Links
    if "skip link" in msg or "bypass" in msg: return "2.4.1"
    if "bookmark" in msg: return "2.4.5"
    if "link" in msg and "purpose" in msg: return "2.4.4"
    if "frame" in msg or "iframe" in msg: return "2.4.1"

    # Media & Documents
    if "alt text" in msg and ("image" in msg or "figure" in msg): return "1.1.1"
    if "document is not tagged" in msg or "tagged pdf" in msg: return "1.3.1"
    if "document language" in msg or "language is not set" in msg: return "3.1.1"
    if "title property" in msg or "document title" in msg: return "2.4.2"

    # ARIA & Status
    if "status message" in msg or "aria-live" in msg: return "4.1.3"

    return None


def ensure_wcag(row: dict) -> str | None:
    """
    The main resolution pipeline for determining a WCAG criteria.
    Attempts strict mapping first, then falls back to heuristic string matching
    on the combined description and help URLs.
    """
    rule = str(
        row.get("ruleId")
        or row.get("rule_id")
        or row.get("rule")
        or ""
    ).strip().lower()

    # 1. Attempt exact rule mapping
    mapped = resolve_rule_wcag(rule)
    if mapped: return mapped
    if rule in RULE_WCAG_MAP: return RULE_WCAG_MAP[rule]

    # 2. Attempt exact rule mapping with underscores
    normalized_rule = rule.replace("-", "_")
    mapped = resolve_rule_wcag(normalized_rule)
    if mapped: return mapped

    # 3. Attempt to extract a valid raw WCAG ID from the rule string itself
    match = re.search(r"\b[1-4]\.\d+\.\d+\b", rule)
    if match:
        wcag_id = match.group(0)
        if wcag_id in WCAG_SUCCESS_CRITERIA:
            return wcag_id

    # 4. Fallback: Concatenate all available text and perform heuristic keyword mapping
    message = str(row.get("message", "") or "")
    help_url = str(row.get("help", "") or row.get("helpUrl", "") or "")
    description = str(row.get("description", "") or "")
    combined = f"{rule} {normalized_rule} {message} {description} {help_url}".lower()

    # Core Structural Issues
    if "landmark" in combined or "banner" in combined: return "1.3.1"
    if "listitem" in combined: return "1.3.1"
    if "table_headers_exists" in combined or "table-has-no-headers" in combined or "table-header-cell-has-no-scope" in combined or "table header" in combined: return "1.3.1"
    if "layout with spaces" in combined or "consecutive spaces" in combined: return "1.3.1"
    if "checkbox" in combined and "group" in combined: return "1.3.1"
    if "headings-not-nested-properly" in combined or "document has no headings" in combined: return "2.4.6"
    if "autocomplete" in combined or "input-purpose" in combined: return "1.3.5"

    # Focus, Obscuration & Interaction
    if "element_tabbable_unobscured" in combined or "focus-not-obscured" in combined or "unobscured" in combined: return "2.4.11"
    if "target-size-enhanced" in combined: return "2.5.5"
    if "target-size" in combined or "target size" in combined or "target spacing" in combined or "target_spacing_sufficient" in combined: return "2.5.8"
    if "nested-interactive" in combined or "nested interactive" in combined: return "4.1.2"
    if "aria-command-name" in combined or "button-name" in combined or "select-name" in combined or "form-field-name-missing" in combined: return "4.1.2"
    if "aria_eventhandler_role_valid" in combined: return "4.1.2"
    if "element_tabbable_visible" in combined or "visible when it has keyboard focus" in combined or "style_focus_visible" in combined: return "2.4.7"
    if "duplicate-id-active" in combined or "element_id_unique" in combined: return "4.1.1"

    # Visuals & Contrast (Strict/Enhanced first)
    if "color-contrast-enhanced" in combined or "7:1" in combined: return "1.4.6"
    if "non-text-contrast" in combined or "graphics-contrast" in combined: return "1.4.11"
    if "color-contrast" in combined or "text_contrast_sufficient" in combined: return "1.4.3"
    if "style_color_misuse" in combined or "color is not used as the only visual means" in combined: return "1.4.1"
    if "text_spacing_valid" in combined or "text spacing" in combined or "avoid-inline-spacing" in combined: return "1.4.12"
    if "reflow" in combined or "320px" in combined: return "1.4.10"

    # Media & Links
    if "image-alt" in combined or "image-alt-text-missing" in combined or "figure-missing-alt" in combined or ("alt text" in combined and ("image" in combined or "figure" in combined)): return "1.1.1"
    if "area_alt_exists" in combined or "area-alt" in combined or "area alt" in combined: return "1.1.1"
    if "imagemap_alt_exists" in combined or "imagemap alt" in combined: return "1.1.1"
    if "caption_track_exists" in combined or "caption track" in combined or "video-caption" in combined or "video caption" in combined: return "1.2.2"
    if "link-in-text-block" in combined or "link-name" in combined or "link-annotation-missing-alt-text" in combined or "a_text_purpose" in combined: return "2.4.4"

    # Frames, Navigation & Documents
    if "frame-title-unique" in combined: return "2.4.1"
    if "frame-title" in combined or "frame_title_exists" in combined: return "4.1.2"
    if "html_skipnav_exists" in combined or "skip_main_exists" in combined or "bypass repeated blocks" in combined: return "2.4.1"
    if "document-is-not-tagged" in combined or "document not tagged" in combined or "tagged pdf" in combined or "text_quoted_correctly" in combined or "text quoted correctly" in combined: return "1.3.1"
    if "document-metadata-is-missing-language-property" in combined or "document-language-is-not-set" in combined or "document language" in combined or "language is not set" in combined or "html_lang_exists" in combined or "html-has-lang" in combined or "html has lang" in combined: return "3.1.1"
    if "document-metadata-is-missing-title-property" in combined or "document-has-no-title" in combined or "document-title-is-missing" in combined or "document title" in combined or "title property" in combined or "page_title_exists" in combined: return "2.4.2"
    if "document-reading-order-is-incorrect" in combined or "reading order" in combined: return "1.3.2"
    if "document-tab-order-does-not-match-structure" in combined or "tab order" in combined: return "2.4.3"

    # Forms & Errors
    if "label_ref_valid" in combined or "input_label_exists" in combined: return "3.3.2"
    if "form-field-has-no-description" in combined or ("form field" in combined and "description" in combined): return "3.3.2"
    if "page-errors" in combined: return "3.3.1"
    if "bookmarks-missing" in combined or "bookmark" in combined: return "2.4.5"

    # 5. Final pass using validated standard string extractors
    wcag = extract_wcag_from_text(message) or extract_wcag_from_text(help_url) or extract_wcag_from_text(description)
    if wcag: return wcag

    wcag = guess_wcag_from_message(message) or guess_wcag_from_message(description)
    if wcag: return wcag

    return None