"""
Deduplicate Engine

This module is responsible for taking a flat list of normalized accessibility 
violations and grouping them into "Systemic Clusters". 

Because different accessibility tools report the exact same issue using slightly 
different DOM selectors (e.g., Tool A reports `nav > ul > li > a` while Tool B 
reports `.menu-item`), this engine uses a two-tier approach:
1. Strict Bucketing: Group issues by their canonical Rule ID and UI Component.
2. Proximity Matching: Fuzzy-match the DOM snippets and selectors within that 
   bucket to determine if they point to the exact same physical node.
"""

import re
from analyzer.analyzer.fingerprint import build_fingerprint
from analyzer.analyzer.component_detector import detect_component
from analyzer.services.wcag_refs import WCAG_SUCCESS_CRITERIA
from analyzer.services.design_system import detect_design_system_issue
from analyzer.services.rule_formatter import format_rule_label
from analyzer.services.component_mapper import normalize_component
from analyzer.services.bi_fields import (
    humanize_slug,
    humanize_page_key,
    infer_owner_team,
    infer_issue_scope,
    issue_scope_sort_value,
    severity_sort_value,
    wcag_level_sort_value,
    estimate_issue_rank_score,
    get_tool_family,
)

# -------------------------
# 🧩 TIER 2: PROXIMITY LOGIC
# -------------------------

def is_proximity_match(row: dict, cluster: dict) -> bool:
    """
    Strict Proximity Matching with Proper Same-Page Fallback:
    Ensures generic/fallback fingerprints (like 'page-level-issue') never bleed 
    across different pages, but correctly group together when they occur on the same page.
    """
    
    r_fp = row.get("fingerprint")
    c_fp = cluster.get("fingerprint")

    def is_generic_fingerprint(fp: str) -> bool:
        if not fp:
            return True
        fp_lower = fp.lower()
        return "page-level-issue" in fp_lower or "unknown" in fp_lower or "document_metadata" in fp_lower

    # 1. If BOTH have unique structural hashes, match strictly on fingerprint equality
    if not is_generic_fingerprint(r_fp) and not is_generic_fingerprint(c_fp):
        return r_fp == c_fp

    # 2. Page Isolation Check: If either is generic, they MUST be on the same page
    r_page = row.get("page") or row.get("url") or row.get("document") or row.get("file")
    cluster_files = cluster.get("files", set())
    
    if r_page and cluster_files and r_page not in cluster_files:
        return False

    # 3. Same-Page Generic/Identical Fingerprint Match:
    # If they are on the same page and share the exact same fingerprint string, they match.
    if r_fp and c_fp and r_fp == c_fp:
        return True

    # 4. If both are generic page-level findings on the same page, group them together 
    # rather than fracturing them into endless separate rows.
    if is_generic_fingerprint(r_fp) and is_generic_fingerprint(c_fp):
        return True

    # 5. DOM ID Proximity Fallback (for element-level nodes)
    def extract_id(text):
        if not text: return None
        match = re.search(r'#([a-zA-Z0-9_-]+)', str(text))
        return match.group(1) if match else None

    r_sel = str(row.get("selector") or row.get("pattern") or "")
    c_sel = str(cluster.get("pattern") or "")
    
    r_id = extract_id(r_sel) or extract_id(str(row.get("dom") or ""))
    c_id = extract_id(c_sel) or extract_id(str(cluster.get("dom") or ""))

    if r_id and c_id and r_id == c_id:
        return True

    return False


# -------------------------
# 🔍 DEDUPLICATION MAIN ROUTINE
# -------------------------

def deduplicate_rows(rows: list) -> list:
    """
    Takes a flat list of normalized accessibility violations and groups them 
    into Systemic Clusters using strict bucketing (Rule ID + UI Component) 
    and proximity matching.
    """
    if not rows:
        return []

    clusters = []

    for row in rows:
        rule_id = row.get("rule_id") or row.get("rule") or row.get("id") or "unknown-rule"
        component = row.get("component") or row.get("ui_component") or row.get("element") or "general"
        
        matched_cluster = None
        for cluster in clusters:
            c_rule = cluster.get("rule_id") or cluster.get("rule") or cluster.get("id")
            c_comp = cluster.get("component") or cluster.get("ui_component")
            
            if c_rule == rule_id and c_comp == component:
                if is_proximity_match(row, cluster):
                    matched_cluster = cluster
                    break
        
        page_val = row.get("page") or row.get("url") or row.get("document") or row.get("file")

        if matched_cluster:
            if "instances" in matched_cluster:
                matched_cluster["instances"].append(row)
            else:
                matched_cluster["instances"] = [row]
            
            if "files" in matched_cluster and isinstance(matched_cluster["files"], set):
                if page_val:
                    matched_cluster["files"].add(page_val)
            elif "files" in matched_cluster and isinstance(matched_cluster["files"], list):
                if page_val and page_val not in matched_cluster["files"]:
                    matched_cluster["files"].append(page_val)
            
            if "count" in matched_cluster:
                matched_cluster["count"] += 1
            elif "occurrences" in matched_cluster:
                matched_cluster["occurrences"] += 1
        else:
            new_cluster = dict(row)
            new_cluster["rule_id"] = rule_id
            new_cluster["component"] = component
            new_cluster["instances"] = [row]
            new_cluster["files"] = {page_val} if page_val else set()
            if "count" not in new_cluster:
                new_cluster["count"] = 1
            clusters.append(new_cluster)

    return clusters