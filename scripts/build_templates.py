#!/usr/bin/env python3
"""Build templates/staff-by-year.xlsx and its CSVs (maintainers only; needs openpyxl).

  python3 scripts/build_templates.py                 # blank template into templates/
  python3 scripts/build_templates.py --example DIR   # filled synthetic sheet (a made-up studio) into DIR

The Tools tab lists every tool in measure-data's master list (docs/tools.json; default: a measure-data clone next
to this repository, or --tools-json PATH) plus the connectors of the connectors check that the list lacks.

Studios never need this script: they fill the xlsx or CSVs, and studio.py reads them with the standard library.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio as S  # noqa: E402

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402

HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="2F4F6F")
BANNER_FONT = Font(bold=True, size=13, color="FFFFFF")
BANNER_FILL = PatternFill("solid", fgColor="B00020")
DEFAULT_TOOLS_JSON = Path(__file__).resolve().parent.parent.parent / "measure-data" / "docs" / "tools.json"
# Connectors of the connectors check (studio.CONNECTORS) that measure-data's list does not have under that name,
# with the category each one goes under. GA4 / BigQuery is covered by the list's Google Analytics and BigQuery rows.
EXTRA_TOOLS = [
    ("GameAnalytics", "Analytics"), ("AdMob", "Analytics"), ("AppLovin", "Analytics"), ("Unity Ads", "Analytics"),
    ("Firebase", "Infra & databases"), ("PlayFab", "Infra & databases"), ("Nakama", "Infra & databases"),
    ("AWS", "Infra & databases"), ("GCP", "Infra & databases"), ("Cloudflare D1", "Infra & databases"),
    ("Cloudflare Workers", "Infra & databases"),
    ("Google Play Console", "Stores"), ("App Store Connect", "Stores"), ("Steam", "Stores"),
]
COVERED_ELSEWHERE = {"GA4 / BigQuery", "Meta Ads", "Google Ads", "Cloudflare R2"}
N_PROJECT_ROWS = 40

# A fully made-up studio for the example: "Mossbell Studios" does not exist; every figure is invented.
EXAMPLE_STAFF = {  # unique, FT US, FT non-US, contractor US, contractor non-US, outsourced, avg, avg FT, avg contractor
    2011: [4, 3, 0, 1, 0, 0, 2.9, 2.4, 0.5, "Verified", "Founding year; payroll export"],
    2012: [7, 5, 0, 1, 1, 0, 5.6, 4.6, 1.0, "Verified", "Payroll export"],
    2013: [11, 7, 1, 2, 1, 0, 8.8, 6.9, 1.9, "Verified", "Payroll export and contractor invoices"],
    2014: [15, 9, 2, 2, 2, 0, 12.1, 9.4, 2.7, "Verified", "Payroll export and contractor invoices"],
    2015: [19, 10, 3, 3, 3, 0, 15.7, 11.8, 3.9, "Verified", "Payroll export and contractor invoices"],
    2016: [27, 12, 6, 3, 4, 2, 22.4, 16.1, 6.3, "Verified", "Payroll, invoices; a porting team joined in an acquisition"],
    2017: [33, 14, 8, 4, 4, 3, 27.0, 19.6, 7.4, "Verified", "Payroll, invoices; outsourced art partner listed its people in our tracker"],
    2018: [38, 15, 9, 4, 5, 5, 31.2, 21.9, 9.3, "Verified", "Payroll, invoices, tracker accounts of the art partner"],
    2019: [41, 16, 10, 4, 5, 6, 33.8, 23.5, 10.3, "Estimated", "Payroll for staff; contractor months estimated from invoice counts"],
    2020: [36, 15, 9, 3, 5, None, 30.1, 22.0, 8.1, "Estimated", "Outsourcing partner headcount not known; averages from monthly snapshots"],
    2021: [31, 14, 8, 3, 4, None, 26.4, 19.8, 6.6, "Self-reported", "From the founders' records"],
    2022: [None, None, None, None, None, None, None, None, None, "Unknown", "HR system migration; records being recovered"],
    2023: [27, 12, 7, 3, 5, 0, 23.5, 17.2, 6.3, "Verified", "HR system export"],
    2024: [25, 11, 7, 2, 5, 0, 21.8, 16.4, 5.4, "Verified", "HR system export"],
    2025: [24, 11, 6, 2, 5, 0, 20.9, 15.6, 5.3, "Verified", "HR system export"],
    2026: [23, 10, 6, 2, 5, 0, 19.1, 14.3, 4.8, "Verified", "HR system export, year to date"],
}
EXAMPLE_FACTS = {
    "studio_name": ("Mossbell Studios", "Verified", "Invented for this example"),
    "founded": (2011, "Verified", "Company registration"),
    "former_names": ("1", "Self-reported", "One former trading name"),
    "model_own_ip_pct": (50, "Estimated", "Share of staff-months per project type"),
    "model_work_for_hire_pct": (25, "Estimated", "Share of staff-months per project type"),
    "model_porting_pct": (15, "Estimated", "Share of staff-months per project type"),
    "model_outsourcing_pct": (5, "Estimated", "Share of staff-months per project type"),
    "model_publishing_pct": (0, "Verified", "Never published third-party games"),
    "model_live_ops_pct": (5, "Estimated", "Share of staff-months per project type"),
    "peak_headcount": (41, "Verified", "2019"),
    "peak_headcount_year": (2019, "Verified", ""),
    "current_headcount": (23, "Verified", "HR system"),
    "engines_used": ("Unreal 4.27 and 5.3, Unity 2019.4 to 2021.3, in-house C++ engine (2011-2018), Godot 4.2 (one jam)",
                     "Self-reported", ""),
    "history_events": ("porting team acquired in 2016; on-premise Perforce server retired for GitHub in 2019; "
                       "HR system migrated in 2022", "Self-reported", ""),
}
EXAMPLE_PROJECTS = [
    ["Game A", "own game", "Unreal 5.3", "PC, PS5, Xbox Series", "action adventure", "shipped", "2019-03", "2023-10", 24, "own", "Verified"],
    ["Game C", "client game", "Unity 2019.4", "iOS, Android", "casual puzzle", "shipped", "2016-06", "2019-02", 12, "client-owned", "Verified"],
    ["Game D", "own game", "In-house C++ engine", "PC", "strategy", "shipped", "2011-05", "2016-11", 14, "own", "Verified"],
    ["Engine E", "engine", "In-house C++ engine", "PC, mobile", "2D/3D engine", "shipped", "2011-03", "2018-12", 5, "own", "Verified"],
    ["Game F", "own game", "Unity 2021.3", "iOS, Android, Switch", "casual merge", "live", "2021-04", None, 11, "own", "Verified"],
    ["Prototype G", "prototype", "Unreal 5.3", "PC", "survival", "cancelled", "2024-03", "2025-01", 6, "own", "Verified"],
    ["Jam H", "game jam", "Godot 4.2", "PC", "arcade", "prototype", "2024-08", "2024-08", 4, "own", "Self-reported"],
    ["Tool J", "tool", "Python, Qt", "Windows", "build and asset pipeline", "live", "2014-02", None, 3, "own", "Verified"],
    ["Port K", "client game", "Unity 2020.3", "Switch", "racing", "shipped", "2020-02", "2020-11", 5, "client-owned", "Verified"],
    ["Co-dev M", "client game", "Unreal 4.27", "PC, PS5", "shooter", "shipped", "2020-06", "2022-09", 9, "unclear", "Self-reported"],
]
EXAMPLE_SYSTEMS = {
    "source_control": ("Perforce (2011-2019), GitHub + LFS (2019-)", "Inspected", "2011-2026", "Old Perforce server kept read-only"),
    "work_tracking": ("Jira, Trello (early)", "Inspected", "2014-2026", ""),
    "design_knowledge": ("Confluence, Google Docs", "Inspected", "2013-2026", "Page history kept in Confluence"),
    "builds_ci": ("Jenkins (to 2023), GitHub Actions", "Inspected", "2017-2026", "Jenkins history exported before retirement"),
    "crash_reports": ("Sentry, Unreal Crash Reporter", "Inspected", "2019-2026", ""),
    "profiling": ("Unreal Insights, Unity Profiler, PIX", "Inspected", "2018-2026", "Captures on the build server"),
    "telemetry": ("GameAnalytics, BigQuery", "Inspected", "2021-2026", ""),
    "qa_playtest": ("Spreadsheets, certification reports", "Self-reported", "2014-2026", "Cert reports for client projects"),
    "art_source": ("Photoshop, Maya, Blender, Substance, ZBrush", "Inspected", "2011-2026", ""),
    "engine_content": ("Unreal assets, Unity scenes", "Inspected", "2016-2026", ""),
    "audio": ("FMOD, WAV source", "Inspected", "2013-2026", ""),
    "narrative_localisation": ("Ink, spreadsheets", "Inspected", "2016-2026", ""),
    "production_client": ("Excel milestone schedules, contracts", "Self-reported", "2014-2024", ""),
    "communication": ("Google Workspace, Slack, Discord", "Inspected", "2011-2026", ""),
    "player_support_community": ("Discord community, store reviews", "Inspected", "2021-2026", ""),
    "liveops_backend": ("PlayFab, Firebase", "Inspected", "2021-2026", ""),
    "business_systems": ("Xero, HubSpot, HR system, IT service desk", "Inspected", "2012-2026", "Staff personal data: counts only"),
    "servers_storage": ("NAS, build server, two backup drives", "Inspected", "2011-2026", ""),
}


def tool_rows(tools_json):
    """[(tool, category)] grouped by category in measure-data's order, Stores before Other, sorted within."""
    d = json.loads(Path(tools_json).read_text(encoding="utf-8"))
    rows = {t["tool"]: t["category"] for t in d["tools"]}
    for name, cat in EXTRA_TOOLS:
        rows.setdefault(name, cat)
    have = {n.lower() for n in rows}
    for group in S.CONNECTORS.values():
        for c in group:
            assert c.lower() in have or c in COVERED_ELSEWHERE, f"connector {c} missing from the Tools tab"
    order = [c for c in d["categories"] if c != "Other"] + ["Stores", "Other"]
    order += sorted({c for c in rows.values()} - set(order))
    return sorted(rows.items(), key=lambda kv: (order.index(kv[1]), kv[0].lower())), len(d["tools"])


