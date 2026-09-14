import json
import re
from analyzer.adapters.registry import register_adapter

NU_MESSAGE_MAP = {
    "duplicate id": {
        "wcag": "4.1.1",
        "wcag_level": "A",
        "rule_name": "Duplicate ID",
    },
    "bad value": {
        "wcag": None,
        "wcag_level": None,
        "rule_name": "Invalid value",
    },
    "attribute": {
        "wcag": None,
        "wcag_level": None,
        "rule_name": "HTML attribute issue",
    },
    "aria": {
        "wcag": "4.1.2",
        "wcag_level": "A",
        "rule_name": "ARIA validity",
    },
}


def detect_nu_html_checker(data):
    if not isinstance(data, dict):
        return False
    return (
        data.get("tool") == "nu-html-checker"
        or (isinstance(data.get("result"), dict) and ("messages" in data["result"] or "stdout" in data["result"] or "stderr" in data["result"]))
        or isinstance(data.get("messages"), list)
    )


def _severity(msg_type, subtype):
    msg_type = str(msg_type or "").lower()
    subtype = str(subtype or "").lower()

    if msg_type == "error":
        return "serious"
    if subtype == "warning" or msg_type == "info":
        return "warning"
    return "minor"


def _result_type(msg_type):
    return "violation" if str(msg_type or "").lower() == "error" else "warning"


def _rule_from_message(message, msg_type, subtype):
    text = str(message or "").lower()

    for needle, meta in NU_MESSAGE_MAP.items():
        if needle in text:
            return (
                f"nu-html-checker-{needle.replace(' ', '-')}",
                meta.get("rule_name"),
                meta.get("wcag"),
                meta.get("wcag_level"),
            )

    fallback = subtype or msg_type or "message"
    return (
        f"nu-html-checker-{str(fallback).lower()}",
        str(fallback).title(),
        None,
        None,
    )


def adapt_nu_html_checker(file, data):
    out = []
    
    result = data.get("result") if isinstance(data.get("result"), dict) else data
    page_url = data.get("url") or result.get("url")
    version = result.get("version") or data.get("version")

    messages = result.get("messages") or []

    # Defensive fallback: extract messages from raw stdout/stderr if JSON parsing failed earlier
    if not messages and isinstance(result, dict):
        for field in ["stdout", "stderr"]:
            text = result.get(field)
            if isinstance(text, str) and "{" in text:
                try:
                    match = re.search(r'\{.*\}', text, re.DOTALL)
                    if match:
                        sub_json = json.loads(match.group(0))
                        if isinstance(sub_json, dict) and "messages" in sub_json:
                            messages = sub_json.get("messages")
                            break
                except Exception:
                    pass

    for msg in messages:
        if not isinstance(msg, dict):
            continue
            
        msg_type = str(msg.get("type") or "").lower()
        subtype = str(msg.get("subType") or "").lower()
        message = msg.get("message") or "Nu HTML Checker message"

        rule_id, rule_name, wcag, wcag_level = _rule_from_message(
            message,
            msg_type,
            subtype,
        )

        line = msg.get("lastLine")
        column = msg.get("lastColumn")
        extract = msg.get("extract") or ""
        is_page_level = not (line or column or extract)

        out.append({
            "file": str(file),
            "page_url": page_url,
            "url": page_url,
            "ruleId": rule_id,
            "rule_id": rule_id,
            "rule_name": rule_name,
            "rule_label": rule_name,
            "issue_scope": "page" if is_page_level else "dom",
            "message": message,
            "description": message,
            "dom": extract,
            "selector": "",
            "pattern": "",
            "display_pattern": rule_name,
            "html": extract,
            "component": "document_metadata" if is_page_level else None,
            "severity": _severity(msg_type, subtype),
            "source": "nu-html-checker",
            "result_type": _result_type(msg_type),
            "needs_review": msg_type != "error",
            "line": line,
            "column": column,
            "target": f"line {line}, column {column}" if line or column else "",
            "wcag": wcag,
            "wcag_level": wcag_level,
            "engine_version": version,
        })

    return out


register_adapter(detect_nu_html_checker, adapt_nu_html_checker)