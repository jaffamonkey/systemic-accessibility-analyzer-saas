from analyzer.adapters.registry import register_adapter

ALFA_RULE_MAP = {
    "sia-r2": {
        "wcag": "1.1.1",
        "wcag_level": "A",
        "rule_name": "Image has accessible name",
        "component_hint": "image",
    },
    "sia-r4": {
        "wcag": "3.1.1",
        "wcag_level": "A",
        "rule_name": "HTML has lang attribute",
        "component_hint": "document",
    },
    "sia-r41": {
        "wcag": "2.4.4",
        "wcag_level": "A",
        "rule_name": "Links with identical accessible names have equivalent purpose",
        "component_hint": "link",
    },
    "sia-r11": {
        "wcag": "2.4.4",
        "wcag_level": "A",
        "rule_name": "Link has accessible name",
        "component_hint": "link",
    },
    "sia-r68": {
        "wcag": "1.3.1",
        "wcag_level": "A",
        "rule_name": "Elements with a role have required children",
        "component_hint": "aria",
    },
    "sia-r65": {
        "wcag": "2.4.7",
        "wcag_level": "AA",
        "rule_name": "Element in sequential focus order has visible focus",
        "component_hint": "keyboard",
    },
    "sia-r66": {
        "wcag": "1.4.3",
        "wcag_level": "AA",
        "rule_name": "Text contrast",
        "component_hint": "text",
    },
    "sia-r69": {
        "wcag": "1.4.3",
        "wcag_level": "AA",
        "rule_name": "Text has minimum contrast",
        "component_hint": "text",
    },
    "sia-r71": {
        "wcag": "1.4.8",
        "wcag_level": "AAA",
        "rule_name": "Paragraphs of text are not justified",
        "component_hint": "typography",
    },
    "sia-r73": {
        "wcag": "1.4.8",
        "wcag_level": "AAA",
        "rule_name": "Paragraphs of text have sufficient line height",
        "component_hint": "typography",
    },
    "sia-r74": {
        "wcag": "1.4.8",
        "wcag_level": "AAA",
        "rule_name": "Paragraphs of text do not have font sizes defined in absolute units",
        "component_hint": "typography",
    },
    "sia-r80": {
        "wcag": "1.4.8",
        "wcag_level": "AAA",
        "rule_name": "Paragraphs of text do not have line heights defined in absolute units",
        "component_hint": "typography",
    },
    "sia-r81": {
        "wcag": "2.4.4",
        "wcag_level": "A",
        "rule_name": "Links with identical accessible names and context serve equivalent purpose",
        "component_hint": "link",
    },
    "sia-r87": {
        "wcag": "2.4.1",
        "wcag_level": "A",
        "rule_name": "First focusable element is link to main content",
        "component_hint": "navigation",
    },
    "sia-r90": {
        "wcag": None,
        "wcag_level": None,
        "rule_name": "Tabbable descendants",
        "component_hint": "keyboard",
    },
    "sia-r111": {
        "wcag": "2.5.8",
        "wcag_level": "AAA",
        "rule_name": "Target Size (enhanced)",
        "component_hint": "interactive",
    },
    "sia-r113": {
        "wcag": "2.5.8",
        "wcag_level": "AA",
        "rule_name": "Target Size (Minimum)",
        "component_hint": "interactive",
    },
    "sia-r17": {
        "wcag": "4.1.2",
        "wcag_level": "A",
        "rule_name": "Elements with aria-hidden must not be focusable",
        "component_hint": "keyboard",
    },
}


def detect_alfa(data):
    if not isinstance(data, dict):
        return False
    if data.get("tool") == "alfa" or data.get("alfaVersion"):
        return True
    result = data.get("result", {})
    if isinstance(result, dict) and ("outcomes" in result or "page" in result):
        return True
    return False


def _rule_id_from_uri(uri):
    if not uri:
        return "alfa-rule"
    rule_id = str(uri).rstrip("/").split("/")[-1]
    if rule_id.endswith(".html"):
        rule_id = rule_id[:-5]
    return rule_id


def _build_head_index(node, in_head=False, index=None):
    if index is None:
        index = {}
    if not isinstance(node, dict):
        return index
    
    node_id = node.get("internalId") or node.get("serializationId")
    name = node.get("name", "")
    current_in_head = in_head or (name.lower() == "head")
    
    if node_id:
        index[node_id] = current_in_head
        
    for child in node.get("children", []) or []:
        _build_head_index(child, current_in_head, index)
    return index


def _extract_attributes_map(target):
    attributes = target.get("attributes") or []
    attr_map = {}
    if isinstance(attributes, list):
        for attr in attributes:
            if isinstance(attr, dict) and "name" in attr:
                attr_map[attr["name"]] = attr.get("value", "")
    elif isinstance(attributes, dict):
        attr_map = attributes
    return attr_map


