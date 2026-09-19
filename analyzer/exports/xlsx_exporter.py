"""
Excel & Power BI Exporter

This module generates a rich, multi-sheet Excel workbook. It goes beyond a simple 
flat CSV dump by constructing a fully relational Star Schema (Fact and Dimension tables) 
optimized for direct import into Power BI. It also generates native Excel charts 
and conditional formatting for immediate, out-of-the-box reporting.
"""

import re
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.utils import get_column_letter, column_index_from_string
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import ColorScaleRule

from analyzer.services.bi_fields import (
    clean_page_name, 
    humanize_slug, 
    humanize_page_key, 
    severity_sort_value, 
    issue_scope_sort_value
)
from analyzer.services.severity import normalize_severity
from analyzer.services.wcag_refs import enrich_wcag_rule, WCAG_SUCCESS_CRITERIA

# -------------------------
# 🧹 DATA SANITIZATION & HELPERS
# -------------------------

ILLEGAL_EXCEL_RE = re.compile(r"[\x00-\x08\x0B-\x0C\x0E-\x1F]")

def _excel_safe(value):
    if value is None:
        return ""
    text = str(value)
    text = ILLEGAL_EXCEL_RE.sub("", text)
    if len(text) > 32767:
        text = text[:32764] + "..."
    return text

def _format_comma_separated(value):
    if not value:
        return ""
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(v).strip() for v in value if str(v).strip())
    return str(value).strip()

def _looks_like_wcag_code(value):
    if not value:
        return False
    text = str(value).strip()
    if re.fullmatch(r"\d+\.\d+\.\d+(?:\s*\[[A-Z0-9]+\])?", text):
        return True
    if text.startswith("WCAG2"):
        return True
    return False

def _humanize_rule_id(rule_id):
    if not rule_id:
        return ""
    text = str(rule_id).strip().replace("_", " ").replace("-", " ")
    text = re.sub(r"\s+", " ", text)
    return text.title()


# -------------------------
# 🎨 EXCEL FORMATTING
# -------------------------

severity_colors = {
    "critical": "FFC7CE",
    "serious": "FFEB9C",
    "moderate": "FFF2CC",
    "minor": "C6EFCE",
    "warning": "E2EFDA",
}

def auto_width(ws):
    for i, col in enumerate(ws.columns, 1):
        max_length = 0
        for cell in col:
            if cell.value is not None:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[get_column_letter(i)].width = min(max_length + 2, 50)

def style_sheet(ws):
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    row_fill = PatternFill(start_color="F7F9FC", end_color="F7F9FC", fill_type="solid")
    for i, row in enumerate(ws.iter_rows(min_row=2), start=2):
        if i % 2 == 0:
            for cell in row:
                cell.fill = row_fill
        for cell in row:
            cell.alignment = Alignment(vertical="center", wrap_text=True)

def apply_severity_colors(ws, col_letter):
    col_idx = column_index_from_string(col_letter) - 1
    for row in ws.iter_rows(min_row=2):
        if col_idx < len(row):
            cell = row[col_idx]
            value = str(cell.value).lower() if cell.value else ""
            color = severity_colors.get(value)
            if color:
                cell.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

def apply_wcag_colors(ws, col_letter):
    wcag_colors = {"A": "C6E0B4", "AA": "FFD966", "AAA": "F4B183"}
    col_idx = column_index_from_string(col_letter) - 1
    for row in ws.iter_rows(min_row=2):
        if col_idx < len(row):
            cell = row[col_idx]
            value = str(cell.value) if cell.value else ""
            color = wcag_colors.get(value)
            if color:
                cell.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

def _write_sheet(ws, headers, rows, severity_col=None, wcag_level_col=None):
    ws.append([_excel_safe(v) for v in headers])
    for row in rows:
        ws.append([_excel_safe(v) for v in row])
        
    style_sheet(ws)
    auto_width(ws)
    
    if severity_col:
        apply_severity_colors(ws, severity_col)
    if wcag_level_col:
        apply_wcag_colors(ws, wcag_level_col)


# -------------------------
# 🏗️ DATA RESOLUTION & MODELING
# -------------------------

def _resolve_rule_display(row):
    if not isinstance(row, dict):
        return ""
    for key in ("rule_name", "rule_label", "title"):
        value = row.get(key)
        if value and not _looks_like_wcag_code(value):
            return str(value)

    rule_id = row.get("ruleId") or row.get("rule_id")
    if rule_id and not _looks_like_wcag_code(rule_id):
        return _humanize_rule_id(rule_id)

    wcag = row.get("wcag")
    wcag_title = row.get("wcag_title")
    if wcag_title:
        return str(wcag_title)

    if wcag:
        meta = WCAG_SUCCESS_CRITERIA.get(str(wcag).strip(), {})
        title = meta.get("title")
        if title:
            return str(title)
        return str(wcag)

    if rule_id:
        return str(rule_id)

    value = row.get("rule")
    if value:
        return str(value)

    return ""

def _resolve_wcag_name(row):
    if not isinstance(row, dict):
        return ""
    wcag = row.get("wcag")
    if not wcag:
        return ""
    meta = WCAG_SUCCESS_CRITERIA.get(str(wcag).strip(), {})
    return meta.get("title", "")

