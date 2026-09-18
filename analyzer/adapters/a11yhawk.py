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


def _extract_wcag_criteria(val):
    if not val:
        return []
    if isinstance(val, str):
        val = [val]
    out = []
    for item in val:
        if isinstance(item, str) and item.strip():
            t = item.strip().lower()
            if t.startswith("wcag"):
                suffix = t.replace("wcag", "").strip()
                if "." in suffix:
                    out.append(suffix)
            elif "." in t and t.replace(".", "").isdigit():
                out.append(t)
    return list(dict.fromkeys(out))


def detect_a11yhawk(data):
    return isinstance(data, dict) and data.get("tool") == "a11yhawk"


def adapt_a11yhawk(file, data):
    out = []
    page_url = data.get("url", "unknown_url")
    result = data.get("result") or {}
    issues = result.get("issues", [])

    for issue in issues:
        pattern_detected = issue.get("patternDetected") or ""
        rule_id = pattern_detected or issue.get("id") or "a11yhawk-issue"
        rule_name = issue.get("title") or rule_id

        location = issue.get("location") or ""
        if location == "[unknown element]":
            location = ""

        # Target fix: 'pattern' gets rule key (e.g. 'color-contrast') instead of selector/location
        pattern = pattern_detected or rule_id

        out.append(
            {
                "file": file,
                "page_url": page_url,
                "url": page_url,
                "ruleId": rule_id,
                "rule_name": rule_name,
                "message": issue.get("impact") or rule_name,
                "dom": issue.get("codeContext") or "",
                "selector": location or "document",
                "pattern": pattern,
                "display_pattern": rule_name,
                "html": issue.get("codeContext") or "",
                "severity": _normalize_severity(issue.get("severity")),
                "source": "a11yhawk",
                "result_type": "violation",
                "needs_review": False,
                "wcag_criteria": _extract_wcag_criteria(issue.get("wcagCriteria")),
                "wcag_level": issue.get("wcagLevel"),
                "helpUrl": issue.get("recommendation") or "",
            }
        )

    return out


register_adapter(detect_a11yhawk, adapt_a11yhawk)