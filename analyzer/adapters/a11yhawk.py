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
    """Safely extracts a string from str, list, or dict."""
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


def _extract_issues_list(data):
    """Cascades through all possible JSON locations for the issues array."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # 1. Nested under 'result' or 'results'
        res = data.get("result") or data.get("results")
        if isinstance(res, dict):
            for key in ["issues", "violations", "items", "results"]:
                if isinstance(res.get(key), list):
                    return res[key]
        elif isinstance(res, list):
            return res

        # 2. Top-level keys
        for key in ["issues", "violations", "items", "results"]:
            if isinstance(data.get(key), list):
                return data[key]

    return []


def detect_a11yhawk(data, *args, **kwargs):
    """Universal detector matching tool names, structural signatures, or root arrays."""
    # Check filename string if passed as extra argument
    for arg in args:
        if isinstance(arg, str) and "a11yhawk" in arg.lower():
            return True

    if isinstance(data, dict):
        tool_str = str(
            data.get("tool")
            or data.get("tool_name")
            or data.get("runner")
            or data.get("scanner")
            or data.get("source")
            or ""
        ).lower()
        if "a11yhawk" in tool_str or "a11y-hawk" in tool_str:
            return True

        # Unique a11yhawk fingerprints
        if "patternDetected" in data or "wcagCriteria" in data:
            return True

        issues = _extract_issues_list(data)
        if issues and isinstance(issues[0], dict):
            first = issues[0]
            if "patternDetected" in first or "wcagCriteria" in first or "a11yhawk" in str(first).lower():
                return True

    if isinstance(data, list) and len(data) > 0:
        first = data[0]
        if isinstance(first, dict) and ("patternDetected" in first or "wcagCriteria" in first):
            return True

    return False


def adapt_a11yhawk(file, data):
    out = []

    page_url = "unknown_url"
    if isinstance(data, dict):
        page_url = data.get("url") or data.get("page_url") or data.get("target") or "unknown_url"

    issues = _extract_issues_list(data)

    for issue in issues:
        if not isinstance(issue, dict):
            continue

        pattern_detected = issue.get("patternDetected") or ""
        rule_id = pattern_detected or issue.get("id") or issue.get("ruleId") or "a11yhawk-issue"
        rule_name = issue.get("title") or issue.get("name") or issue.get("rule_name") or rule_id
        message = (
            issue.get("impact")
            or issue.get("userImpact")
            or issue.get("description")
            or issue.get("message")
            or rule_name
        )

        wcag_raw = issue.get("wcagCriteria") or issue.get("tags") or []
        wcag_criteria = _extract_wcag_criteria(wcag_raw)
        wcag_level = issue.get("wcagLevel")
        if wcag_level == "unknown":
            wcag_level = None

        severity = _normalize_severity(issue.get("severity") or issue.get("impact"))
        help_url = issue.get("recommendation") or issue.get("helpUrl") or issue.get("help") or ""

        # Safely unroll nodes, elements, or fallback to single issue
        raw_nodes = issue.get("nodes") or issue.get("elements") or issue.get("items") or issue.get("targets")
        if not raw_nodes or not isinstance(raw_nodes, list):
            raw_nodes = [issue]

        for node in raw_nodes:
            if isinstance(node, dict):
                raw_selector = (
                    _extract_string(node.get("selector"))
                    or _extract_string(node.get("target"))
                    or _extract_string(node.get("location"))
                    or _extract_string(node.get("path"))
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