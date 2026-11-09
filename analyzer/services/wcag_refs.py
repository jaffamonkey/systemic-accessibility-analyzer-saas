"""
WCAG Reference Taxonomy

The master lookup table for official WCAG 2.2 Success Criteria. 
It contains the exact titles, levels (A/AA/AAA), and W3C documentation URLs.
It also provides helper functions to hydrate proprietary rule strings with 
official WCAG metadata.
"""

import re
from analyzer.services.wcag_techniques import WCAG_TECHNIQUES

BASE_W3C_URL = "https://www.w3.org/WAI/WCAG22/Understanding/"

# The master taxonomy of WCAG 2.2 Success Criteria
WCAG_SUCCESS_CRITERIA = {
  "1.1.1": {"title": "Non-text Content", "level": "A", "url": f"{BASE_W3C_URL}non-text-content.html"},
  "1.2.1": {"title": "Audio-only and Video-only (Prerecorded)", "level": "A", "url": f"{BASE_W3C_URL}audio-only-and-video-only-prerecorded.html"},
  "1.2.2": {"title": "Captions (Prerecorded)", "level": "A", "url": f"{BASE_W3C_URL}captions-prerecorded.html"},
  "1.2.3": {"title": "Audio Description or Media Alternative (Prerecorded)", "level": "A", "url": f"{BASE_W3C_URL}audio-description-or-media-alternative-prerecorded.html"},
  "1.2.4": {"title": "Captions (Live)", "level": "AA", "url": f"{BASE_W3C_URL}captions-live.html"},
  "1.2.5": {"title": "Audio Description (Prerecorded)", "level": "AA", "url": f"{BASE_W3C_URL}audio-description-prerecorded.html"},
  "1.2.6": {"title": "Sign Language (Prerecorded)", "level": "AAA", "url": f"{BASE_W3C_URL}sign-language-prerecorded.html"},
  "1.2.7": {"title": "Extended Audio Description (Prerecorded)", "level": "AAA", "url": f"{BASE_W3C_URL}extended-audio-description-prerecorded.html"},
  "1.2.8": {"title": "Media Alternative (Prerecorded)", "level": "AAA", "url": f"{BASE_W3C_URL}media-alternative-prerecorded.html"},
  "1.2.9": {"title": "Audio-only (Live)", "level": "AAA", "url": f"{BASE_W3C_URL}audio-only-live.html"},
  "1.3.1": {"title": "Info and Relationships", "level": "A", "url": f"{BASE_W3C_URL}info-and-relationships.html"},
  "1.3.2": {"title": "Meaningful Sequence", "level": "A", "url": f"{BASE_W3C_URL}meaningful-sequence.html"},
  "1.3.3": {"title": "Sensory Characteristics", "level": "A", "url": f"{BASE_W3C_URL}sensory-characteristics.html"},
  "1.3.4": {"title": "Orientation", "level": "AA", "url": f"{BASE_W3C_URL}orientation.html"},
  "1.3.5": {"title": "Identify Input Purpose", "level": "AA", "url": f"{BASE_W3C_URL}identify-input-purpose.html"},
  "1.3.6": {"title": "Identify Purpose", "level": "AAA", "url": f"{BASE_W3C_URL}identify-purpose.html"},
  "1.4.1": {"title": "Use of Color", "level": "A", "url": f"{BASE_W3C_URL}use-of-color.html"},
  "1.4.2": {"title": "Audio Control", "level": "A", "url": f"{BASE_W3C_URL}audio-control.html"},
  "1.4.3": {"title": "Contrast (Minimum)", "level": "AA", "url": f"{BASE_W3C_URL}contrast-minimum.html"},
  "1.4.4": {"title": "Resize text", "level": "AA", "url": f"{BASE_W3C_URL}resize-text.html"},
  "1.4.5": {"title": "Images of Text", "level": "AA", "url": f"{BASE_W3C_URL}images-of-text.html"},
  "1.4.6": {"title": "Contrast (Enhanced)", "level": "AAA", "url": f"{BASE_W3C_URL}contrast-enhanced.html"},
  "1.4.7": {"title": "Low or No Background Audio", "level": "AAA", "url": f"{BASE_W3C_URL}low-or-no-background-audio.html"},
  "1.4.8": {"title": "Visual Presentation", "level": "AAA", "url": f"{BASE_W3C_URL}visual-presentation.html"},
  "1.4.9": {"title": "Images of Text (No Exception)", "level": "AAA", "url": f"{BASE_W3C_URL}images-of-text-no-exception.html"},
  "1.4.10": {"title": "Reflow", "level": "AA", "url": f"{BASE_W3C_URL}reflow.html"},
  "1.4.11": {"title": "Non-text Contrast", "level": "AA", "url": f"{BASE_W3C_URL}non-text-contrast.html"},
  "1.4.12": {"title": "Text Spacing", "level": "AA", "url": f"{BASE_W3C_URL}text-spacing.html"},
  "1.4.13": {"title": "Content on Hover or Focus", "level": "AA", "url": f"{BASE_W3C_URL}content-on-hover-or-focus.html"},
  "2.1.1": {"title": "Keyboard", "level": "A", "url": f"{BASE_W3C_URL}keyboard.html"},
  "2.1.2": {"title": "No Keyboard Trap", "level": "A", "url": f"{BASE_W3C_URL}no-keyboard-trap.html"},
  "2.1.3": {"title": "Keyboard (No Exception)", "level": "AAA", "url": f"{BASE_W3C_URL}keyboard-no-exception.html"},
  "2.1.4": {"title": "Character Key Shortcuts", "level": "A", "url": f"{BASE_W3C_URL}character-key-shortcuts.html"},
  "2.2.1": {"title": "Timing Adjustable", "level": "A", "url": f"{BASE_W3C_URL}timing-adjustable.html"},
  "2.2.2": {"title": "Pause, Stop, Hide", "level": "A", "url": f"{BASE_W3C_URL}pause-stop-hide.html"},
  "2.2.3": {"title": "No Timing", "level": "AAA", "url": f"{BASE_W3C_URL}no-timing.html"},
  "2.2.4": {"title": "Interruptions", "level": "AAA", "url": f"{BASE_W3C_URL}interruptions.html"},
  "2.2.5": {"title": "Re-authenticating", "level": "AAA", "url": f"{BASE_W3C_URL}re-authenticating.html"},
  "2.2.6": {"title": "Timeouts", "level": "AAA", "url": f"{BASE_W3C_URL}timeouts.html"},
  "2.3.1": {"title": "Three Flashes or Below Threshold", "level": "A", "url": f"{BASE_W3C_URL}three-flashes-or-below-threshold.html"},
  "2.3.2": {"title": "Three Flashes", "level": "AAA", "url": f"{BASE_W3C_URL}three-flashes.html"},
  "2.3.3": {"title": "Animation from Interactions", "level": "AAA", "url": f"{BASE_W3C_URL}animation-from-interactions.html"},
  "2.4.1": {"title": "Bypass Blocks", "level": "A", "url": f"{BASE_W3C_URL}bypass-blocks.html"},
  "2.4.2": {"title": "Page Titled", "level": "A", "url": f"{BASE_W3C_URL}page-titled.html"},
  "2.4.3": {"title": "Focus Order", "level": "A", "url": f"{BASE_W3C_URL}focus-order.html"},
  "2.4.4": {"title": "Link Purpose (In Context)", "level": "A", "url": f"{BASE_W3C_URL}link-purpose-in-context.html"},
  "2.4.5": {"title": "Multiple Ways", "level": "AA", "url": f"{BASE_W3C_URL}multiple-ways.html"},
  "2.4.6": {"title": "Headings and Labels", "level": "AA", "url": f"{BASE_W3C_URL}headings-and-labels.html"},
  "2.4.7": {"title": "Focus Visible", "level": "AA", "url": f"{BASE_W3C_URL}focus-visible.html"},
  "2.4.8": {"title": "Location", "level": "AAA", "url": f"{BASE_W3C_URL}location.html"},
  "2.4.9": {"title": "Link Purpose (Link Only)", "level": "AAA", "url": f"{BASE_W3C_URL}link-purpose-link-only.html"},
  "2.4.10": {"title": "Section Headings", "level": "AAA", "url": f"{BASE_W3C_URL}section-headings.html"},
  "2.4.11": {"title": "Focus Not Obscured (Minimum)", "level": "AA", "url": f"{BASE_W3C_URL}focus-not-obscured-minimum.html"},
  "2.4.12": {"title": "Focus Not Obscured (Enhanced)", "level": "AAA", "url": f"{BASE_W3C_URL}focus-not-obscured-enhanced.html"},
  "2.4.13": {"title": "Focus Appearance", "level": "AAA", "url": f"{BASE_W3C_URL}focus-appearance.html"},
  "2.5.1": {"title": "Pointer Gestures", "level": "A", "url": f"{BASE_W3C_URL}pointer-gestures.html"},
  "2.5.2": {"title": "Pointer Cancellation", "level": "A", "url": f"{BASE_W3C_URL}pointer-cancellation.html"},
  "2.5.3": {"title": "Label in Name", "level": "A", "url": f"{BASE_W3C_URL}label-in-name.html"},
  "2.5.4": {"title": "Motion Actuation", "level": "A", "url": f"{BASE_W3C_URL}motion-actuation.html"},
  "2.5.5": {"title": "Target Size (Enhanced)", "level": "AAA", "url": f"{BASE_W3C_URL}target-size-enhanced.html"},
  "2.5.6": {"title": "Concurrent Input Mechanisms", "level": "AAA", "url": f"{BASE_W3C_URL}concurrent-input-mechanisms.html"},
  "2.5.7": {"title": "Dragging Movements", "level": "AA", "url": f"{BASE_W3C_URL}dragging-movements.html"},
  "2.5.8": {"title": "Target Size (Minimum)", "level": "AA", "url": f"{BASE_W3C_URL}target-size-minimum.html"},
  "3.1.1": {"title": "Language of Page", "level": "A", "url": f"{BASE_W3C_URL}language-of-page.html"},
  "3.1.2": {"title": "Language of Parts", "level": "AA", "url": f"{BASE_W3C_URL}language-of-parts.html"},
  "3.1.3": {"title": "Unusual Words", "level": "AAA", "url": f"{BASE_W3C_URL}unusual-words.html"},
  "3.1.4": {"title": "Abbreviations", "level": "AAA", "url": f"{BASE_W3C_URL}abbreviations.html"},
  "3.1.5": {"title": "Reading Level", "level": "AAA", "url": f"{BASE_W3C_URL}reading-level.html"},
  "3.1.6": {"title": "Pronunciation", "level": "AAA", "url": f"{BASE_W3C_URL}pronunciation.html"},
  "3.2.1": {"title": "On Focus", "level": "A", "url": f"{BASE_W3C_URL}on-focus.html"},
  "3.2.2": {"title": "On Input", "level": "A", "url": f"{BASE_W3C_URL}on-input.html"},
  "3.2.3": {"title": "Consistent Navigation", "level": "AA", "url": f"{BASE_W3C_URL}consistent-navigation.html"},
  "3.2.4": {"title": "Consistent Identification", "level": "AA", "url": f"{BASE_W3C_URL}consistent-identification.html"},
  "3.2.5": {"title": "Change on Request", "level": "AAA", "url": f"{BASE_W3C_URL}change-on-request.html"},
  "3.2.6": {"title": "Consistent Help", "level": "A", "url": f"{BASE_W3C_URL}consistent-help.html"},
  "3.3.1": {"title": "Error Identification", "level": "A", "url": f"{BASE_W3C_URL}error-identification.html"},
  "3.3.2": {"title": "Labels or Instructions", "level": "A", "url": f"{BASE_W3C_URL}labels-or-instructions.html"},
  "3.3.3": {"title": "Error Suggestion", "level": "AA", "url": f"{BASE_W3C_URL}error-suggestion.html"},
  "3.3.4": {"title": "Error Prevention (Legal, Financial, Data)", "level": "AA", "url": f"{BASE_W3C_URL}error-prevention-legal-financial-data.html"},
  "3.3.5": {"title": "Help", "level": "AAA", "url": f"{BASE_W3C_URL}help.html"},
  "3.3.6": {"title": "Error Prevention (All)", "level": "AAA", "url": f"{BASE_W3C_URL}error-prevention-all.html"},
  "3.3.7": {"title": "Redundant Entry", "level": "A", "url": f"{BASE_W3C_URL}redundant-entry.html"},
  "3.3.8": {"title": "Accessible Authentication (Minimum)", "level": "AA", "url": f"{BASE_W3C_URL}accessible-authentication-minimum.html"},
  "3.3.9": {"title": "Accessible Authentication (Enhanced)", "level": "AAA", "url": f"{BASE_W3C_URL}accessible-authentication-enhanced.html"},
  "4.1.1": {"title": "Parsing", "level": "A", "url": f"{BASE_W3C_URL}parsing.html"},
  "4.1.2": {"title": "Name, Role, Value", "level": "A", "url": f"{BASE_W3C_URL}name-role-value.html"},
  "4.1.3": {"title": "Status Messages", "level": "AA", "url": f"{BASE_W3C_URL}status-messages.html"},
}

