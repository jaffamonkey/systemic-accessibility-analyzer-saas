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


import json

def adapt_nu_html_checker(file_path: str, data: dict) -> list[dict]:
    messages = []
    
    # Handle outer wrapper where Nu output is stringified under 'error'
    if isinstance(data, dict):
        error_val = data.get("error")
        if isinstance(error_val, str) and error_val.startswith("{"):
            try:
                inner_data = json.loads(error_val)
                messages = inner_data.get("messages", [])
            except json.JSONDecodeError:
                pass
        elif "messages" in data:
            messages = data["messages"]

    rows = []
    for msg in messages:
        msg_type = msg.get("type")
        sub_type = msg.get("subType")
        
        # Normalize severity and result types
        if msg_type == "error":
            severity = "serious"
            result_type = "error"
        elif msg_type == "info" and sub_type == "warning":
            severity = "warning"
            result_type = "warning"
        else:
            severity = "minor"
            result_type = msg_type

        rows.append({
            "source": "nu-html-checker",
            "url": data.get("url"),
            "ruleId": msg.get("message"),
            "message": msg.get("message"),
            "severity": severity,
            "result_type": result_type,
            "selector": msg.get("extract"),
            "line": msg.get("lastLine"),
            "column": msg.get("lastColumn"),
        })
        
    return rows


register_adapter(detect_nu_html_checker, adapt_nu_html_checker)