def _resolve_consensus(r, cluster):
    if not isinstance(r, dict): r = {}
    if not isinstance(cluster, dict): cluster = {}
    
    val = r.get("consensus") or cluster.get("consensus")
    if val:
        return str(val)

    tool_count = r.get("tool_count") or r.get("tool_family_count") or cluster.get("tool_count") or 1
    sources = r.get("sources") or cluster.get("sources") or []
    if isinstance(sources, (list, set, tuple)):
        src_count = len(sources)
    elif isinstance(sources, str) and sources:
        src_count = len([s for s in sources.split(",") if s.strip()])
    else:
        src_count = 1

    effective_count = max(tool_count, src_count)
    if effective_count >= 3:
        return "Strong"
    elif effective_count == 2:
        return "Some"
    return "Single-tool"

def _resolve_confidence(r, cluster):
    if not isinstance(r, dict): r = {}
    if not isinstance(cluster, dict): cluster = {}

    val = r.get("confidence") or cluster.get("confidence")
    if val:
        return str(val)

    consensus = _resolve_consensus(r, cluster)
    pages_count = r.get("affected_pages_count") or cluster.get("affected_pages_count") or 1

    if consensus == "Strong" or (consensus == "Some" and pages_count > 1):
        return "High"
    elif consensus == "Some" or pages_count > 2:
        return "Established"
    return "Emerging"

def _build_powerbi_rows(rows, clusters):
    dataset = []
    if not rows:
        return dataset

    cluster_map = {}
    for c in clusters or []:
        if isinstance(c, dict):
            pat = c.get("pattern") or c.get("display_pattern") or c.get("rule_id") or c.get("rule")
            if pat:
                cluster_map[str(pat)] = c

    pattern_page_counts = defaultdict(set)
    for r in rows:
        if not isinstance(r, dict):
            continue
        pat = str(r.get("pattern") or r.get("display_pattern") or r.get("rule_id") or r.get("rule") or "")
        if not pat:
            continue
        
        files_list = r.get("files") if isinstance(r.get("files"), (list, tuple, set)) else []
        for f in files_list:
            if f:
                pattern_page_counts[pat].add(str(f).strip())
                
        page_val = (
            r.get("page_names") or 
            r.get("page_display") or 
            r.get("page") or 
            r.get("url") or 
            r.get("file") or 
            r.get("filename") or 
            r.get("page_name")
        )
        if page_val:
            for p in str(page_val).split(","):
                if p.strip():
                    pattern_page_counts[pat].add(p.strip())

    for idx, r in enumerate(rows, start=1):
        if not isinstance(r, dict):
            continue
        try:
            pat_raw = r.get("pattern") or r.get("display_pattern") or r.get("rule_id") or r.get("rule")
            pat_str = str(pat_raw) if pat_raw is not None else ""
            cluster = cluster_map.get(pat_str, {})
            true_page_count = len(pattern_page_counts.get(pat_str, set())) or 1
            
            files_list = r.get("files") if isinstance(r.get("files"), (list, tuple, set)) else []
            page_names_val = ", ".join(str(f) for f in files_list if f) if files_list else (r.get("page_names") or r.get("page"))
            
            raw_page = (
                (files_list[0] if files_list else None) or
                r.get("page") or 
                r.get("url") or 
                r.get("file") or 
                r.get("filename") or 
                r.get("page_name") or 
                r.get("documentTitle") or
                (str(page_names_val).split(",")[0].strip() if page_names_val else None) or
                "Unknown"
            )
            raw_page = str(raw_page)
            
            resolved_page_display = None
            for candidate in [r.get("page_display"), r.get("page_name")]:
                if candidate and str(candidate).strip().lower() not in ("none", "unknown", ""):
                    resolved_page_display = str(candidate).strip()
                    break
            
            if not resolved_page_display:
                try:
                    resolved_page_display = humanize_page_key(raw_page) or clean_page_name(raw_page)
                except Exception:
                    resolved_page_display = raw_page

            if not resolved_page_display or str(resolved_page_display).lower() in ("none", "unknown", ""):
                resolved_page_display = raw_page if raw_page != "Unknown" else "Unknown"

            final_page_names = (
                page_names_val or 
                r.get("page_name") or 
                resolved_page_display
            )

            sev = normalize_severity(r.get("severity"))
            sev_sort = r.get("severity_sort") if r.get("severity_sort") is not None else severity_sort_value(sev)
            wcag_lvl_sort = r.get("wcag_level_sort") if r.get("wcag_level_sort") is not None else 99
            scope_val = cluster.get("issue_scope") or r.get("issue_scope") or "Unknown"
            scope_sort = cluster.get("issue_scope_sort") or r.get("issue_scope_sort") or issue_scope_sort_value(scope_val)

            dataset.append({
                "finding_key": idx,
                "page": raw_page,
                "page_display": str(resolved_page_display),
                "page_names": str(final_page_names),
                "rule": _resolve_rule_display(r),
                "wcag_name": _resolve_wcag_name(r),
                "rule_id": str(r.get("ruleId") or r.get("rule_id") or ""),
                "wcag": str(r.get("wcag") or ""),
                "wcag_level": str(r.get("wcag_level") or ""),
                "wcag_level_sort": wcag_lvl_sort,
                "severity": sev,
                "severity_sort": sev_sort,
                "severity_label": str(r.get("severity_label") or humanize_slug(sev)),
                "component": str(r.get("component") or ""),
                "component_display": str(r.get("component_display") or humanize_slug(r.get("component"))),
                "component_group": str(r.get("component_group") or ""),
                "component_group_display": str(r.get("component_group_display") or humanize_slug(r.get("component_group"))),
                "display_pattern": str(r.get("display_pattern") or humanize_slug(r.get("pattern"))),
                "pattern": str(r.get("pattern") or ""),
                "design_system": str(r.get("design_system") or ""),
                "design_system_issue": bool(cluster.get("design_system_issue") or r.get("design_system_issue")),
                "issue_scope": str(scope_val),
                "issue_scope_sort": scope_sort,
                "is_systemic": bool(cluster.get("systemic") or r.get("is_systemic")),
                "affected_pages_count": true_page_count,
                "issue_rank_score": cluster.get("issue_rank_score") or r.get("issue_rank_score") or 0,
                "owner_team": str(cluster.get("owner_team") or r.get("owner_team") or ""),
                "root_cause": str(cluster.get("root_cause") or ""),
                "instance_count": r.get("instance_count") or 1,
                "tool_count": r.get("tool_count") or 1,
                "tool_family_count": r.get("tool_family_count") or 1,
                "tool_families": _format_comma_separated(r.get("tool_families")),
                "consensus": _resolve_consensus(r, cluster),
                "confidence": _resolve_confidence(r, cluster),
                "message": str(r.get("message") or ""),
                "dom": str(r.get("dom") or ""),
                "dom_path": str(r.get("dom_path") or r.get("selector") or r.get("dom") or ""),
                "fingerprint": str(r.get("fingerprint") or cluster.get("fingerprint") or ""),
                "sources": _format_comma_separated(r.get("sources")),
                "source": str(r.get("source") or ""),
            })
        except Exception:
            sev = normalize_severity(r.get("severity")) if isinstance(r, dict) else "unknown"
            rule_id = str(r.get("ruleId") or r.get("rule_id") or "") if isinstance(r, dict) else ""
            wcag = str(r.get("wcag") or "") if isinstance(r, dict) else ""
            dataset.append({
                "finding_key": idx,
                "page": "Unknown",
                "page_display": "Unknown",
                "page_names": "Unknown",
                "rule": _resolve_rule_display(r) if isinstance(r, dict) else "",
                "wcag_name": _resolve_wcag_name(r) if isinstance(r, dict) else "",
                "rule_id": rule_id,
                "wcag": wcag,
                "wcag_level": str(r.get("wcag_level") or "") if isinstance(r, dict) else "",
                "wcag_level_sort": 99,
                "severity": sev,
                "severity_sort": severity_sort_value(sev),
                "severity_label": humanize_slug(sev),
                "component": "unknown",
                "component_display": "Unknown",
                "component_group": "unknown",
                "component_group_display": "Unknown",
                "display_pattern": "Unknown",
                "pattern": "unknown",
                "design_system": "",
                "design_system_issue": False,
                "issue_scope": "Unknown",
                "issue_scope_sort": 99,
                "is_systemic": False,
                "affected_pages_count": 1,
                "issue_rank_score": 0,
                "owner_team": "Unassigned",
                "root_cause": "",
                "instance_count": 1,
                "tool_count": 1,
                "tool_family_count": 1,
                "tool_families": "",
                "consensus": "Single-tool",
                "confidence": "Emerging",
                "message": str(r.get("message") or "") if isinstance(r, dict) else "",
                "dom": str(r.get("dom") or "") if isinstance(r, dict) else "",
                "dom_path": str(r.get("dom_path") or r.get("selector") or r.get("dom") or "") if isinstance(r, dict) else "",
                "fingerprint": str(r.get("fingerprint") or "") if isinstance(r, dict) else "",
                "sources": "",
                "source": str(r.get("source") or "") if isinstance(r, dict) else "",
            })
            
    return dataset