def _extract_selector(target):
    if not isinstance(target, dict):
        return ""

    if target.get("path"):
        return str(target["path"])
    if target.get("pointer"):
        return str(target["pointer"])

    tag = target.get("tagName") or target.get("name") or ""
    
    if not tag and target.get("type") in {"document", "element"}:
        tag = "html"

    attr_map = _extract_attributes_map(target)
    elem_id = attr_map.get("id")
    classes = attr_map.get("class", "").split() if attr_map.get("class") else []
    aria_label = attr_map.get("aria-label")
    name_attr = attr_map.get("name")

    selector = tag.lower() if tag else ""
    if elem_id:
        return f"{selector}#{elem_id}" if selector else f"#{elem_id}"
    elif classes:
        return f"{selector}.{'.'.join(classes)}" if selector else f".{'.'.join(classes)}"
    elif aria_label:
        return f'{selector}[aria-label="{aria_label}"]' if selector else f'[aria-label="{aria_label}"]'
    elif name_attr:
        return f'{selector}[name="{name_attr}"]' if selector else f'[name="{name_attr}"]'

    return selector


def _extract_html_snippet(target):
    if not isinstance(target, dict):
        return ""
    tag = target.get("tagName") or target.get("name") or target.get("type") or "element"
    if tag in {"document", "root"}:
        return "#document"
    
    attr_map = _extract_attributes_map(target)
    attr_parts = [f'{k}="{v}"' for k, v in attr_map.items()]
    attr_str = " " + " ".join(attr_parts) if attr_parts else ""
            
    text_content = target.get("text") or target.get("value") or ""
    if text_content and len(text_content) > 30:
        text_content = text_content[:27] + "..."
        
    tag_lower = tag.lower()
    if tag_lower in {"img", "input", "br", "hr", "meta", "link"}:
        return f"<{tag_lower}{attr_str}>"
    elif text_content:
        return f"<{tag_lower}{attr_str}>{text_content}</{tag_lower}>"
    else:
        return f"<{tag_lower}{attr_str}></{tag_lower}>"


def _message_and_threshold(expectations):
    for expectation in expectations or []:
        if not isinstance(expectation, list) or len(expectation) < 2:
            continue

        payload = expectation[1] or {}
        err = payload.get("error") or {}
        val = payload.get("value") or {}

        message = err.get("message") or val.get("message")
        threshold = err.get("threshold") or val.get("threshold")

        if message or threshold:
            return message, threshold

    return None, None


def _wcag_for(rule_id, threshold=None):
    meta = ALFA_RULE_MAP.get(rule_id, {})
    wcag = meta.get("wcag")
    wcag_level = meta.get("wcag_level")

    if rule_id == "sia-r66" and threshold is not None:
        try:
            threshold_value = float(threshold)
            if threshold_value >= 7:
                return "1.4.6", "AAA"
            if threshold_value >= 4.5:
                return "1.4.3", "AA"
        except Exception:
            pass

    return wcag, wcag_level


def _normalise_alfa_target(target):
    if isinstance(target, dict):
        return target

    if isinstance(target, list):
        for t in target:
            if isinstance(t, dict):
                return t

    return {}


def adapt_alfa(file, data):
    out = []
    page_url = data.get("url")
    result = data.get("result")
    doc = data.get("result", {}).get("page", {}).get("document", {})
    head_index = _build_head_index(doc)

    if isinstance(result, list):
        outcomes = result
        alfa_version = None
    elif isinstance(result, dict):
        outcomes = result.get("outcomes") or []
        alfa_version = result.get("alfaVersion")
    else:
        outcomes = []
        alfa_version = None

    for item in outcomes:
        raw_outcome = item.get("type") or item.get("outcome") or ""
        outcome = str(raw_outcome).lower().replace("-", "")
        target = _normalise_alfa_target(item.get("target"))
        tid = target.get("internalId") or target.get("serializationId")

        if tid and head_index.get(tid, False):
            continue

        if outcome in {"passed", "inapplicable", "canttell"}:
            continue

        rule = item.get("rule") or {}
        rule_uri = rule.get("uri")
        rule_id = _rule_id_from_uri(rule_uri)

        message, threshold = _message_and_threshold(item.get("expectations"))
        wcag, wcag_level = _wcag_for(rule_id, threshold)
        meta = ALFA_RULE_MAP.get(rule_id, {})

        target = _normalise_alfa_target(item.get("target"))
        target_selector = _extract_selector(target)
        target_type = target.get("type")
        target_role = target.get("role")
        accessible_name = target.get("accessibleName") or target.get("name")
        bounds = target.get("bounds") or target.get("box")
        html_snippet = _extract_html_snippet(target)

        rule_name = meta.get("rule_name") or rule_id

        diagnostic = item.get("diagnostic") or {}
        diagnostic_message = diagnostic.get("message")

        row_message = message or diagnostic_message or rule_uri or rule_id

        if diagnostic_message and diagnostic_message not in str(row_message):
            row_message = f"{row_message} ({diagnostic_message})"

        out.append({
            "file": file,
            "page_url": page_url,
            "url": page_url,
            "ruleId": rule_id,
            "rule_name": rule_name,
            "message": row_message,
            "dom": html_snippet,
            "selector": target_selector,
            "pattern": target_selector,
            "display_pattern": rule_name,
            "html": html_snippet,
            "severity": "serious",
            "source": "alfa",
            "result_type": "violation",
            "needs_review": False,
            "review_status": "confirmed",
            "helpUrl": rule_uri,
            "wcag": wcag,
            "wcag_level": wcag_level,
            "alfa_outcome": outcome,
            "alfa_threshold": threshold,
            "target_type": target_type,
            "target_role": target_role,
            "accessible_name": accessible_name,
            "bounds": bounds,
            "component_hint": meta.get("component_hint"),
            "engine_version": alfa_version,
        })

    return out


register_adapter(detect_alfa, adapt_alfa)