# Strict dictionary mapping common proprietary tool rules directly to a WCAG ID
RULE_WCAG_MAP = {
    # ARIA & Controls
    "aria-allowed-attr": "4.1.2",
    "aria-command-name": "4.1.2",
    "aria-required-attr": "4.1.2",
    "aria-required-children": "4.1.2",
    "aria-required-parent": "4.1.2",
    "aria-roles": "4.1.2",
    "aria-valid-attr": "4.1.2",
    "aria-valid-attr-value": "4.1.2",
    "button-name": "4.1.2",
    "frame-title": "4.1.2",
    "nested-interactive": "4.1.2",
    "select-name": "4.1.2",
    "form-field-name-missing": "4.1.2",
    
    # Landmark & Structure
    "landmark-no-duplicate-banner": "1.3.1",
    "aria_banner_label_unique": "1.3.1",
    "input_checkboxes_grouped": "1.3.1",
    "label": "1.3.1",
    "list": "1.3.1",
    "listitem": "1.3.1",
    "document-not-tagged": "1.3.1",
    "table-has-no-headers": "1.3.1",
    "table-header-cell-has-no-scope": "1.3.1",
    "table_headers_exists": "1.3.1",
    "pdf-layout-with-spaces": "1.3.1",
    "text_quoted_correctly": "1.3.1",
    "document-reading-order-is-incorrect": "1.3.2",
    "autocomplete-valid": "1.3.5",

    # Visuals & Contrast
    "color-contrast": "1.4.3",
    "color-contrast-enhanced": "1.4.6",
    "style_color_misuse": "1.4.1",
    "meta-viewport": "1.4.4",
    "meta-viewport-large": "1.4.4",
    "text_spacing_valid": "1.4.12",
    "avoid-inline-spacing": "1.4.12",

    # Navigation & Links
    "frame-title-unique": "2.4.1",
    "html_skipnav_exists": "2.4.1",
    "document-metadata-is-missing-title-property": "2.4.2",
    "document-has-no-title": "2.4.2",
    "document-title-is-missing": "2.4.2",
    "document-title-not-showing-in-window-title-bar": "2.4.2",
    "document-tab-order-does-not-match-structure": "2.4.3",
    "link-in-text-block": "2.4.4",
    "link-name": "2.4.4",
    "link-annotation-missing-alt-text": "2.4.4",
    "bookmarks-missing": "2.4.5",
    "headings-not-nested-properly": "2.4.6",
    "document-has-no-headings": "2.4.6",
    "element_tabbable_visible": "2.4.7",
    "style_focus_visible": "2.4.7",
    "focus-not-obscured": "2.4.11",

    # Input & Touch Targets
    "target-size": "2.5.8",
    "target_spacing_sufficient": "2.5.8",

    # Media & Images
    "image-alt": "1.1.1",
    "image-alt-text-missing": "1.1.1",
    "figure-missing-alt": "1.1.1",
    "video-caption": "1.2.2",
    "caption_track_exists": "1.2.2",

    # Language
    "document-language-is-not-set": "3.1.1",
    "html-has-lang": "3.1.1",
    "html-lang-valid": "3.1.1",
    "valid-lang": "3.1.2",

    # Errors & Form Guidance
    "page-errors": "3.3.1",
    "label_ref_valid": "3.3.2",
    "form-field-has-no-description": "3.3.2",

    # Legacy Parsing
    "duplicate-id-active": "4.1.1",
    "duplicate-id": "4.1.1",
}