def _build_star_schema(powerbi_rows):
    def ordered_unique(rows, key_field):
        seen = set()
        items = []
        for row in rows:
            key = row.get(key_field)
            if key in seen:
                continue
            seen.add(key)
            items.append(row)
        return items

    pattern_stats = {}
    for row in powerbi_rows:
        pattern = row.get("pattern")
        if not pattern: continue
        
        stats = pattern_stats.setdefault(pattern, {
            "display_pattern": row.get("display_pattern"),
            "design_system": row.get("design_system"),
            "design_system_issue": False,
            "issue_scope": row.get("issue_scope") or "Unknown",
            "issue_scope_sort": row.get("issue_scope_sort") if row.get("issue_scope_sort") is not None else issue_scope_sort_value(row.get("issue_scope")),
            "is_systemic": False,
            "affected_pages_count": 0,
            "issue_rank_score": 0,
            "root_cause": row.get("root_cause"),
            "component": row.get("component"),
            "component_display": row.get("component_display"),
            "owner_team": row.get("owner_team"),
            "severity": row.get("severity"),
            "severity_display": row.get("severity_label") or humanize_slug(row.get("severity")),
            "severity_sort": row.get("severity_sort") if row.get("severity_sort") is not None else severity_sort_value(row.get("severity")),
            "findings_count": 0,
            "page_keys": set(),
        })
        
        stats["findings_count"] += 1
        stats["design_system_issue"] = stats["design_system_issue"] or bool(row.get("design_system_issue"))
        stats["is_systemic"] = stats["is_systemic"] or bool(row.get("is_systemic"))
        
        row_scope_sort = row.get("issue_scope_sort") if row.get("issue_scope_sort") is not None else 99
        stat_scope_sort = stats.get("issue_scope_sort") if stats.get("issue_scope_sort") is not None else 99
        if row_scope_sort < stat_scope_sort:
            stats["issue_scope"] = row.get("issue_scope") or stats.get("issue_scope")
            stats["issue_scope_sort"] = row_scope_sort
            
        stats["affected_pages_count"] = max(stats["affected_pages_count"], row.get("affected_pages_count") or 0)
        stats["issue_rank_score"] = max(stats["issue_rank_score"], row.get("issue_rank_score") or 0)
        
        page = row.get("page")
        if page:
            stats["page_keys"].add(page)
            
        current_sort = row.get("severity_sort") if row.get("severity_sort") is not None else severity_sort_value(row.get("severity"))
        if current_sort < stats["severity_sort"]:
            stats["severity_sort"] = current_sort
            stats["severity"] = row.get("severity")
            stats["severity_display"] = row.get("severity_label") or humanize_slug(row.get("severity"))

    ranked_patterns = sorted(
        pattern_stats.items(),
        key=lambda item: (
            item[1]["issue_rank_score"],
            item[1]["affected_pages_count"] or len(item[1]["page_keys"]),
            item[1]["findings_count"],
            -item[1]["severity_sort"],
        ),
        reverse=True,
    )
    for rank, (_, stats) in enumerate(ranked_patterns, start=1):
        stats["top_fix_rank"] = rank
        stats["top_fix_candidate"] = rank <= 10
        if not stats["affected_pages_count"]:
            stats["affected_pages_count"] = len(stats["page_keys"])

    page_dim = []
    page_key_map = {}
    for idx, row in enumerate(ordered_unique(powerbi_rows, "page"), start=1):
        page_key_map[row.get("page")] = idx
        page_dim.append({
            "page_key": idx,
            "page": row.get("page"),
            "page_display": row.get("page_display"),
        })

    rule_dim = []
    rule_key_map = {}
    seen_rule_codes = set()
    rule_key_idx = 1
    for row in powerbi_rows:
        rule_code = row.get("rule_id") or row.get("wcag") or row.get("rule")
        if not rule_code or rule_code in seen_rule_codes:
            continue
        seen_rule_codes.add(rule_code)
        rule_key_map[rule_code] = rule_key_idx
        rule_dim.append({
            "rule_key": rule_key_idx,
            "rule_id": row.get("rule_id"),
            "rule": row.get("rule"),
            "wcag": row.get("wcag"),
            "wcag_name": row.get("wcag_name"),
            "wcag_level": row.get("wcag_level"),
            "wcag_level_sort": row.get("wcag_level_sort"),
        })
        rule_key_idx += 1

    component_dim = []
    component_key_map = {}
    for idx, row in enumerate(ordered_unique(powerbi_rows, "component"), start=1):
        component_key_map[row.get("component")] = idx
        component_dim.append({
            "component_key": idx,
            "component": row.get("component"),
            "component_display": row.get("component_display"),
            "component_group": row.get("component_group"),
            "component_group_display": row.get("component_group_display"),
            "owner_team": row.get("owner_team"),
        })

    pattern_dim = []
    pattern_key_map = {}
    for idx, row in enumerate(ordered_unique(powerbi_rows, "pattern"), start=1):
        pattern = row.get("pattern")
        pattern_key_map[pattern] = idx
        stats = pattern_stats.get(pattern, {})
        pattern_dim.append({
            "pattern_key": idx,
            "pattern": pattern,
            "display_pattern": row.get("display_pattern"),
            "design_system": row.get("design_system"),
            "design_system_issue": stats.get("design_system_issue", row.get("design_system_issue")),
            "is_systemic": stats.get("is_systemic", row.get("is_systemic")),
            "affected_pages_count": stats.get("affected_pages_count", row.get("affected_pages_count")),
            "issue_rank_score": stats.get("issue_rank_score", row.get("issue_rank_score")),
            "root_cause": row.get("root_cause"),
            "component_display": stats.get("component_display"),
            "owner_team": stats.get("owner_team"),
            "severity": stats.get("severity"),
            "severity_display": stats.get("severity_display"),
            "severity_sort": stats.get("severity_sort"),
            "findings_count": stats.get("findings_count", 0),
            "top_fix_rank": stats.get("top_fix_rank"),
            "top_fix_candidate": stats.get("top_fix_candidate"),
        })

    fact_findings = []
    for row in powerbi_rows:
        rule_code = row.get("rule_id") or row.get("wcag") or row.get("rule")
        stats = pattern_stats.get(row.get("pattern"), {})
        fact_findings.append({
            "finding_key": row.get("finding_key"),
            "page_key": page_key_map.get(row.get("page")),
            "rule_key": rule_key_map.get(rule_code),
            "component_key": component_key_map.get(row.get("component")),
            "pattern_key": pattern_key_map.get(row.get("pattern")),
            "severity": row.get("severity"),
            "severity_sort": row.get("severity_sort"),
            "severity_label": row.get("severity_label"),
            "design_system_issue": row.get("design_system_issue"),
            "issue_scope": row.get("issue_scope"),
            "issue_scope_sort": row.get("issue_scope_sort"),
            "is_systemic": row.get("is_systemic"),
            "affected_pages_count": row.get("affected_pages_count"),
            "issue_rank_score": row.get("issue_rank_score"),
            "pattern_findings_count": stats.get("findings_count", 1),
            "top_fix_rank": stats.get("top_fix_rank"),
            "top_fix_candidate": stats.get("top_fix_candidate"),
            "instance_count": row.get("instance_count"),
            "tool_count": row.get("tool_count"),
            "tool_family_count": row.get("tool_family_count"),
            "tool_families": row.get("tool_families"),
            "consensus": row.get("consensus"),
            "confidence": row.get("confidence"),
            "source": row.get("source"),
            "sources": row.get("sources"),
            "message": row.get("message"),
            "dom": row.get("dom"),
            "dom_path": row.get("dom_path"),
            "fingerprint": row.get("fingerprint"),
        })

    fix_panel = []
    for pattern, stats in ranked_patterns[:10]:
        pattern_key = pattern_key_map.get(pattern)
        component_key = component_key_map.get(stats.get("component"))
        fix_panel.append({
            "top_fix_rank": stats.get("top_fix_rank"),
            "pattern_key": pattern_key,
            "component_key": component_key,
            "display_pattern": stats.get("display_pattern"),
            "component_display": stats.get("component_display"),
            "severity_display": stats.get("severity_display"),
            "severity_sort": stats.get("severity_sort"),
            "findings_count": stats.get("findings_count"),
            "affected_pages_count": stats.get("affected_pages_count"),
            "systemic_label": "Yes" if stats.get("is_systemic") else "No",
            "is_systemic": stats.get("is_systemic"),
            "owner_team": stats.get("owner_team"),
            "priority_score": stats.get("issue_rank_score"),
            "root_cause": stats.get("root_cause"),
        })

    return {
        "fact_findings": fact_findings,
        "dim_page": page_dim,
        "dim_rule": rule_dim,
        "dim_component": component_dim,
        "dim_pattern": pattern_dim,
        "fix_panel": fix_panel,
    }


