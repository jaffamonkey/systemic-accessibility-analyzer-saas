from analyzer.adapters.registry import register_adapter
import re
from analyzer.services.rule_aliases import IBM_ALIASES
from analyzer.services.wcag_rules import WCAG_RULE_MAP

def detect_ibm(data):
    return isinstance(data, dict) and ("results" in data or "report" in data)


SEVERITY_MAP = {
    "violation": "serious",
    "potentialviolation": "moderate",
    "recommendation": "minor",
}


IBM_RULE_WCAG_MAP = {
    "html_lang_exists": (["3.1.1"], "A"),
    "label-content-exists": (["2.5.3"], "A"),
    "html_skipnav_exists": (["2.4.1"], "A"),
    "table_headers_exists": (["1.3.1"], "A"),
    "img_alt_valid": (["1.1.1"], "A"),
    "input_label_exists": (["3.3.2", "4.1.2"], "A"),
    "area_alt_exists": (["1.1.1"], "A"),
    "a_text_purpose": (["2.4.4"], "A"),
    "imagemap_alt_exists": (["1.1.1"], "A"),
    "style_color_misuse": (["1.3.3"], "A"),
    "text_contrast_sufficient": (["1.4.3"], "AA"),
    "element_tabbable_visible": (["2.4.7"], "AA"),
    "aria_descendant_valid": (["1.3.1"], "A"),
    "style_focus_visible": (["2.4.7"], "AA"),
    "text_sensory_misuse": (["1.3.3"], "A"),
    "element_tabbable_unobscured": (["2.4.11"], "AA"),
    "element_tabbable_role_valid": (["4.1.2"], "A"),
    "element_id_unique": (["4.1.1"], "A"),
    "aria_form_label_unique": (["1.3.1"], "A"),
    "aria_role_valid": (["4.1.2"], "A"),
    "aria_parent_required": (["1.3.1"], "A"),
    "widget_tabbable_exists": (["2.1.1"], "A"),
    "blockquote_cite_exists": (["Best Practice"], None),
    "aria_attribute_valid": (["4.1.2"], "A"),
    "aria_hidden_nontabbable": (["4.1.2"], "A"),
    "aria_id_unique": (["4.1.1"], "A"),
    "aria_keyboard_handler_exists": (["2.1.1"], "A"),
    "aria_widget_labelled": (["4.1.2"], "A"),
    "form_submit_button_exists": (["3.2.2"], "A"),
    "list_markup_review": (["1.3.1"], "A"),
}


def _normalize_severity(level):
    if level is None:
        return "moderate"
    return SEVERITY_MAP.get(str(level).strip().lower(), "moderate")


def _normalize_identifier(val):
    if not val or not isinstance(val, str):
        return ""
    s = val.strip()
    # Normalize code identifiers to kebab-case while leaving prose messages untouched
    if " " not in s:
        return s.replace("_", "-").lower()
    return s

# def _wcag_for_rule(rule_id):
#     if not rule_id:
#         return [], None
    
#     clean_id = str(rule_id).strip().lower()
#     norm_id = clean_id.replace("_", "-")
    
#     # Resolve via alias or fallback to normalized ID
#     canonical = IBM_ALIASES.get(clean_id) or IBM_ALIASES.get(norm_id) or clean_id
    
#     wcag_code = (
#         WCAG_RULE_MAP.get(canonical)
#         or WCAG_RULE_MAP.get(canonical.replace("-", "_"))
#         or WCAG_RULE_MAP.get(canonical.replace("_", "-"))
#     )
    
#     if wcag_code:
#         return [wcag_code], "A"
#     return [], None

