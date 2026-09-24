"""
Design System Analyzer (Enhanced)

Translates grouped accessibility clusters into actionable root causes,
leveraging both declarative mapping and dynamic user-learned components.
"""

def detect_design_system_issue(cluster: dict, user_learning_dict: dict = None) -> str | None:
    """
    Infers the systemic root cause of an issue cluster by combining 
    canonical rules, component types, and dynamic user-learned patterns.
    """
    rule = (cluster.get("canonical_rule_id") or cluster.get("ruleId") or "").lower()
    wcag = cluster.get("wcag")
    component = (cluster.get("component") or "").lower()
    pattern = (cluster.get("pattern") or "").lower()

    # 1. Color / Theming root causes
    if wcag == "1.4.3" or "color-contrast" in rule or "contrast" in rule:
        return "Design system color palette or theme tokens"

    # 2. Declarative component matching
    component_mapping = {
        "button": "Design system button component",
        "buttons": "Design system button component",
        "cta": "Design system button component",
        "form": "Design system form field component",
        "forms": "Design system form field component",
        "input": "Design system form field component",
        "navigation": "Design system navigation component",
        "nav": "Design system navigation component",
        "table": "Design system table component",
        "tables": "Design system table component",
        "modal": "Design system modal/dialog component",
        "dialog": "Design system modal/dialog component",
    }

    if component in component_mapping:
        return component_mapping[component]

    if "button" in rule or "button" in pattern:
        return "Design system button component"
    if "label" in rule or "input" in rule:
        return "Design system form field component"

    # 3. Fallback: Check against dynamic user-learned components
    if user_learning_dict and (component in user_learning_dict or pattern in user_learning_dict):
        learned_entry = user_learning_dict.get(component) or user_learning_dict.get(pattern)
        if isinstance(learned_entry, dict):
            inferred_type = learned_entry.get("inferred_type")
            if inferred_type:
                return f"Design system {inferred_type} component (Auto-learned)"

    return None