# -------------------------
# 📈 NATIVE EXCEL CHARTS
# -------------------------

def _add_fix_impact_chart(ws, data_sheet_name):
    try:
        data_ws = ws.parent[data_sheet_name]
        if data_ws.max_row < 2:
            return
        chart = BarChart()
        chart.type = "bar"
        chart.style = 10
        chart.title = "Fix-once impact by pattern"
        chart.y_axis.title = "Pattern"
        chart.x_axis.title = "Affected pages"
        chart.height = 8
        chart.width = 18

        data = Reference(data_ws, min_col=9, min_row=1, max_row=min(11, data_ws.max_row))
        cats = Reference(data_ws, min_col=4, min_row=2, max_row=min(11, data_ws.max_row))
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        chart.dLbls = DataLabelList()
        chart.dLbls.showVal = True
        ws.add_chart(chart, "B2")
    except Exception as e:
        print(f"Warning: Fix impact chart could not be created: {e}")

def _add_owner_team_chart(ws, data_sheet_name):
    try:
        source = ws.parent[data_sheet_name]
        if source.max_row < 2:
            return
            
        owner_counts = defaultdict(int)
        for row in source.iter_rows(min_row=2, values_only=True):
            if not row:
                continue
            owner = (row[11] if len(row) > 11 and row[11] else "Unassigned")
            findings = row[7] if len(row) > 7 and row[7] is not None else 0
            try:
                val = int(findings)
            except (ValueError, TypeError):
                val = 0
            owner_counts[str(owner)] += val

        owner_sheet = ws.parent.create_sheet("Chart Data - Owners")
        owner_sheet.append(["Owner Team", "Findings"])
        for owner, total in sorted(owner_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
            owner_sheet.append([owner, total])

        if owner_sheet.max_row >= 2:
            chart = BarChart()
            chart.style = 10
            chart.title = "Owner team workload"
            chart.y_axis.title = "Findings"
            chart.x_axis.title = "Owner team"
            chart.height = 7
            chart.width = 16

            data = Reference(owner_sheet, min_col=2, min_row=1, max_row=owner_sheet.max_row)
            cats = Reference(owner_sheet, min_col=1, min_row=2, max_row=owner_sheet.max_row)
            chart.add_data(data, titles_from_data=True)
            chart.set_categories(cats)
            chart.dLbls = DataLabelList()
            chart.dLbls.showVal = True
            ws.add_chart(chart, "B20")
    except Exception as e:
        print(f"Warning: Owner team chart could not be created: {e}")

def _add_page_pareto_sheet(wb, powerbi_data):
    counts = defaultdict(int)
    for row in powerbi_data:
        counts[row.get("page_display") or row.get("page") or "Unknown"] += 1

    sorted_pages = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:20]
    ws = wb.create_sheet("Page Pareto")
    ws.append(["Page", "Findings", "Cumulative Findings", "Cumulative %"])
    running = 0
    total = sum(v for _, v in sorted_pages) or 1
    for page, value in sorted_pages:
        running += value
        ws.append([page, value, running, running / total])

    style_sheet(ws)
    auto_width(ws)
    for cell in ws["D"][1:]:
        cell.number_format = "0.0%"

    if ws.max_row >= 2:
        try:
            bar = BarChart()
            bar.title = "Page concentration Pareto"
            bar.y_axis.title = "Findings"
            bar.x_axis.title = "Page"
            bar.height = 8
            bar.width = 18
            data = Reference(ws, min_col=2, min_row=1, max_row=ws.max_row)
            cats = Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
            bar.add_data(data, titles_from_data=True)
            bar.set_categories(cats)
            bar.dLbls = DataLabelList()
            bar.dLbls.showVal = True

            line = LineChart()
            line.y_axis.title = "Cumulative %"
            line.height = 8
            line.width = 18
            line_data = Reference(ws, min_col=4, min_row=1, max_row=ws.max_row)
            line.add_data(line_data, titles_from_data=True)
            line.set_categories(cats)
            line.y_axis.crosses = "max"
            line.y_axis.number_format = "0%"
            line.legend = None

            bar += line
            ws.add_chart(bar, "F2")
        except Exception as e:
            print(f"Warning: Pareto chart could not be created: {e}")
    return ws