def _wcag_for_rule(rule_id):
    if not rule_id:
        return [], None
        
    clean_id = str(rule_id).strip().lower().replace("-", "_")
    
    # 1. Check the primary explicit map first
    key = clean_id
    if key in IBM_RULE_WCAG_MAP:
        return IBM_RULE_WCAG_MAP[key]
        
    # 2. Smart Keyword Catch-All Heuristic for unknown rule IDs
    if "contrast" in clean_id:
        return ["1.4.3"], "AA"
    if "alt" in clean_id or "image" in clean_id or "graphics" in clean_id:
        return ["1.1.1"], "A"
    if "aria" in clean_id or "role" in clean_id:
        return ["4.1.2"], "A"
    if "lang" in clean_id:
        return ["3.1.1"], "A"
    if "focus" in clean_id:
        return ["2.4.7"], "AA"
    if "heading" in clean_id:
        return ["2.4.6"], "AA"
    if "label" in clean_id or "name" in clean_id:
        return ["3.3.2"], "A"
    if "table" in clean_id:
        return ["1.3.1"], "A"
    if "keyboard" in clean_id or "tabbable" in clean_id:
        return ["2.1.1"], "A"
    if "link" in clean_id:
        return ["2.4.4"], "A"
        
    return [], None

def _extract_path_fields(result):
    path = result.get("path") or {}
    selector = ""
    dom = ""

    if isinstance(path, dict):
        selector = (
            path.get("css")
            or path.get("selector")
            or path.get("xpath")
            or path.get("dom")
            or ""
        )
        dom = path.get("dom") or ""
    elif isinstance(path, str):
        selector = path

    return selector, dom, path


def _friendly_rule_name(result, rule_id):
    raw = (
        result.get("reasonId")
        or result.get("message")
        or result.get("help")
        or rule_id
    )
    if isinstance(raw, str) and " " not in raw:
        return raw.replace("_", "-").lower()
    return raw


def _push(out, file, page_url, result, result_type):
    raw_rule_id = result.get("ruleId") or ""
    norm_rule_id = _normalize_identifier(raw_rule_id)
    wcag_criteria, wcag_level = _wcag_for_rule(raw_rule_id)

    # Format criteria cleanly as a string and block date leaks
    wcag_str = ", ".join(wcag_criteria) if isinstance(wcag_criteria, list) else ""
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", wcag_str):
        wcag_str = ""

    selector, dom, raw_path = _extract_path_fields(result)
    html = result.get("snippet") or ""

    is_review = result_type != "violation"
    is_audit_note = result_type == "recommendation"

    raw_reason = result.get("reasonId") or ""
    norm_reason = _normalize_identifier(raw_reason)
    rule_name = _friendly_rule_name(result, norm_rule_id or raw_rule_id)

    out.append({
        "file": file,
        "page_url": page_url,
        "url": page_url,
        "ruleId": norm_rule_id or raw_rule_id,
        "pattern": norm_rule_id or raw_rule_id,
        "display_pattern": norm_rule_id or raw_rule_id,
        "rule_name": rule_name,
        "message": result.get("message") or raw_rule_id,
        "dom": dom or html or selector or (result.get("message") or raw_rule_id),
        "selector": selector,
        "html": html,
        "severity": _normalize_severity(result.get("level")),
        "source": "ibm",
        "result_type": result_type,
        "needs_review": is_review,
        "is_audit_note": is_audit_note,
        "wcag": wcag_str,  # Explicitly supply the string key expected by exporters
        "wcag_criteria": wcag_criteria,
        "wcag_level": wcag_level,
        "helpUrl": result.get("help"),
        "reasonId": norm_reason or raw_reason,
        "ibm_value": result.get("value"),
        "ibm_level": result.get("level"),
        "ignored": result.get("ignored"),
        "ibm_path": raw_path,
        "bounds": result.get("bounds"),
        "category": result.get("category"),
        "ruleGroup": result.get("ruleGroup"),
    })


def adapt_ibm(file, data):
    out = []

    report = data.get("report") or {}
    results = data.get("results") or report.get("results", [])
    page_url = data.get("url") or report.get("url")

    for r in results:
        level = str(r.get("level") or "").strip().lower()

        if level == "violation":
            _push(out, file, page_url, r, "violation")
        elif level == "potentialviolation":
            _push(out, file, page_url, r, "potentialviolation")
        elif level == "recommendation":
            _push(out, file, page_url, r, "recommendation")

    return out


register_adapter(detect_ibm, adapt_ibm)