import re
from analyzer.adapters.registry import register_adapter

SEVERITY_MAP = {
    "critical": "critical",
    "serious": "serious",
    "high": "serious",
    "moderate": "moderate",
    "medium": "moderate",
    "minor": "minor",
    "low": "minor",
}


def _normalize_severity(value, default="serious"):
    if value is None:
        return default
    return SEVERITY_MAP.get(str(value).strip().lower(), default)


def _truncate(text, max_len=1500):
    """Safely truncate excessively large DOM snippets or messages to prevent payload bloat."""
    if not isinstance(text, str):
        return ""
    if len(text) > max_len:
        return text[:max_len] + "\n... [truncated by adapter]"
    return text


def _clean_rule_id(rule_id):
    """Strip out tool-specific prefixes (like lh-) and trailing instance numbers (like -1)."""
    if not rule_id:
        return "a11yhawk-issue"
    cleaned = str(rule_id).strip()
    if cleaned.lower().startswith("lh-"):
        cleaned = cleaned[3:]
    cleaned = re.sub(r'-\d+$', '', cleaned)
    return cleaned


def _extract_wcag_criteria(tags_or_criteria):
    if not tags_or_criteria:
        return []

    if isinstance(tags_or_criteria, str):
        tags_or_criteria = [tags_or_criteria]

    out = []
    for tag in tags_or_criteria:
        if not isinstance(tag, str):
            continue
        t = tag.strip().lower()
        if t == "unknown":
            continue
        if t.startswith("wcag"):
            suffix = t.replace("wcag", "").strip()
            if "." in suffix:
                out.append(suffix)
        elif "." in t and t.replace(".", "").isdigit():
            out.append(t)

    seen = set()
    deduped = []
    for item in out:
        if item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped


def detect_a11yhawk(data):
    return isinstance(data, dict) and data.get("tool") == "a11yhawk"


def adapt_a11yhawk(file, data):
    out = []
    page_url = data.get("url", "unknown_url")
    result = data.get("result") or {}

    issues = result.get("issues", [])

    for issue in issues:
        pattern_detected = issue.get("patternDetected") or ""
        raw_id = issue.get("id") or ""
        
        # 🎯 Prioritize the clean patternDetected slug if available, else clean the lighthouse ID
        rule_id = pattern_detected or _clean_rule_id(raw_id)

        location = issue.get("location") or ""
        code_context = issue.get("codeContext") or ""

        # Extract selector, ignoring placeholders like [unknown element]
        raw_selector = issue.get("selector") or issue.get("target") or ""
        if not raw_selector and location and location != "[unknown element]":
            raw_selector = location

        if str(raw_selector).strip().lower() in ("unknown", "[unknown element]", "none", ""):
            raw_selector = ""

        html = _truncate(code_context or issue.get("html") or issue.get("snippet") or "")

        wcag_raw = issue.get("wcagCriteria") or issue.get("tags") or []
        wcag_criteria = _extract_wcag_criteria(wcag_raw)
        wcag_level = issue.get("wcagLevel")
        if wcag_level == "unknown":
            wcag_level = None

        rule_name = issue.get("title") or rule_id
        message = _truncate(issue.get("impact") or issue.get("userImpact") or rule_name, max_len=500)

        # 🎯 Ensure pattern cleanly falls back to rule_id/pattern_detected instead of "unknown"
        # pattern = raw_selector or pattern_detected or rule_id
        
        # Fallback to "document" or empty string if no selector exists
        pattern = raw_selector or ("document" if "lang" in rule_id or "meta" in rule_id else rule_id)

        out.append(
            {
                "file": file,
                "page_url": page_url,
                "url": page_url,
                "ruleId": rule_id,
                "rule_name": rule_name,
                "message": message,
                "dom": html,
                "selector": raw_selector,
                "pattern": pattern,
                "display_pattern": rule_name,
                "html": html,
                "severity": _normalize_severity(
                    issue.get("severity") or issue.get("impact")
                ),
                "source": "a11yhawk",
                "result_type": "violation",
                "needs_review": False,
                "wcag_criteria": wcag_criteria,
                "wcag_level": wcag_level,
                "helpUrl": _truncate(issue.get("recommendation") or "", max_len=500),
            }
        )

    return out


register_adapter(detect_a11yhawk, adapt_a11yhawk)