def _add_component_severity_heatmap(wb, powerbi_data):
    matrix = defaultdict(lambda: defaultdict(int))
    severities = ["critical", "serious", "moderate", "minor", "warning", "unknown"]

    for row in powerbi_data:
        comp = row.get("component_display") or row.get("component") or "Other"
        sev = str(row.get("severity") or "unknown").lower()
        if sev not in severities:
            sev = "unknown"
        matrix[comp][sev] += 1

    components = sorted(matrix.keys(), key=lambda c: sum(matrix[c].values()), reverse=True)[:20]
    ws = wb.create_sheet("Component Severity Heatmap")
    ws.append(["Component"] + [s.title() for s in severities])

    for comp in components:
        ws.append([comp] + [matrix[comp][s] for s in severities])

    style_sheet(ws)
    auto_width(ws)

    if ws.max_row >= 2:
        try:
            rng = f"B2:G{ws.max_row}"
            ws.conditional_formatting.add(
                rng,
                ColorScaleRule(
                    start_type="min", start_color="FFF7FB",
                    mid_type="percentile", mid_value=50, mid_color="9ECAE1",
                    end_type="max", end_color="3182BD"
                )
            )
        except Exception as e:
            print(f"Warning: Heatmap formatting failed: {e}")
    return ws

def _add_component_wcag_matrix(wb, powerbi_data):
    matrix = defaultdict(lambda: defaultdict(int))

    for row in powerbi_data:
        comp = row.get("component_display") or row.get("component") or "Other"
        wcag = str(row.get("wcag") or "Unmapped")
        matrix[comp][wcag] += 1

    all_wcag = sorted(
        {wcag for comp_map in matrix.values() for wcag in comp_map.keys()},
        key=lambda x: (x == "Unmapped", str(x))
    )
    top_components = sorted(matrix.keys(), key=lambda c: sum(matrix[c].values()), reverse=True)[:20]
    top_wcag = all_wcag[:15]

    ws = wb.create_sheet("Component WCAG Matrix")
    ws.append(["Component"] + top_wcag)

    for comp in top_components:
        ws.append([comp] + [matrix[comp].get(w, 0) for w in top_wcag])

    style_sheet(ws)
    auto_width(ws)

    if ws.max_row >= 2 and ws.max_column >= 2:
        try:
            end_col = get_column_letter(ws.max_column)
            rng = f"B2:{end_col}{ws.max_row}"
            ws.conditional_formatting.add(
                rng,
                ColorScaleRule(
                    start_type="min", start_color="F7FBFF",
                    mid_type="percentile", mid_value=50, mid_color="C6DBEF",
                    end_type="max", end_color="2171B5"
                )
            )
        except Exception as e:
            print(f"Warning: WCAG matrix formatting failed: {e}")
    return ws