# Synthetic answers for the example sheet (Tool -> used, years, where, access, notes). Paths are made up.
EXAMPLE_TOOLS = {
    "Slack": ("Yes", "2015-2026", "Exports/slack-export-2026.zip", "export file ready", "Workspace admin export"),
    "Discord": ("Yes", "2018-2026", "Exports/discord-community.zip", "export file ready", "Community server"),
    "Google Workspace": ("Yes", "2011-2026", "Admin console", "admin login needed", "Mail exported with the admin tool"),
    "Jira": ("Yes", "2014-2026", "Admin console (cloud site)", "API key in local secrets file", ""),
    "Confluence": ("Yes", "2013-2026", "Admin console (cloud site)", "API key in local secrets file", "Page history kept"),
    "GitHub": ("Yes", "2019-2026", "API (organisation)", "API key in local secrets file", "Read-only token"),
    "Perforce": ("Yes", "2011-2019", "Admin console (old server, read-only)", "admin login needed", ""),
    "Jenkins": ("Yes", "2017-2023", "Exports/jenkins-history.json", "export file ready", "Exported before retirement"),
    "GameAnalytics": ("Yes", "2021-2026", "API (export to BigQuery)", "API key in local secrets file", ""),
    "BigQuery": ("Yes", "2021-2026", "API", "API key in local secrets file", "Read-only service account"),
    "PlayFab": ("Yes", "2021-2026", "Exports/players-db.sql.gz", "export file ready", ""),
    "Firebase": ("Yes", "2021-2026", "Admin console", "admin login needed", "Push notifications only"),
    "Sentry": ("Yes", "2019-2026", "API", "API key in local secrets file", ""),
    "Steam": ("Yes", "2013-2026", "Admin console (partner site)", "admin login needed", ""),
    "Google Play Console": ("Yes", "2021-2026", "Admin console", "not available", "Owner account not reachable yet"),
    "App Store Connect": ("Yes", "2021-2026", "Admin console", "not available", "Owner account not reachable yet"),
    "Xero": ("Yes", "2012-2026", "Admin console", "admin login needed", "Staff personal data: counts only"),
    "HubSpot": ("Yes", "2018-2026", "API", "API key in local secrets file", ""),
    "Trello": ("Not sure", "2012-2014", "", "", "Used early on; board owner unclear"),
    "Unity Ads": ("Not sure", "", "", "", ""),
    "Mixpanel": ("No", "", "", "", ""),
    "Amplitude": ("No", "", "", "", ""),
    "Supabase": ("No", "", "", "", ""),
    "Notion": ("No", "", "", "", ""),
    "AdMob": ("No", "", "", "", ""),
}


