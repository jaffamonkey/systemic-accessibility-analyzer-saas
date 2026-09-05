from analyzer.adapters.registry import register_adapter
import html
import re


WCAG_RE = re.compile(r"\d+\.\d+\.\d+")
STYLE_ATTR_RE = re.compile(r'\sstyle="[^"]*"', re.I)
DATA_ATTR_RE = re.compile(r"\sdata-[\w-]+=\"[^\"]*\"", re.I)
NOISY_ATTR_RE = re.compile(
    r'\s(?:tabindex|aria-describedby|data-google-[\w-]+|data-google[\w-]*)="[^"]*"',
    re.I,
)

SEVERITY_MAP = {
    "error": "serious",
    "warning": "moderate",
    "notice": "minor",
}


def _clean(value):
    return str(value or "").strip()


def _compact(value: str, max_len: int = 220) -> str:
    text = " ".join(_clean(value).split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def _normalize_severity(value, default="moderate"):
    if value is None:
        return default
    return SEVERITY_MAP.get(str(value).strip().lower(), default)


def _wcag_level_from_rule(rule: str | None):
    s = str(rule or "").upper()
    if "WCAG2AAA" in s or "WCAG21AAA" in s or "WCAG22AAA" in s:
        return "AAA"
    if "WCAG2AA" in s or "WCAG21AA" in s or "WCAG22AA" in s:
        return "AA"
    if "WCAG2A" in s or "WCAG21A" in s or "WCAG22A" in s:
        return "A"
    return None


def _clean_html_snippet(value: str) -> str:
    text = _clean(value)
    if not text:
        return ""

    text = text.replace('\\"', '"')
    text = html.unescape(text)

    text = STYLE_ATTR_RE.sub(' style="[omitted]"', text)
    text = DATA_ATTR_RE.sub("", text)
    text = NOISY_ATTR_RE.sub("", text)

    text = " ".join(text.split())
    return text


def _derive_selector_from_html(html_snippet: str, fallback: str = "") -> str:
    html_snippet = _clean(html_snippet)
    if not html_snippet:
        return _clean(fallback)

    match = re.match(r"<([a-zA-Z0-9:_-]+)([^>]*)>", html_snippet)
    if not match:
        return _clean(fallback)

    tag = match.group(1).lower()
    attrs = match.group(2) or ""

    id_match = re.search(r'\sid="([^"]+)"', attrs, re.I)
    class_match = re.search(r'\sclass="([^"]+)"', attrs, re.I)

    selector = tag
    if id_match:
        selector += f"#{id_match.group(1).strip()}"

    if class_match:
        classes = [c for c in class_match.group(1).split() if c]
        if classes:
            selector += "".join(f".{c}" for c in classes[:4])

    return selector or _clean(fallback)


def _extract_target_fields(parts):
    candidates = [_clean(p) for p in parts[2:] if _clean(p)]

    html_snippet = next((p for p in reversed(candidates) if "<" in p and ">" in p), "")
    html_snippet = _clean_html_snippet(html_snippet)

    selector_candidate = next(
        (
            p for p in candidates
            if p and p != html_snippet and any(
                token in p.lower()
                for token in (
                    "#", ".", ">", "[", "/",
                    "xpath", "html", "body",
                    "form", "button", "input", "select",
                    "textarea", "img", "iframe", "label", "a"
                )
            )
        ),
        ""
    )

    selector = (
        _derive_selector_from_html(html_snippet, selector_candidate)
        or _clean(selector_candidate)
        or (candidates[0] if candidates else "")
    )

    dom_path = html_snippet or _clean(selector_candidate) or selector
    return selector, dom_path, html_snippet


def adapt_htmlcs(file, data):
    out = []

    # Unwrap your sanitized Pa11y format to feed the original parser
    if isinstance(data, dict) and "issues" in data:
        page_url = data.get("pageUrl") or data.get("documentTitle")
        entries = []
        for issue in data["issues"]:
            raw_log = issue.get("runnerExtras", {}).get("rawLog")
            if raw_log:
                entries.append({"log": raw_log, "url": page_url})
        data = entries

    for entry in data:
        log = _clean(entry.get("log"))
        if not log:
            continue

        parts = [p.strip() for p in log.split("|", 5)]
        
        # ... Keep the rest of your exact parsing logic exactly as it is ...
        if len(parts) < 5:
            continue
            
        severity = parts[0].replace("[HTMLCS]", "").strip().lower()
        # [Rest of function remains identical]

def detect_htmlcs(data):
    # Matches legacy raw format
    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict) and "log" in data[0]:
        return True
    
    # Matches your new sanitized wrapper format
    if isinstance(data, dict) and "issues" in data:
        issues = data.get("issues", [])
        if issues and isinstance(issues[0], dict):
            extras = issues[0].get("runnerExtras", {})
            if extras.get("originalRunner") == "html-sniffer":
                return True
    return False


register_adapter(detect_htmlcs, adapt_htmlcs)