def _add_workbook_charts_sheet(wb, fix_panel_rows, powerbi_data):
    if "Workbook Charts" in wb.sheetnames:
        del wb["Workbook Charts"]
    ws = wb.create_sheet("Workbook Charts")
    ws["A1"] = "Workbook Charts"
    ws["A2"] = "These charts summarize remediation opportunity, ownership, and concentration."
    ws["A1"].font = Font(bold=True, size=16)

    if "Fix Once Benefit Many" in wb.sheetnames and wb["Fix Once Benefit Many"].max_row >= 2:
        _add_fix_impact_chart(ws, "Fix Once Benefit Many")
        _add_owner_team_chart(ws, "Fix Once Benefit Many")

    return ws


# -------------------------
# 🚀 MAIN EXPORTER ENTRYPOINT
# -------------------------

def export_xlsx(rows, clusters, metrics, output_path):
    if not isinstance(rows, (list, tuple)):
        rows = []
    if not isinstance(clusters, (list, tuple)):
        clusters = []
    if not isinstance(metrics, dict):
        metrics = {}

    core_rows = [r for r in rows if isinstance(r, dict) and r.get("source") != "nu-html-checker"]
    nu_html_rows = [r for r in rows if isinstance(r, dict) and r.get("source") == "nu-html-checker"]

    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Summary"
    
    summary_rows = [
        ["Metric", "Value"],
        ["Violations", metrics.get("violations", 0)],
        ["Pages Affected", metrics.get("pages", 0)],
        ["Distinct WCAG Criteria", metrics.get("distinct_wcag_criteria", 0)],
        ["Shared Source Impact (%)", metrics.get("shared_pattern_impact", 0)],
        ["Accessibility Debt Index", metrics.get("accessibility_debt_index", 0)],
    ]

    for row in summary_rows:
        sanitized_row = []
        for item in row:
            if item is None:
                sanitized_row.append("")
            elif isinstance(item, (list, tuple, set)):
                sanitized_row.append(", ".join(str(i) for i in item if i is not None))
            else:
                sanitized_row.append(item)
        ws_summary.append(sanitized_row)

    style_sheet(ws_summary)
    auto_width(ws_summary)

    powerbi_data = _build_powerbi_rows(core_rows, clusters)

    # --- Systemic Clusters Sheet ---
    cluster_headers = [
        "Rule", "WCAG", "Level", "Level Sort", "Severity", "Severity Sort",
        "Component", "Component Group", "Display Pattern", "Systemic",
        "Design System Issue", "Consensus", "Confidence", "Pages", "Affected Pages", "Count", "Issue Rank Score",
        "Owner Team", "Root Cause", "DOM Path", "Fingerprint", "Message", "Sources"
    ]
    
    systemic_agg = defaultdict(lambda: {
        "rule": "", "wcag": "", "wcag_level": "", "wcag_level_sort": 99,
        "severity": "", "severity_sort": 99, "component": "", "component_group": "",
        "display_pattern": "", "systemic": False, "design_system_issue": False,
        "pages_set": set(), "count": 0, "max_rank": 0,
        "owner_team": "", "root_cause": "", "dom_path": "", "fingerprint": "", 
        "message": "", "sources": set(),
        "consensus": "", "confidence": ""
    })

    for r in powerbi_data:
        if r.get("component") == "third_party":
            continue
            
        pat = r.get("pattern") or r.get("display_pattern") or r.get("rule_id") or r.get("rule")
        if not pat:
            continue

        agg = systemic_agg[str(pat)]

        agg["consensus"] = r.get("consensus") or agg["consensus"]
        agg["confidence"] = r.get("confidence") or agg["confidence"]
        agg["rule"] = r.get("rule") or agg["rule"]
        agg["wcag"] = r.get("wcag") or agg["wcag"]
        agg["wcag_level"] = r.get("wcag_level") or agg["wcag_level"]
        
        r_lvl_sort = r.get("wcag_level_sort") if r.get("wcag_level_sort") is not None else 99
        agg["wcag_level_sort"] = min(agg["wcag_level_sort"], r_lvl_sort)
        
        r_sev_sort = r.get("severity_sort") if r.get("severity_sort") is not None else 99
        if r_sev_sort < agg["severity_sort"]:
            agg["severity_sort"] = r_sev_sort
            agg["severity"] = r.get("severity")
            
        agg["component"] = r.get("component_display") or agg["component"]
        agg["component_group"] = r.get("component_group_display") or agg["component_group"]
        agg["display_pattern"] = r.get("display_pattern") or agg["display_pattern"]
        agg["systemic"] = agg["systemic"] or bool(r.get("is_systemic"))
        agg["design_system_issue"] = agg["design_system_issue"] or bool(r.get("design_system_issue"))
        
        page_data = r.get("page_names") or r.get("page_display") or r.get("page")
        if page_data:
            for p in str(page_data).split(","):
                p_clean = p.strip()
                if p_clean:
                    agg["pages_set"].add(p_clean)
            
        agg["count"] += r.get("instance_count") or 1
        agg["max_rank"] = max(agg["max_rank"], r.get("issue_rank_score") or 0)
        agg["owner_team"] = r.get("owner_team") or agg["owner_team"]
        agg["root_cause"] = r.get("root_cause") or agg["root_cause"]
        
        agg["dom_path"] = agg["dom_path"] or r.get("dom_path")
        agg["fingerprint"] = agg["fingerprint"] or r.get("fingerprint")
        agg["message"] = agg["message"] or r.get("message")
        
        src = r.get("sources") or r.get("source")
        if src:
            for s in str(src).split(","):
                s_clean = s.strip()
                if s_clean:
                    agg["sources"].add(s_clean)

    cluster_rows = []
    for pat, data in sorted(
        systemic_agg.items(), 
        key=lambda x: (x[1]["max_rank"], len(x[1]["pages_set"])), 
        reverse=True
    ):
        cluster_rows.append([
            data["rule"],
            data["wcag"],
            data["wcag_level"],
            data["wcag_level_sort"],
            data["severity"],
            data["severity_sort"],
            data["component"],
            data["component_group"],
            data["display_pattern"],
            "Yes" if (data["systemic"] or len(data["pages_set"]) > 1) else "No",
            "Yes" if data["design_system_issue"] else "No",
            data["consensus"],
            data["confidence"],
            ", ".join(sorted(data["pages_set"]))[:500],
            len(data["pages_set"]),
            data["count"],
            data["max_rank"],
            data["owner_team"],
            data["root_cause"],
            data["dom_path"],
            data["fingerprint"],
            data["message"],
            ", ".join(sorted(data["sources"]))
        ])
            
    ws_clusters = wb.create_sheet("Systemic Clusters")
    _write_sheet(ws_clusters, cluster_headers, cluster_rows, severity_col="E", wcag_level_col="C")

    # --- Issue Details Sheet ---
    details_headers = [
        "Page", "Affected Pages", "Rule", "Rule Id", "WCAG", "WCAG Name", "Level", "Level Sort",
        "Severity", "Severity Sort", "Component", "Component Group", "Display Pattern",
        "Design System", "Design System Issue", "Systemic", "Affected Pages Count",
        "Issue Rank Score", "Owner Team", "Consensus", "Confidence", "Instances",
        "Tool Count", "DOM", "DOM Path", "Fingerprint", "Message", "Sources"
    ]
    detail_rows = []
    for r in powerbi_data:
        detail_rows.append([
            r.get("page", "Unknown"),
            r.get("page_names", ""),
            r.get("rule", ""),
            r.get("rule_id", ""),
            r.get("wcag", ""),
            r.get("wcag_name", ""),
            r.get("wcag_level", ""),
            r.get("wcag_level_sort", 99),
            r.get("severity", ""),
            r.get("severity_sort", 99),
            r.get("component_display", ""),
            r.get("component_group_display", ""),
            r.get("display_pattern", ""),
            r.get("design_system", ""),
            "Yes" if r.get("design_system_issue") else "No",
            "Yes" if r.get("is_systemic") else "No",
            r.get("affected_pages_count", 1),
            r.get("issue_rank_score", 0),
            r.get("owner_team", ""),
            r.get("consensus", ""),
            r.get("confidence", ""),
            r.get("instance_count", 1),
            r.get("tool_count", 1),
            r.get("dom", ""),
            r.get("dom_path", ""),
            r.get("fingerprint", ""),
            r.get("message", ""),
            r.get("sources", ""),
        ])
    ws_details = wb.create_sheet("Issue Details")
    _write_sheet(ws_details, details_headers, detail_rows, severity_col="I", wcag_level_col="G")

    # --- Star Schema Generation ---
    schema = _build_star_schema(powerbi_data)

    fact_headers = [
        "finding_key", "page_key", "rule_key", "component_key", "pattern_key",
        "severity", "severity_sort", "severity_label", "design_system_issue", "issue_scope", "issue_scope_sort", "is_systemic",
        "affected_pages_count", "issue_rank_score", "pattern_findings_count", "top_fix_rank",
        "top_fix_candidate", "instance_count", "tool_count", "consensus", "confidence",
        "source", "sources", "message", "dom", "dom_path", "fingerprint"
    ]
    fact_rows = [[row.get(h) for h in fact_headers] for row in schema["fact_findings"]]
    ws_fact = wb.create_sheet("Fact Findings")
    _write_sheet(ws_fact, fact_headers, fact_rows, severity_col="F")

    dim_page_headers = ["page_key", "page", "page_display"]
    dim_page_rows = [[row.get(h) for h in dim_page_headers] for row in schema["dim_page"]]
    ws_dim_page = wb.create_sheet("Dim Page")
    _write_sheet(ws_dim_page, dim_page_headers, dim_page_rows)

    dim_rule_headers = ["rule_key", "rule_id", "rule", "wcag", "wcag_name", "wcag_level", "wcag_level_sort"]
    dim_rule_rows = [[row.get(h) for h in dim_rule_headers] for row in schema["dim_rule"]]
    ws_dim_rule = wb.create_sheet("Dim Rule")
    _write_sheet(ws_dim_rule, dim_rule_headers, dim_rule_rows, wcag_level_col="F")

    dim_component_headers = ["component_key", "component", "component_display", "component_group", "component_group_display", "owner_team"]
    dim_component_rows = [[row.get(h) for h in dim_component_headers] for row in schema["dim_component"]]
    ws_dim_component = wb.create_sheet("Dim Component")
    _write_sheet(ws_dim_component, dim_component_headers, dim_component_rows)

    dim_pattern_headers = [
        "pattern_key", "pattern", "display_pattern", "design_system", "design_system_issue",
        "is_systemic", "affected_pages_count", "issue_rank_score", "root_cause",
        "component_display", "owner_team", "severity", "severity_display", "severity_sort",
        "findings_count", "top_fix_rank", "top_fix_candidate"
    ]
    dim_pattern_rows = [[row.get(h) for h in dim_pattern_headers] for row in schema["dim_pattern"]]
    ws_dim_pattern = wb.create_sheet("Dim Pattern")
    _write_sheet(ws_dim_pattern, dim_pattern_headers, dim_pattern_rows)

    # --- Dashboard Supporting Sheets ---
    fix_panel_headers = [
        "top_fix_rank", "pattern_key", "component_key", "display_pattern", "component_display",
        "severity_display", "severity_sort", "findings_count", "affected_pages_count",
        "systemic_label", "is_systemic", "owner_team", "priority_score", "root_cause"
    ]
    fix_panel_rows = [[row.get(h) for h in fix_panel_headers] for row in schema["fix_panel"]]
    ws_fix_panel = wb.create_sheet("Fix Once Benefit Many")
    _write_sheet(ws_fix_panel, fix_panel_headers, fix_panel_rows, severity_col="F")

    # --- Dashboard Visuals & Charts ---
    _add_component_severity_heatmap(wb, powerbi_data)
    _add_component_wcag_matrix(wb, powerbi_data)
    _add_page_pareto_sheet(wb, powerbi_data)
    _add_workbook_charts_sheet(wb, fix_panel_rows, powerbi_data)

    # --- Isolated Nu HTML Validation Sheet ---
    if nu_html_rows:
        ws_nu = wb.create_sheet("Nu HTML Validation")
        nu_headers = ["Specification Message", "Element Extract"]
        nu_table_rows = [[r.get("message"), r.get("selector") or r.get("dom")] for r in nu_html_rows]
        _write_sheet(ws_nu, nu_headers, nu_table_rows)

    wb.save(output_path)
    print(f"✅ Save successful: {output_path}")