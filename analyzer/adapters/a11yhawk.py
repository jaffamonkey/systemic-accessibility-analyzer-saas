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


def _extract_string_selector(target_val):
    """Safely extracts a CSS selector string from str, list, or dict."""
    if not target_val:
        return ""
    if isinstance(target_val, str):
        return target_val.strip()
    if isinstance(target_val, list) and len(target_val) > 0:
        first = target_val[0]
        if isinstance(first, str):
            return first.strip()
        if isinstance(first, dict):
            return first.get("selector") or first.get("target") or ""
    if isinstance(target_val, dict):
        return target_val.get("selector") or target_val.get("target") or target_val.get("path") or ""
    return ""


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
        message = issue.get("impact") or issue.get("userImpact") or issue.get("description") or rule_name

        wcag_raw = issue.get("wcagCriteria") or issue.get("tags") or []
        wcag_criteria = _extract_wcag_criteria(wcag_raw)
        wcag_level = issue.get("wcagLevel")
        if wcag_level == "unknown":
            wcag_level = None

        severity = _normalize_severity(issue.get("severity") or issue.get("impact"))
        help_url = issue.get("recommendation") or issue.get("helpUrl") or ""

        # Check for nested node array (common when a11yhawk wraps multi-instance engine outputs)
        nodes = issue.get("nodes") or issue.get("elements") or issue.get("items") or [issue]

        for node in nodes:
            # Extract selector from node or parent issue
            raw_selector = (
                _extract_string_selector(node.get("selector"))
                or _extract_string_selector(node.get("target"))
                or _extract_string_selector(node.get("location"))
                or _extract_string_selector(issue.get("selector"))
                or _extract_string_selector(issue.get("target"))
                or _extract_string_selector(issue.get("location"))
            )

            # Clean up unknown/empty selectors
            if not raw_selector or raw_selector in ["[unknown element]", "unknown"]:
                # Fallback to document for page-level issues instead of rule_id
                raw_selector = "document"

            html = (
                node.get("codeContext")
                or node.get("html")
                or node.get("snippet")
                or issue.get("codeContext")
                or issue.get("html")
                or issue.get("snippet")
                or ""
            )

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