def get_canonical_rule_key(rule_id: str, wcag_code: str = None) -> str:
    """
    Acts as a first-pass gate to resolve any proprietary tool rule ID 
    to its definitive canonical WCAG Success Criterion.
    """
    if wcag_code:
        cleaned_wcag = str(wcag_code).strip()
        if cleaned_wcag in WCAG_SUCCESS_CRITERIA:
            return cleaned_wcag
            
    if not rule_id:
        return "unknown-rule"
        
    normalized_id = str(rule_id).strip().lower()
    
    # Check direct mapping or normalized variants
    resolved = (
        RULE_WCAG_MAP.get(normalized_id)
        or RULE_WCAG_MAP.get(normalized_id.replace("-", "_"))
        or RULE_WCAG_MAP.get(normalized_id.replace("_", "-"))
    )
    
    # Fallback to normalized slug if no direct WCAG mapping exists yet
    return resolved or normalized_id

def extract_wcag_technique(rule_text: str | None) -> str | None:
    """Extracts technique tags (e.g., [G18]) from embedded HTMLCS rule strings."""
    if not rule_text:
        return None

    match = re.search(r"\[(.*?)\]", str(rule_text))
    return match.group(1) if match else None


def enrich_wcag_rule(rule: str | None) -> str | None:
    """Combines a base WCAG rule with its official W3C title and technique description."""
    if not rule:
        return rule

    match = re.match(r"([\d\.]+)\s*\[([A-Z0-9]+)\]", str(rule))
    if not match:
        return rule

    wcag_id, technique = match.groups()
    ref = WCAG_SUCCESS_CRITERIA.get(wcag_id, {})
    title = ref.get("title", "")
    tech = WCAG_TECHNIQUES.get(technique, {})
    tech_desc = tech.get("description", "")

    if tech_desc:
        return f"{wcag_id} – {title} ({technique}: {tech_desc})"
    if title:
        return f"{wcag_id} – {title}"
    return rule


def resolve_rule_wcag(rule_id: str) -> str | None:
    """Look up a WCAG ID from a raw rule name, normalizing hyphens/underscores automatically."""
    if not rule_id:
        return None
    cleaned = str(rule_id).strip().lower()
    return (
        RULE_WCAG_MAP.get(cleaned)
        or RULE_WCAG_MAP.get(cleaned.replace("-", "_"))
        or RULE_WCAG_MAP.get(cleaned.replace("_", "-"))
    )


def resolve_wcag_level(wcag_id: str) -> str | None:
    """Returns the conformance level (A, AA, AAA) for a given WCAG criterion."""
    if not wcag_id:
        return None
    ref = WCAG_SUCCESS_CRITERIA.get(str(wcag_id).strip())
    return ref.get("level") if ref else None


def slugify_title(title: str) -> str:
    """Cleans a string for use as an ID or CSS class name using a single regex pass."""
    if not title:
        return ""

    # Strip out non-alphanumeric characters (except spaces and hyphens), then collapse spaces to hyphens
    cleaned = re.sub(r"[^\w\s-]", "", title.lower())
    return re.sub(r"[-\s]+", "-", cleaned).strip("-")