def header(ws, names, widths, row=1):
    ws.append(names)
    for i, w in enumerate(widths, 1):
        c = ws.cell(row=row, column=i)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[c.column_letter].width = w
    ws.freeze_panes = f"A{row + 1}"


def dropdown(ws, values, rng):
    dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
    dv.error, dv.errorTitle = "Pick a value from the list", "Not in the list"
    ws.add_data_validation(dv)
    dv.add(rng)


def build(tool_list, example=False):
    wb = Workbook()
    ws = wb.active
    ws.title = S.SHEET_NAMES["instructions"]
    ws.append(["Staff by year: instructions"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 130
    for line in S.INSTRUCTIONS:
        ws.append([line])
        ws.cell(row=ws.max_row, column=1).alignment = Alignment(wrap_text=True, vertical="top")

    ws = wb.create_sheet(S.SHEET_NAMES["staff"])
    header(ws, [h for _, h, _ in S.STAFF_COLUMNS], [8, 12, 12, 14, 16, 18, 16, 14, 14, 16, 14, 60])
    years = sorted(EXAMPLE_STAFF) if example else S.STAFF_YEARS
    for y in years:
        row = [y] + (EXAMPLE_STAFF[y] if example else [None] * (len(S.STAFF_COLUMNS) - 1))
        ws.append(row)
    last = ws.max_row
    col = chr(65 + [k for k, _, _ in S.STAFF_COLUMNS].index("label"))
    dropdown(ws, S.SHEET_LABELS, f"{col}2:{col}{last + 20}")

    ws = wb.create_sheet(S.SHEET_NAMES["facts"])
    header(ws, S.FACT_HEADERS, [48, 40, 16, 50])
    for key, field, _ in S.FACTS:
        v = EXAMPLE_FACTS.get(key) if example else None
        ws.append([field] + (list(v) if v else [None, None, None]))
    dropdown(ws, S.SHEET_LABELS, f"C2:C{ws.max_row}")

    ws = wb.create_sheet(S.SHEET_NAMES["projects"])
    header(ws, [h for _, h in S.PROJECT_COLUMNS], [16, 14, 20, 18, 18, 16, 10, 10, 10, 14, 14])
    if example:
        for r in EXAMPLE_PROJECTS:
            ws.append(r)
    n = N_PROJECT_ROWS + 1
    dropdown(ws, S.PROJECT_TYPES, f"B2:B{n}")
    dropdown(ws, S.PROJECT_STATUSES, f"F2:F{n}")
    dropdown(ws, S.SHEET_OWNERSHIP, f"J2:J{n}")
    dropdown(ws, S.SHEET_LABELS, f"K2:K{n}")

    ws = wb.create_sheet(S.SHEET_NAMES["systems"])
    header(ws, [h for _, h in S.SYSTEM_COLUMNS], [24, 30, 60, 40, 22, 12, 40])
    for key, name, examples in S.CATEGORIES:
        v = EXAMPLE_SYSTEMS.get(key) if example else None
        tools, status, years_used, notes = v if v else (None, None, None, None)
        ws.append([key, name, examples, tools, status, years_used, notes])
    dropdown(ws, S.SHEET_STATUSES, f"E2:E{ws.max_row}")

    ws = wb.create_sheet(S.SHEET_NAMES["tools"])
    ws.append([S.TOOLS_BANNER])
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(S.TOOL_COLUMNS))
    b = ws.cell(row=1, column=1)
    b.font, b.fill = BANNER_FONT, BANNER_FILL
    b.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 36
    header(ws, [h for _, h in S.TOOL_COLUMNS], [30, 20, 14, 14, 52, 30, 50], row=2)
    for name, cat in tool_list:
        v = EXAMPLE_TOOLS.get(name) if example else None
        ws.append([name, cat] + ([x or None for x in v] if v else [None] * 5))
    n = ws.max_row + 60  # room for tools the studio adds at the bottom
    dropdown(ws, S.TOOL_USED, f"C3:C{n}")
    dropdown(ws, S.TOOL_ACCESS, f"F3:F{n}")
    return wb


def write_csvs(wb, folder):
    for key, name in S.SHEET_NAMES.items():
        ws = wb[name]
        with open(folder / S.CSV_NAMES[key], "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            for row in ws.iter_rows(values_only=True):
                w.writerow(["" if v is None else v for v in row])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--example", metavar="DIR", help="write a filled synthetic sheet into DIR")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "templates"))
    ap.add_argument("--tools-json", default=str(DEFAULT_TOOLS_JSON),
                    help="measure-data's docs/tools.json (default: a measure-data clone next to this repository)")
    a = ap.parse_args()
    if not Path(a.tools_json).is_file():
        sys.exit(f"tools list not found: {a.tools_json} (clone measure-data next to this repository or pass --tools-json)")
    tools, n_master = tool_rows(a.tools_json)
    folder = Path(a.example or a.out)
    folder.mkdir(parents=True, exist_ok=True)
    wb = build(tools, example=bool(a.example))
    name = "staff-by-year-filled.xlsx" if a.example else "staff-by-year.xlsx"
    wb.save(folder / name)
    write_csvs(wb, folder)
    print(f"wrote {folder / name} and {len(S.SHEET_NAMES)} CSVs; Tools tab: {len(tools)} tools "
          f"({n_master} from measure-data, {len(tools) - n_master} connectors added)")


if __name__ == "__main__":
    main()
