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

# A fully made-up studio for the example: "Lanternfish Interactive" does not exist.
EXAMPLE_STAFF = {
    2014: [3, 3, 0, 0, 0, 0, 2.1, "Verified", "Founding year; payroll export"],
    2015: [6, 4, 0, 1, 1, 0, 4.8, "Verified", "Payroll export"],
    2016: [11, 6, 1, 2, 2, 0, 8.9, "Verified", "Payroll export and contractor invoices"],
    2017: [18, 8, 3, 2, 3, 2, 14.2, "Verified", "Payroll, invoices; outsourced art partner listed people in our tracker"],
    2018: [24, 9, 5, 3, 4, 3, 19.5, "Verified", "Payroll, invoices"],
    2019: [27, 10, 6, 3, 4, 4, 22.0, "Estimated", "Payroll for staff; contractor months estimated from invoice counts"],
    2020: [22, 9, 6, 2, 3, None, 18.4, "Estimated", "Outsourcing partner headcount not known; averages from monthly snapshots"],
    2021: [20, 9, 5, 2, 4, None, 17.1, "Self-reported", "From the founders' records"],
    2022: [None, None, None, None, None, None, None, "Unknown", "HR system migration; records being recovered"],
    2023: [17, 8, 4, 2, 3, 0, 14.6, "Verified", "HR system export"],
    2024: [15, 7, 4, 1, 3, 0, 13.0, "Verified", "HR system export"],
    2025: [14, 7, 3, 1, 3, 0, 12.2, "Verified", "HR system export"],
    2026: [12, 6, 3, 1, 2, 0, 10.4, "Verified", "HR system export, year to date"],
}
EXAMPLE_FACTS = {
    "founded": (2014, "Verified", "Company registration"),
    "former_names": ("1", "Self-reported", "One former trading name"),
    "model_own_ip_pct": (45, "Estimated", "Share of staff-months per project type"),
    "model_work_for_hire_pct": (35, "Estimated", "Share of staff-months per project type"),
    "model_porting_pct": (10, "Estimated", "Share of staff-months per project type"),
    "model_outsourcing_pct": (5, "Estimated", "Share of staff-months per project type"),
    "model_publishing_pct": (0, "Verified", "Never published third-party games"),
    "model_live_ops_pct": (5, "Estimated", "Share of staff-months per project type"),
    "peak_headcount": (27, "Verified", "2019"),
    "peak_headcount_year": (2019, "Verified", ""),
    "current_headcount": (12, "Verified", "HR system"),
    "engines_used": ("Unity 2018-2022, Unreal 4.27 and 5.3, in-house 2D engine", "Self-reported", ""),
}
EXAMPLE_PROJECTS = [
    ["Game A", "own game", "Unity 2019.4", "PC, Switch", "puzzle platformer", "shipped", "2015-02", "2018-06", 14, "own", "Verified"],
    ["Game B", "client game", "Unreal 4.27", "PC, PS5, Xbox", "action RPG", "shipped", "2018-09", "2021-11", 12, "client-owned", "Verified"],
    ["Game C", "own game", "Unity 2021.3", "iOS, Android", "casual merge", "live", "2021-03", None, 9, "own", "Self-reported"],
    ["Port D", "client game", "Unity 2020.3", "Switch", "racing", "shipped", "2020-01", "2020-10", 4, "client-owned", "Verified"],
    ["Prototype E", "prototype", "Unreal 5.3", "PC", "survival", "cancelled", "2023-04", "2024-02", 6, "own", "Verified"],
    ["Jam F", "game jam", "Godot 4.1", "PC", "arcade", "prototype", "2023-08", "2023-08", 5, "own", "Self-reported"],
    ["Tool G", "tool", "Python, Qt", "Windows", "level pipeline", "live", "2016-05", None, 2, "own", "Self-reported"],
    ["Engine H", "engine", "C++ in-house 2D", "PC, mobile", "2D engine", "shipped", "2014-06", "2019-12", 3, "unclear", "Self-reported"],
]
EXAMPLE_SYSTEMS = {
    "source_control": ("Perforce (2014-2019), GitHub + LFS (2019-)", "Inspected", "2014-2026", "Old Perforce server on a backup drive"),
    "work_tracking": ("Jira, Trello (early)", "Self-reported", "2015-2026", ""),
    "design_knowledge": ("Confluence, Google Docs", "Self-reported", "2016-2026", "Page history kept in Confluence"),
    "builds_ci": ("Jenkins, GitHub Actions", "Exists but inaccessible", "2017-2026", "Old Jenkins box powered off"),
    "crash_reports": ("Sentry, Crashlytics", "Self-reported", "2019-2026", ""),
    "profiling": ("Unreal Insights, Unity Profiler", "Self-reported", "2018-2024", ""),
    "telemetry": ("GameAnalytics, Firebase", "Self-reported", "2021-2026", ""),
    "qa_playtest": ("Spreadsheets, certification reports", "Self-reported", "2016-2025", "Cert reports for client projects"),
    "art_source": ("Photoshop, Blender, Substance", "Inspected", "2014-2026", ""),
    "engine_content": ("Unity scenes, Unreal assets", "Inspected", "2015-2026", ""),
    "audio": ("FMOD, WAV source", "Self-reported", "2016-2026", ""),
    "narrative_localisation": ("Ink, spreadsheets", "Self-reported", "2018-2026", ""),
    "production_client": ("Excel milestone schedules, contracts", "Self-reported", "2017-2024", ""),
    "communication": ("Google Workspace, Slack, Discord (internal)", "Self-reported", "2014-2026", ""),
    "player_support_community": ("Discord community, store reviews", "Self-reported", "2021-2026", ""),
    "liveops_backend": ("Firebase, PlayFab", "Self-reported", "2021-2026", ""),
    "business_systems": ("Xero", "Self-reported", "2016-2026", "Staff personal data: excluded"),
    "servers_storage": ("NAS, two backup drives", "Inspected", "2014-2026", ""),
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
    "Slack": ("Yes", "2016-2026", "Exports/slack-export-2026.zip", "export file ready", "Workspace admin export"),
    "Jira": ("Yes", "2015-2026", "Admin console (cloud site)", "API key in local secrets file", ""),
    "Confluence": ("Yes", "2016-2026", "Admin console (cloud site)", "API key in local secrets file", "Page history kept"),
    "GitHub": ("Yes", "2019-2026", "API (organisation)", "API key in local secrets file", "Read-only token"),
    "Google Workspace": ("Yes", "2014-2026", "Admin console", "admin login needed", ""),
    "Discord": ("Yes", "2018-2026", "", "OAuth login", "Internal server and community server"),
    "GameAnalytics": ("Yes", "2021-2026", "API (export)", "API key in local secrets file", ""),
    "Firebase": ("Yes", "2021-2026", "Admin console", "API key in local secrets file", "Service account file"),
    "PlayFab": ("Yes", "2021-2026", "Admin console", "admin login needed", ""),
    "Steam": ("Yes", "2016-2026", "Admin console (partner site)", "admin login needed", ""),
    "Google Play Console": ("Yes", "2021-2026", "Admin console", "not available", "Owner account not reachable yet"),
    "App Store Connect": ("Yes", "2021-2026", "Admin console", "not available", "Owner account not reachable yet"),
    "AdMob": ("Yes", "2021-2026", "Admin console", "OAuth login", ""),
    "Sentry": ("Yes", "2019-2026", "API", "API key in local secrets file", ""),
    "Xero": ("Yes", "2016-2026", "Admin console", "admin login needed", "Staff personal data: counts only"),
    "Trello": ("Not sure", "2015-2017", "", "", "Used early on; board owner unclear"),
    "Unity Ads": ("Not sure", "", "", "", ""),
    "Mixpanel": ("No", "", "", "", ""),
    "Amplitude": ("No", "", "", "", ""),
    "Supabase": ("No", "", "", "", ""),
    "Notion": ("No", "", "", "", ""),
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
    header(ws, [h for _, h, _ in S.STAFF_COLUMNS], [8, 12, 12, 14, 16, 18, 16, 14, 14, 60])
    years = sorted(EXAMPLE_STAFF) if example else S.STAFF_YEARS
    for y in years:
        row = [y] + (EXAMPLE_STAFF[y] if example else [None] * 9)
        ws.append(row)
    last = ws.max_row
    dropdown(ws, S.SHEET_LABELS, f"I2:I{last + 20}")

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
