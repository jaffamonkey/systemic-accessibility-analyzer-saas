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


def _extract_string(val):
    """Safely extracts a CSS selector string from str, list, or dict."""
    if not val:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, list) and len(val) > 0:
        return _extract_string(val[0])
    if isinstance(val, dict):
        for key in ["selector", "target", "path", "pointer", "location"]:
            if val.get(key):
                res = _extract_string(val.get(key))
                if res:
                    return res
    return ""


def _extract_html(val):
    """Safely extracts HTML code snippet string from str, dict, or list."""
    if not val:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        for key in ["codeContext", "html", "snippet", "outerHTML", "context"]:
            if val.get(key):
                res = _extract_html(val.get(key))
                if res:
                    return res
    if isinstance(val, list) and len(val) > 0:
        return _extract_html(val[0])
    return ""


def detect_a11yhawk(data):
    return isinstance(data, dict) and data.get("tool") == "a11yhawk"


def adapt_a11yhawk(file, data):
    out = []
    page_url = data.get("url", "unknown_url")
    result = data.get("result") or {}

    issues = result.get("issues", [])

    for issue in issues:
        if not isinstance(issue, dict):
            continue

        pattern_detected = issue.get("patternDetected") or ""
        rule_id = pattern_detected or issue.get("id") or "a11yhawk-issue"
        rule_name = issue.get("title") or issue.get("name") or rule_id
        message = issue.get("impact") or issue.get("userImpact") or issue.get("description") or rule_name

        wcag_raw = issue.get("wcagCriteria") or issue.get("tags") or []
        wcag_criteria = _extract_wcag_criteria(wcag_raw)
        wcag_level = issue.get("wcagLevel")
        if wcag_level == "unknown":
            wcag_level = None

        severity = _normalize_severity(issue.get("severity") or issue.get("impact"))
        help_url = issue.get("recommendation") or issue.get("helpUrl") or ""

        # Safely acquire node list or default to parent issue
        raw_nodes = issue.get("nodes") or issue.get("elements") or issue.get("items")
        if not raw_nodes or not isinstance(raw_nodes, list):
            raw_nodes = [issue]

        for node in raw_nodes:
            if isinstance(node, dict):
                raw_selector = (
                    _extract_string(node.get("selector"))
                    or _extract_string(node.get("target"))
                    or _extract_string(node.get("location"))
                    or _extract_string(issue.get("selector"))
                    or _extract_string(issue.get("target"))
                    or _extract_string(issue.get("location"))
                )
                html = _extract_html(node) or _extract_html(issue)
            elif isinstance(node, str):
                raw_selector = (
                    _extract_string(node)
                    or _extract_string(issue.get("location"))
                    or _extract_string(issue.get("target"))
                )
                html = _extract_html(issue)
            else:
                raw_selector = ""
                html = ""

            if not raw_selector or raw_selector.lower() in ["[unknown element]", "unknown"]:
                raw_selector = "document"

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
                    "pattern": raw_selector,
                    "display_pattern": raw_selector,
                    "html": html,
                    "severity": severity,
                    "source": "a11yhawk",
                    "result_type": "violation",
                    "needs_review": False,
                    "wcag_criteria": wcag_criteria,
                    "wcag_level": wcag_level,
                    "helpUrl": help_url,
                }
            )

    return out


register_adapter(detect_a11yhawk, adapt_a11yhawk)