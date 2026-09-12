from analyzer.adapters.registry import register_adapter


def detect_accessibility_checker_scan(data):
    """
    Detects Microsoft accessibility-checker-scan format.
    It conforms to axe-core standard reporting structures (containing violations/passes
    and a testEngine specifying axe-core, or specific Microsoft wrapper fields).
    """
    if not isinstance(data, dict):
        return False
    
    # Check for typical axe-like layout with violations/passes, or explicit testEngine name
    has_axe_keys = "violations" in data or "passes" in data
    engine_name = str(((data.get("testEngine") or {}).get("name") or "")).lower()
    
    return has_axe_keys and ("axe" in engine_name or "accessibility-checker" in engine_name or "testEngine" in data)


SEVERITY_MAP = {
    "minor": "minor",
    "low": "minor",
    "moderate": "moderate",
    "medium": "moderate",
    "serious": "serious",
    "high": "serious",
    "critical": "critical",
    "severe": "critical",
}


def _normalize_severity(value, default="moderate"):
    if value is None:
        return default
    return SEVERITY_MAP.get(str(value).strip().lower(), default)


def _normalize_source(value):
    source = str(value or "").strip().lower()
    if "accessibility" in source or "microsoft" in source:
        return "accessibility-checker-scan"
    if "axe" in source:
        return "accessibility-checker-scan"
    return source or "accessibility-checker-scan"


def _extract_wcag_criteria(tags):
    out = []
    for tag in tags or []:
        if not isinstance(tag, str):
            continue
        t = tag.strip().lower()
        if not t.startswith("wcag"):
            continue
        suffix = t[4:]
        if suffix.isdigit() and len(suffix) >= 3:
            out.append(".".join(suffix))
    seen = set()
    deduped = []
    for item in out:
        if item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped


def _wcag_level_from_tags(tags):
    level = None
    for tag in tags or []:
        if not isinstance(tag, str):
            continue
        t = tag.strip().lower()
        if t.endswith("aaa"):
            return "AAA"
        if t.endswith("aa"):
            return "AA"
        elif t.endswith("a") and level is None:
            level = "A"
    return level


def _build_message(rule, node):
    parts = []
    for bucket in ("any", "all", "none"):
        for check in node.get(bucket, []) or []:
            msg = check.get("message")
            if msg:
                parts.append(msg)
    failure_summary = node.get("failureSummary")
    if failure_summary:
        parts.append(failure_summary)
    return " | ".join(parts) or rule.get("help") or rule.get("description") or rule.get("id") or "accessibility-checker-rule"


def _push(out, file, page_url, source, result_type, rule, node=None, **extra):
    node = node or {}
    target = node.get("target") or [""]
    selector = target[0] if isinstance(target, list) and target else ""
    html = node.get("html") or ""

    row = {
        "file": file,
        "page_url": page_url,
        "url": page_url,
        "ruleId": rule.get("id") or "accessibility-checker-rule",
        "rule_name": rule.get("help") or rule.get("description") or rule.get("id") or "accessibility-checker-rule",
        "message": _build_message(rule, node),
        "dom": html,
        "selector": selector,
        "pattern": selector,
        "display_pattern": rule.get("help") or rule.get("description") or rule.get("id") or "accessibility-checker-rule",
        "html": html,
        "severity": _normalize_severity(rule.get("impact")),
        "source": _normalize_source(source),
        "result_type": result_type,
        "needs_review": result_type == "incomplete",
        "is_audit_note": False,
        "node_impact": node.get("impact"),
    }
    row.update({k: v for k, v in extra.items() if v is not None})
    out.append(row)


def adapt_accessibility_checker_scan(file, data):
    out = []

    meta = data.get("meta") or {}
    page_url = data.get("url") or meta.get("url")
    engine = data.get("testEngine") or {}
    source = engine.get("name") or "accessibility-checker-scan"
    source_version = engine.get("version")
    conformance_level = _wcag_level_from_tags(meta.get("tags") or [])

    common = {
        "source_version": source_version,
        "conformance_level": conformance_level,
    }

    for rule in data.get("violations", []) or []:
        wcag_criteria = _extract_wcag_criteria(rule.get("tags"))
        wcag_level = _wcag_level_from_tags(rule.get("tags")) or conformance_level
        nodes = rule.get("nodes", []) or [{}]
        for node in nodes:
            _push(
                out,
                file,
                page_url,
                source,
                "violation",
                rule,
                node=node,
                helpUrl=rule.get("helpUrl"),
                wcag_criteria=wcag_criteria,
                wcag_level=wcag_level,
                **common,
            )

    for rule in data.get("incomplete", []) or []:
        wcag_criteria = _extract_wcag_criteria(rule.get("tags"))
        wcag_level = _wcag_level_from_tags(rule.get("tags")) or conformance_level
        nodes = rule.get("nodes", []) or [{}]
        for node in nodes:
            _push(
                out,
                file,
                page_url,
                source,
                "incomplete",
                rule,
                node=node,
                helpUrl=rule.get("helpUrl"),
                wcag_criteria=wcag_criteria,
                wcag_level=wcag_level,
                **common,
            )

    return out


register_adapter(detect_accessibility_checker_scan, adapt_accessibility_checker_scan)