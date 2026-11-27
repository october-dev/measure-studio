#!/usr/bin/env python3
"""measure-studio helper. Standard library only (Python 3.9+). Read-only on the studio's data.

Subcommands:
  init <out>                     create the workstream files, runbook, categories.json and connectors.json
  sheet <xlsx|csv> --out <out>   parse the filled staff sheet into <out>/staff.json and <out>/tools.json; refuses secrets
  check <out>                    every category and connector has a status, every number a label
  bundle <out>                   zip the outputs that are safe to send into studio-bundle-<date>.zip
"""
import argparse
import csv
import datetime as dt
import html
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path

SCHEMA = "october.studio/v1"
CURRENT_YEAR = dt.date.today().year

LABELS = ["verified", "estimated", "self_reported", "unknown", "not_applicable"]
STATUSES = ["inspected", "exists_inaccessible", "self_reported", "confirmed_not_used", "unknown"]
FLAGS = ["client_owned", "platform_nda", "third_party_middleware", "player_personal_data",
         "staff_personal_data", "secrets"]
OWNERSHIP = ["own", "client_owned", "unclear"]

# (key, name in the broker's section 2, typical tools)
CATEGORIES = [
    ("source_control", "Source control", "Perforce / Helix Core, Plastic SCM / Unity VCS, Git + LFS, SVN"),
    ("work_tracking", "Work tracking", "Jira, HacknPlan, Codecks, YouTrack, Trello, Asana, Monday, ShotGrid, ftrack, Hansoft"),
    ("design_knowledge", "Design & knowledge", "Confluence, Notion, Google Docs, SharePoint/Word, Miro, Milanote"),
    ("builds_ci", "Builds & CI", "Jenkins, TeamCity, Horde / UGS, Buildkite, GitHub Actions, Unity Build Automation"),
    ("crash_reports", "Crash & error reports", "Sentry, Backtrace, BugSplat, Crashlytics, Unreal Crash Reporter"),
    ("profiling", "Performance & profiling", "Unreal Insights, PIX, RenderDoc, Superluminal, Tracy, Unity Profiler"),
    ("telemetry", "Telemetry & player analytics", "GameAnalytics, Unity Analytics, PlayFab, Amplitude, Mixpanel, BigQuery"),
    ("qa_playtest", "QA & playtesting", "TestRail, Zephyr, spreadsheets, PlaytestCloud, certification reports"),
    ("art_source", "Art & animation source", "Photoshop, Maya, Blender, 3ds Max, ZBrush, Substance, Houdini"),
    ("engine_content", "Engine content", ".uasset, .umap, .unity, .prefab, .tscn"),
    ("audio", "Audio", "Wwise, FMOD, WAV source, VO scripts"),
    ("narrative_localisation", "Narrative & localisation", "Ink, Yarn, articy:draft, Crowdin, Lokalise, spreadsheets"),
    ("production_client", "Production & client management", "MS Project, Excel, SharePoint, contracts, milestone reports"),
    ("communication", "Communication", "M365/Outlook, Google Workspace, Slack, Teams, Discord, Zoom"),
    ("player_support_community", "Player support & community", "Zendesk, Helpshift, store reviews, Discord community"),
    ("liveops_backend", "Live ops & backend", "PlayFab, Nakama, Photon, AccelByte, Firebase, Supabase, custom"),
    ("business_systems", "Business systems", "BambooHR, Xero, HubSpot, Jira Service Management"),
    ("servers_storage", "Servers & local storage", "NAS, network drives, build machines, backup drives, S3/R2"),
]
CATEGORY_KEYS = [c[0] for c in CATEGORIES]

CONNECTORS = {
    "telemetry": ["Mixpanel", "Amplitude", "GA4 / BigQuery", "GameAnalytics", "Unity Analytics", "PostHog"],
    "backend": ["Supabase", "Firebase", "PlayFab", "Nakama", "AWS", "GCP", "Cloudflare R2", "Cloudflare D1",
                "Cloudflare Workers"],
    "store": ["Google Play Console", "App Store Connect", "Steam"],
    "ads": ["AdMob", "Google Ads", "Meta Ads", "AppLovin", "Unity Ads"],
}

# Staff sheet columns: (json key, header text, is a count)
STAFF_COLUMNS = [
    ("year", "Year", False),
    ("unique_people", "Unique people", True),
    ("full_time_us", "Full-time US", True),
    ("full_time_non_us", "Full-time non-US", True),
    ("contractor_us", "Contractor/part-time US", True),
    ("contractor_non_us", "Contractor/part-time non-US", True),
    ("outsourced_people", "Outsourced people (if known)", True),
    ("average_headcount", "Average headcount", True),
    ("label", "Label", False),
    ("evidence", "Evidence/notes", False),
]
SPLIT_KEYS = ["full_time_us", "full_time_non_us", "contractor_us", "contractor_non_us", "outsourced_people"]
STAFF_YEARS = list(range(2010, 2027))
SHEET_LABELS = ["Verified", "Estimated", "Self-reported", "Unknown"]

FACTS = [  # (key, field shown in the sheet, kind)
    ("founded", "Founded (year)", "year"),
    ("former_names", "Former studio names (or how many)", "text"),
    ("model_own_ip_pct", "Studio model: own IP (%)", "pct"),
    ("model_work_for_hire_pct", "Studio model: work-for-hire / co-development (%)", "pct"),
    ("model_porting_pct", "Studio model: porting (%)", "pct"),
    ("model_outsourcing_pct", "Studio model: art/QA outsourcing (%)", "pct"),
    ("model_publishing_pct", "Studio model: publishing (%)", "pct"),
    ("model_live_ops_pct", "Studio model: live ops (%)", "pct"),
    ("peak_headcount", "Peak headcount", "count"),
    ("peak_headcount_year", "Peak headcount year", "year"),
    ("current_headcount", "Current headcount", "count"),
    ("engines_used", "Engines used (and versions)", "text"),
]
FACT_HEADERS = ["Field", "Value", "Label", "Notes"]

PROJECT_COLUMNS = [
    ("project", "Project label"),
    ("type", "Type"),
    ("engine", "Engine and version"),
    ("platforms", "Platforms"),
    ("genre", "Genre"),
    ("status", "Status"),
    ("start", "Start"),
    ("end", "End"),
    ("peak_team", "Peak team"),
    ("ownership", "Ownership"),
    ("label", "Label"),
]
PROJECT_TYPES = ["own game", "client game", "prototype", "game jam", "tool", "engine"]
PROJECT_STATUSES = ["shipped", "live", "in development", "cancelled", "prototype"]
SHEET_OWNERSHIP = ["own", "client-owned", "unclear"]

SYSTEM_COLUMNS = [
    ("key", "Category key"),
    ("category", "Category"),
    ("examples", "Typical tools (examples)"),
    ("tools", "Tool(s) used"),
    ("status", "Status"),
    ("years", "Years used"),
    ("notes", "Notes"),
]
SHEET_STATUSES = ["Inspected", "Exists but inaccessible", "Self-reported", "Confirmed not used", "Unknown"]

# Tools tab: one row per tool from measure-data's master list (docs/tools.json) plus the connectors above.
TOOL_COLUMNS = [
    ("tool", "Tool"),
    ("category", "Category"),
    ("used", "We used it?"),
    ("years", "Years used"),
    ("where", "Where the data is (export file or folder path on this machine / admin console / API)"),
    ("access", "Access method"),
    ("notes", "Notes"),
]
TOOL_WHERE = TOOL_COLUMNS[4][1]
TOOL_USED = ["Yes", "No", "Not sure"]
TOOL_ACCESS = ["export file ready", "API key in local secrets file", "OAuth login", "admin login needed",
               "not available"]
TOOLS_BANNER = ("Do NOT put API keys, passwords or tokens in this sheet; it is sent back. "
                "Put them in secrets.local.env (see Instructions).")
SECRETS_FILE = "secrets.local.env"

SHEET_NAMES = {"instructions": "Instructions", "staff": "Staff by year", "facts": "Studio facts",
               "projects": "Projects", "systems": "Systems", "tools": "Tools"}
CSV_NAMES = {"instructions": "instructions.csv", "staff": "staff-by-year.csv", "facts": "studio-facts.csv",
             "projects": "projects.csv", "systems": "systems.csv", "tools": "tools.csv"}

INSTRUCTIONS = [
    "What this is: a short sheet about how many people worked at the studio each year, and what it made. It is used to size the studio's data. Counts only.",
    "Do NOT write any names, emails or personal details. Projects get a label such as 'Game A' or 'Tool 2'; no real title is needed.",
    "Sheet 'Staff by year': one row per year. Add rows above 2010 if the studio is older; leave years before the studio existed blank.",
    "Count everyone who worked that year: employees, direct contractors, freelancers, and people from outsourcing partners who worked in the studio's own tools.",
    "Unique people = how many different people worked at any point that year. Full-time US + Full-time non-US + Contractor/part-time US + Contractor/part-time non-US + Outsourced people should add up to it.",
    "Average headcount = person-days worked that year / 365. One person for six months = 1 unique person but about 0.5 average headcount.",
    "A year-end headcount is not an average. For the current year, count year to date and say so in Evidence/notes.",
    "An outsourcing company is an organisation, not a person. If you only know the company or a shared account, leave 'Outsourced people' blank (unknown). Do not guess.",
    "One person with several accounts (two logins, a work and a personal handle) counts once. Bots, client observers and publisher accounts are not staff.",
    "Blank means unknown. Write 0 only when you are sure the number is zero. Never write 0 for 'don't know'.",
    "Label every row: Verified (from payroll, HR or contracts), Estimated (say how in Evidence/notes), Self-reported (from memory), Unknown.",
    "Evidence/notes: where the numbers come from (payroll export, HR system, contracts, memory). No names.",
    "Sheet 'Studio facts': founding year, former studio names, how the work splits across the studio model (percent, adding up to about 100), peak and current headcount, engines used.",
    "Sheet 'Projects': one row per game, prototype, game jam, tool or engine, including cancelled ones and internal tools. Ownership: own, client-owned or unclear.",
    "Sheet 'Systems': one row per kind of system. Write which tools you used (current and retired), pick a status, and the years used.",
    "Sheet 'Tools': one row per tool, grouped by category. For each, pick 'We used it?' (Yes / No / Not sure), the years used, where the data is (an export file or folder on this machine, an admin console, or an API) and how it can be reached (Access method). Add any tool that is missing at the bottom. 'Not sure' is fine: the person running the assessment will ask you about it.",
    "Do NOT put API keys, passwords or tokens anywhere in this file; it is sent back, and `studio.py sheet` refuses a sheet that looks like it holds one. Put keys in a file called secrets.local.env on the machine running the assessment (copy templates/secrets.local.env.example, fill in only the tools you use, read-only keys where the tool offers them). That file stays on the machine: it is never sent and never added to the bundle.",
    "Send the filled file back as it is (xlsx, or the CSV files if you used those).",
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{8,}\d")
ABS_PATH_RE = re.compile(r"(?<![A-Za-z0-9.])(/(?:Users|home|root|mnt|Volumes)/[A-Za-z]|[A-Za-z]:\\[A-Za-z])")
NAME_RE = re.compile(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b")
NAME_OK = set("""Unreal Unity Engine Godot Game Games Studio Analytics Play Console Store Google Drive Docs Sheets
Workspace App Connect Microsoft Office Teams Build Automation Crash Reporter Insights Profiler Helix Core Service
Management Plastic Steam Epic Sony Nintendo Apple Amazon Web Services Cloud Platform Payroll Export Human
Resources System Systems Year Years Estimated Verified Unknown Self Full Time Part Contractor Average Unique
People Outsourced Notes Evidence Tool Tools Prototype Shipped Live Cancelled Jam Ads Meta Firebase Supabase
Jira Confluence Notion Slack Discord Zoom Outlook Perforce Jenkins Team City Sentry Backtrace Wwise Fmod
Blender Maya Photoshop Substance Houdini Painter Designer Mobile Console Switch Windows Mac Linux Android
Ios North South East West New York London Berlin Paris India United States Kingdom Canada""".split())

TEXT_EXT = {".md", ".json", ".txt", ".csv"}

# Secrets. SECRET_STRONG is specific enough to scan every output file with (bundle never flags hashed IDs); the sheet
# also refuses long hex or base64-like strings (find_secret_in_sheet), which a filled-in sheet has no reason to hold.
SECRET_STRONG = [
    ("an OpenAI-style 'sk-' key", re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{16,}")),
    ("a Slack 'xox' token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{8,}")),
    ("a GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("a Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("a private key block", re.compile(r"-----BEGIN [A-Z ]*(?:PRIVATE KEY|CERTIFICATE)-----")),
    ("an AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("a Stripe key", re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("a JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("a key or password assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|passwd|pwd|client[_-]?secret|access[_-]?key)\b\s*[:=]\s*['\"]?[^\s'\"]{8,}")),
]
HEX_RUN = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{32,}(?![0-9A-Za-z])")
B64_RUN = re.compile(r"[A-Za-z0-9+/_=-]{32,}")


def _random_looking(run):
    """A 32+ character run that mixes upper case, lower case and digits with few separators (not a path or name)."""
    for part in run.split("/"):
        part = part.rstrip("=")
        if len(part) < 32:
            continue
        if (any(c.isupper() for c in part) and any(c.islower() for c in part) and any(c.isdigit() for c in part)
                and sum(c in "_-" for c in part) <= 2):
            return True
    return False


def find_secret(s, patterns=SECRET_STRONG):
    """Return a description of the first secret-looking pattern in s, or None. Never returns the match itself."""
    if not isinstance(s, str) or not s:
        return None
    for what, rx in patterns:
        if rx.search(s):
            return what
    return None


def find_secret_in_sheet(s):
    """Stricter than find_secret: a filled sheet has no reason to hold long hex or base64-like strings."""
    what = find_secret(s)
    if what or not isinstance(s, str):
        return what
    if HEX_RUN.search(s):
        return "a long hex string"
    if any(_random_looking(m.group(0)) for m in B64_RUN.finditer(s)):
        return "a long base64-like string"
    return None


def die(msg, code=2):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def now_local():
    return dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z (UTC%z)")


# ---------------------------------------------------------------- init

WORKSTREAMS = [
    ("01-workforce.md", "Workforce", "Staff by year, operating history, identity merging. Inputs: the staff sheet (staff.json) and measure-code per-year authors."),
    ("02-code.md", "Source control & code", "Perforce, Git, Plastic and SVN servers including old ones. Code counted per SKILL.md section 8 with measure-code (block-E code table); Blueprint counter on Unreal projects."),
    ("03-production.md", "Tracking, design & production", "Jira, Confluence, schedules, milestones, client deliveries, traceable-work counts. measure-data."),
    ("04-pipeline.md", "Builds, crashes, telemetry, QA", "CI, crash reports, profiling, telemetry, QA and certification. measure-disk and measure-data; connectors check."),
    ("05-content.md", "Art, audio & content", "Source art, engine content, audio, narrative, localisation. measure-art."),
    ("06-comms-business.md", "Communication & business", "Email, chat, SharePoint/Drive, HR/finance (counted, flagged). measure-data."),
]


def workstream_text(title, scope, stamp):
    return f"""# {title}

- **Owner:** (agent or person)
- **Status:** not started
- **Last updated:** {stamp}
- **Scope:** {scope}

## Log (append-only, newest last)

- {stamp}: file created by `studio.py init`.

## Findings

Every number carries a label (verified / estimated / self_reported / unknown / not_applicable). Estimates state their method. Unknown is never 0. No names, raw content or credentials.

| Item | Value | Unit | Label | Method / scope |
|---|---|---|---|---|

## Inaccessible sources

## Handoffs
"""


def cmd_init(a):
    out = Path(a.out)
    stamp = now_local()
    created, kept = [], []

    def put(rel, text):
        p = out / rel
        if p.exists() and not a.force:
            kept.append(rel)
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        created.append(rel)

    for fname, title, scope in WORKSTREAMS:
        put(f"research/{fname}", workstream_text(title, scope, stamp))
    rows = "\n".join(f"| `research/{f}` | {t} | not started |" for f, t, _ in WORKSTREAMS)
    put("assessment-runbook.md", f"""# Studio data assessment: runbook

Resume from this file on later runs. Newest version first.

## Versions

| Version | Date | What changed |
|---|---|---|
| v1 | {stamp} | Workspace created by `studio.py init`. |

## Workstreams

| File | Workstream | Status |
|---|---|---|
{rows}

## Steps (from SKILL.md, October orchestration)

- [ ] Staff sheet received and parsed (`studio.py sheet`)
- [ ] measure-disk on every machine and drive
- [ ] measure-code on each repo
- [ ] measure-data on each export and connector
- [ ] measure-art on art, audio and engine content
- [ ] Connectors check done (`connectors.json`)
- [ ] Every category has a status (`categories.json`)
- [ ] `studio.py check` passes
- [ ] master-valuate combined report written
- [ ] `studio.py bundle` made

## Next inputs that would improve the numbers

Final report: `studio-data-assessment.md`.
""")
    cats = {"schema": SCHEMA, "kind": "categories", "statuses": STATUSES, "flags": FLAGS,
            "categories": {k: {"name": n, "status": None, "tools": [], "restriction_flags": [], "years": None,
                               "notes": ""} for k, n, _ in CATEGORIES}}
    if not (out / "categories.json").exists() or a.force:
        write_json(out / "categories.json", cats)
        created.append("categories.json")
    else:
        kept.append("categories.json")
    conns = {"schema": SCHEMA, "kind": "connectors", "statuses": STATUSES,
             "note": "Walk measure-data's 226-tool list first, then these. Add any other connector the studio names.",
             "connectors": {n: {"group": g, "status": None, "notes": ""} for g, ns in CONNECTORS.items() for n in ns}}
    if not (out / "connectors.json").exists() or a.force:
        write_json(out / "connectors.json", conns)
        created.append("connectors.json")
    else:
        kept.append("connectors.json")
    for r in created:
        print("created  " + r)
    for r in kept:
        print("kept     " + r + " (exists; --force overwrites)")
    print(f"workspace ready: {out}")


# ---------------------------------------------------------------- xlsx reading (stdlib)

# Regex-based reader: some Python builds ship without a working expat, and xlsx XML is regular enough.
P = r"(?:[A-Za-z_][\w.-]*:)?"  # optional namespace prefix


def _attrs(s):
    return {k.split(":")[-1]: html.unescape(v) for k, v in re.findall(r'([\w:.-]+)\s*=\s*"([^"]*)"', s)}


def _elements(xml, tag):
    """Yield (attrs, inner) for each <tag ...>inner</tag> or <tag .../>."""
    pat = re.compile(r"<" + P + tag + r"(\s[^>]*?)?(/>|>(.*?)</" + P + tag + r"\s*>)", re.S)
    for m in pat.finditer(xml):
        yield _attrs(m.group(1) or ""), (m.group(3) or "")


def _text(inner):
    return "".join(html.unescape(t) for _, t in _elements(inner, "t"))


def _col_index(ref):
    n = 0
    for ch in ref:
        if ch.isalpha():
            n = n * 26 + (ord(ch.upper()) - 64)
        else:
            break
    return n - 1


def read_xlsx(path):
    """Return {sheet name: [[cell values]]}. Strings, numbers and booleans only."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())

        def rd(n):
            return z.read(n).decode("utf-8")
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = [_text(inner) for _, inner in _elements(rd("xl/sharedStrings.xml"), "si")]
        target = {a.get("Id"): a.get("Target") for a, _ in _elements(rd("xl/_rels/workbook.xml.rels"), "Relationship")}
        sheets = {}
        for a, _ in _elements(rd("xl/workbook.xml"), "sheet"):
            t = target[a.get("id")].lstrip("/")
            t = t if t.startswith("xl/") else "xl/" + t
            rows = []
            for ra, rinner in _elements(rd(t), "row"):
                vals = {}
                for ca, cinner in _elements(rinner, "c"):
                    idx = _col_index(ca.get("r", "A"))
                    typ = ca.get("t")
                    vm = re.search(r"<" + P + r"v>(.*?)</" + P + r"v>", cinner, re.S)
                    v = html.unescape(vm.group(1)) if vm else None
                    if typ == "inlineStr":
                        val = _text(cinner)
                    elif v is None:
                        continue
                    elif typ == "s":
                        val = shared[int(v)]
                    elif typ in ("str", "e"):
                        val = v
                    elif typ == "b":
                        val = v == "1"
                    else:
                        f = float(v)
                        val = int(f) if f.is_integer() else f
                    vals[idx] = val
                rnum = int(ra.get("r", len(rows) + 1))
                while len(rows) < rnum - 1:
                    rows.append([])
                width = max(vals) + 1 if vals else 0
                rows.append([vals.get(i) for i in range(width)])
            sheets[a.get("name")] = rows
        return sheets


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [row for row in csv.reader(f)]


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def table(rows, headers, first_header):
    """Find the header row (the one whose first cell matches) and return a list of dicts keyed by header."""
    want = {norm(h): h for h in headers}
    for i, row in enumerate(rows):
        if row and norm(row[0]) == norm(first_header):
            cols = {j: want[norm(c)] for j, c in enumerate(row) if norm(c) in want}
            out = []
            for r in rows[i + 1:]:
                d = {h: None for h in headers}
                for j, h in cols.items():
                    if j < len(r):
                        v = r[j]
                        d[h] = v.strip() if isinstance(v, str) else v
                        if d[h] == "":
                            d[h] = None
                out.append(d)
            missing = [h for h in headers if h not in cols.values()]
            return out, missing
    return None, headers


UNKNOWN_WORDS = {"unknown", "?", "n/a", "na", "-", "--", "dont know", "don't know", "tbd", "unk"}


def parse_number(v):
    """Return (value, problem). Blank or 'unknown' -> None."""
    if v is None:
        return None, None
    if isinstance(v, bool):
        return None, "not a number"
    if isinstance(v, (int, float)):
        return (int(v) if float(v).is_integer() else round(float(v), 2)), None
    s = str(v).strip().replace(",", "")
    if s.lower() in UNKNOWN_WORDS:
        return None, None
    s = s.lstrip("~").strip()
    try:
        f = float(s)
    except ValueError:
        return None, "not a number"
    return (int(f) if f.is_integer() else round(f, 2)), None


def parse_label(v):
    if v is None:
        return None
    k = norm(v).replace(" ", "_")
    k = {"self_report": "self_reported", "selfreported": "self_reported", "n_a": "not_applicable",
         "na": "not_applicable", "estimate": "estimated", "verify": "verified"}.get(k, k)
    return k


def parse_status(v):
    if v is None:
        return None
    k = norm(v).replace(" ", "_")
    return {"exists_but_inaccessible": "exists_inaccessible", "inaccessible": "exists_inaccessible",
            "not_used": "confirmed_not_used", "self_report": "self_reported"}.get(k, k)


def excel_date(v):
    if isinstance(v, (int, float)) and v > 20000:  # an Excel serial date
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(v))).isoformat()
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return None if v is None else str(v)


def text_problems(where, s, errors, warnings):
    if not isinstance(s, str) or not s:
        return
    if EMAIL_RE.search(s):
        errors.append(f"{where}: contains an email address; remove it (no names or emails)")
    if any(sum(ch.isdigit() for ch in m.group(0)) >= 9 for m in PHONE_RE.finditer(s)):
        warnings.append(f"{where}: looks like it contains a phone number; remove it")
    for m in NAME_RE.finditer(s):
        a, b = m.group(0).split()
        if a not in NAME_OK and b not in NAME_OK:
            warnings.append(f"{where}: '{m.group(0)}' may be a person's name; the sheet must not contain names")
            break


def load_sheets(src):
    src = Path(src)
    if not src.exists():
        die(f"{src} not found")
    if src.suffix.lower() in (".xlsx", ".xlsm"):
        wb = read_xlsx(src)
        byname = {norm(k): v for k, v in wb.items()}
        return {key: byname.get(norm(name)) for key, name in SHEET_NAMES.items()}, "xlsx"
    if src.suffix.lower() == ".csv":
        out = {k: None for k in SHEET_NAMES}
        folder = src.parent
        for key, fname in CSV_NAMES.items():
            p = folder / fname
            if p.exists():
                out[key] = read_csv(p)
        if out["staff"] is None:  # a CSV with a different name: treat it as the staff sheet
            out["staff"] = read_csv(src)
        return out, "csv"
    die("expected an .xlsx or .csv file")


def sheet_secrets(sheets):
    """Every cell of every sheet that looks like a key, token, password or private key: [(where, what)]."""
    found = []
    for key, rows in sheets.items():
        for i, row in enumerate(rows or [], 1):
            for j, v in enumerate(row or []):
                what = find_secret_in_sheet(v) if isinstance(v, str) else None
                if what:
                    col = ""
                    n = j + 1
                    while n:
                        n, r = divmod(n - 1, 26)
                        col = chr(65 + r) + col
                    found.append((f"{SHEET_NAMES.get(key, key)}!{col}{i}", what))
    return found


def parse_tools(rows, errors, warnings):
    """The Tools tab -> tools.json rows. Paths on this machine stay local: tools.json records only the kind of
    location; the full text goes to <out>/.state/tools-local.json, which bundle never includes."""
    heads = [h for _, h in TOOL_COLUMNS]
    trows, tmiss = table(rows, heads, "Tool")
    if trows is None:
        warnings.append("Tools: header row (first column 'Tool') not found; skipped")
        return [], []
    if tmiss:
        errors.append("Tools: missing columns: " + ", ".join(tmiss))
    used_key = {"yes": "yes", "y": "yes", "no": "no", "n": "no", "not sure": "not_sure", "unsure": "not_sure",
                "dont know": "not_sure", "don t know": "not_sure", "maybe": "not_sure"}
    access_map = {norm(x): x for x in TOOL_ACCESS}
    out, local = [], []
    seen = set()
    for i, r in enumerate(trows, 1):
        name = r["Tool"]
        if name is None:
            continue
        name = str(name).strip()
        where = f"Tools '{name}'"
        if name.lower() in seen:
            warnings.append(f"{where}: listed twice")
        seen.add(name.lower())
        u = r["We used it?"]
        used = None if u is None else used_key.get(norm(u))
        if u is not None and used is None:
            errors.append(f"{where}: 'We used it?' is '{u}'; pick Yes, No or Not sure")
        acc = r["Access method"]
        access = None if acc is None else access_map.get(norm(acc))
        if acc is not None and access is None:
            errors.append(f"{where}: Access method '{acc}' is not one of: " + ", ".join(TOOL_ACCESS))
        for col in (TOOL_WHERE, "Notes"):
            if isinstance(r[col], str):
                text_problems(f"{where} {col}", r[col], errors, warnings)
        loc = r[TOOL_WHERE]
        loc = None if loc is None else str(loc)
        if loc is None:
            where_kind = None
        elif ABS_PATH_RE.search(loc) or re.search(r"(^|\s)(~/|\\\\|[A-Za-z]:[\\/])", loc):
            where_kind = "local path"
        elif re.search(r"(?i)\bapi\b", loc):
            where_kind = "api"
        elif re.search(r"(?i)admin|console|dashboard", loc):
            where_kind = "admin console"
        elif re.search(r"(?i)\.(zip|json|csv|xlsx?|tar|gz|mbox|pst|sql)\b|export|folder|drive|nas", loc):
            where_kind = "export file or folder"
        else:
            where_kind = "other"
        status = {"yes": "self_reported", "no": "confirmed_not_used"}.get(used, "unknown")
        if used == "yes" and access is None:
            warnings.append(f"{where}: used, but no Access method yet")
        if used in ("no", None) and (access or loc) and access != "not available":
            warnings.append(f"{where}: has an access method or location but 'We used it?' is not Yes")
        rec = {"tool": name, "category": r["Category"], "used": used, "status": status,
               "label": "self_reported" if used in ("yes", "no") else "unknown",
               "years": excel_date(r["Years used"]), "where_kind": where_kind, "access": access,
               "notes": r["Notes"]}
        if where_kind != "local path":
            rec["where"] = loc
        out.append(rec)
        if loc is not None:
            local.append({"tool": name, "where": loc, "access": access})
    return out, local


def cmd_sheet(a):
    sheets, fmt = load_sheets(a.src)
    errors, warnings = [], []
    leaked = sheet_secrets(sheets)
    if leaked:
        for where, what in leaked:
            print(f"REFUSED: {where} looks like {what}", file=sys.stderr)
        die(f"the sheet looks like it holds {len(leaked)} secret(s) (keys, tokens or passwords). Nothing was written. "
            f"Delete them from the sheet, put keys in {SECRETS_FILE} instead (never in the sheet, never in chat), "
            "and treat any key that was in the sheet as exposed: rotate it.", code=3)
    if sheets.get("staff") is None:
        die("no 'Staff by year' sheet found")
    headers = [h for _, h, _ in STAFF_COLUMNS]
    rows, missing = table(sheets["staff"], headers, "Year")
    if rows is None:
        die("could not find the header row (first column 'Year') in 'Staff by year'")
    if missing:
        errors.append("Staff by year: missing columns: " + ", ".join(missing))
    key_of = {h: k for k, h, _ in STAFF_COLUMNS}
    years = []
    seen = set()
    for r in rows:
        if all(v is None for v in r.values()):
            continue
        yv, prob = parse_number(r["Year"])
        if yv is None or prob or not (1950 <= yv <= CURRENT_YEAR + 1):
            errors.append(f"Staff by year: row with Year '{r['Year']}' is not a valid year")
            continue
        yv = int(yv)
        if yv in seen:
            errors.append(f"Staff by year {yv}: year appears twice")
        seen.add(yv)
        where = f"Staff by year {yv}"
        label = parse_label(r["Label"])
        evidence = r["Evidence/notes"]
        text_problems(where + " Evidence/notes", evidence if isinstance(evidence, str) else None, errors, warnings)
        rec = {"year": yv}
        nums = {}
        for k, h, is_count in STAFF_COLUMNS:
            if not is_count:
                continue
            raw = r[h]
            if isinstance(raw, str):
                text_problems(f"{where} {h}", raw, errors, warnings)
            v, p = parse_number(raw)
            if p:
                errors.append(f"{where} {h}: '{raw}' is {p}; write a number or leave it blank for unknown")
            if v is not None and v < 0:
                errors.append(f"{where} {h}: negative")
            nums[k] = v
        any_num = any(v is not None for v in nums.values())
        if label is None:
            if any_num:
                errors.append(f"{where}: numbers without a label; pick Verified, Estimated, Self-reported or Unknown")
            label = "unknown"
        elif label not in LABELS:
            errors.append(f"{where}: label '{r['Label']}' is not one of " + ", ".join(SHEET_LABELS))
        if label == "unknown":
            zeros = [k for k, v in nums.items() if v == 0]
            if zeros:
                errors.append(f"{where}: label is Unknown but {', '.join(zeros)} is 0; unknown is blank, never 0")
            if any(v not in (None, 0) for v in nums.values()):
                errors.append(f"{where}: label is Unknown but numbers are filled in; use Estimated or Self-reported")
        if label == "estimated" and not evidence:
            errors.append(f"{where}: Estimated needs a method in Evidence/notes")
        if not any_num and label in ("verified", "estimated", "self_reported"):
            warnings.append(f"{where}: labelled {label} but every number is blank")
        u = nums["unique_people"]
        parts = [nums[k] for k in SPLIT_KEYS]
        known = [p for p in parts if p is not None]
        four = [nums[k] for k in SPLIT_KEYS[:4]]
        if u is not None and known:
            s = sum(known)
            if s > u + 1e-9:
                errors.append(f"{where}: the splits add up to {s:g}, more than Unique people ({u:g})")
            elif all(p is not None for p in four) and nums["outsourced_people"] is not None and abs(s - u) > 1e-9:
                errors.append(f"{where}: the splits add up to {s:g} but Unique people is {u:g}")
            elif all(p is not None for p in four) and nums["outsourced_people"] is None and s < u:
                warnings.append(f"{where}: splits add up to {s:g} of {u:g} unique people; the rest are taken as outsourced (unknown split)")
        if u is not None and nums["average_headcount"] is not None and nums["average_headcount"] > u + 1e-9:
            errors.append(f"{where}: Average headcount ({nums['average_headcount']:g}) is more than Unique people ({u:g})")
        if u is None and all(p is not None for p in four):
            warnings.append(f"{where}: Unique people is blank although every split is filled in")
        if u == 0 and label != "verified":
            warnings.append(f"{where}: Unique people is 0; if that is not certain, leave it blank (unknown)")
        for k, v in nums.items():
            rec[k] = {"value": v, "label": label if v is not None else "unknown"}
            if label == "estimated" and v is not None:
                rec[k]["method"] = evidence
        rec["label"] = label
        rec["year_to_date"] = yv == CURRENT_YEAR
        rec["has_evidence"] = bool(evidence)
        years.append(rec)
    years.sort(key=lambda x: x["year"])
    if not years:
        errors.append("Staff by year: no rows")

    # Studio facts
    facts = {}
    if sheets.get("facts"):
        frows, fmiss = table(sheets["facts"], FACT_HEADERS, "Field")
        if frows is None:
            warnings.append("Studio facts: header row (Field, Value, Label, Notes) not found; skipped")
        else:
            by_field = {norm(f[1]): (f[0], f[2]) for f in FACTS}
            for r in frows:
                if r["Field"] is None or norm(r["Field"]) not in by_field:
                    continue
                key, kind = by_field[norm(r["Field"])]
                where = f"Studio facts '{r['Field']}'"
                text_problems(where + " Notes", r["Notes"] if isinstance(r["Notes"], str) else None, errors, warnings)
                lab = parse_label(r["Label"])
                if lab is not None and lab not in LABELS:
                    errors.append(f"{where}: label '{r['Label']}' is not valid")
                raw = r["Value"]
                if kind == "text":
                    val = None if raw is None else str(raw)
                    if isinstance(raw, str):
                        text_problems(where, raw, errors, warnings)
                else:
                    val, p = parse_number(raw)
                    if p:
                        errors.append(f"{where}: '{raw}' is {p}")
                    if kind == "pct" and val is not None and not (0 <= val <= 100):
                        errors.append(f"{where}: percent must be 0-100")
                if val is not None and lab is None:
                    errors.append(f"{where}: value without a label")
                if val is None:
                    lab = "unknown"
                elif lab == "unknown" and val in (0, "0"):
                    errors.append(f"{where}: label is Unknown but the value is 0; leave it blank")
                if lab == "estimated" and not r["Notes"]:
                    errors.append(f"{where}: Estimated needs a method in Notes")
                facts[key] = {"value": val, "label": lab}
                if lab == "estimated" and val is not None:
                    facts[key]["method"] = r["Notes"]
            pcts = [facts[k]["value"] for k, _, kind in FACTS if kind == "pct" and k in facts]
            if pcts and all(v is not None for v in pcts) and len(pcts) == 6:
                s = sum(pcts)
                if not 95 <= s <= 105:
                    errors.append(f"Studio facts: the studio model split adds up to {s:g}%, not about 100%")
            cur = facts.get("current_headcount", {}).get("value")
            peak = facts.get("peak_headcount", {}).get("value")
            if cur is not None and peak is not None and cur > peak:
                errors.append("Studio facts: current headcount is more than peak headcount")

    # Projects
    projects = []
    if sheets.get("projects"):
        heads = [h for _, h in PROJECT_COLUMNS]
        prows, pmiss = table(sheets["projects"], heads, "Project label")
        if prows is None:
            warnings.append("Projects: header row not found; skipped")
        else:
            for i, r in enumerate(prows, 1):
                if all(v is None for v in r.values()):
                    continue
                rec = {k: r[h] for k, h in PROJECT_COLUMNS}
                where = f"Projects row {i} ({rec['project'] or 'no label'})"
                for k in ("project", "engine", "platforms", "genre"):
                    if isinstance(rec[k], str):
                        text_problems(where, rec[k], errors, warnings)
                rec["start"], rec["end"] = excel_date(rec["start"]), excel_date(rec["end"])
                if rec["project"] is not None:
                    rec["project"] = str(rec["project"])
                own = norm(rec["ownership"]).replace(" ", "_") if rec["ownership"] else None
                if own is None:
                    errors.append(f"{where}: ownership missing (own, client-owned or unclear)")
                elif own not in OWNERSHIP:
                    errors.append(f"{where}: ownership '{rec['ownership']}' is not own, client-owned or unclear")
                rec["ownership"] = own
                rec["restriction_flags"] = ["client_owned"] if own == "client_owned" else []
                pt, p = parse_number(rec["peak_team"])
                if p:
                    errors.append(f"{where}: Peak team '{rec['peak_team']}' is {p}")
                lab = parse_label(rec["label"])
                if lab is not None and lab not in LABELS:
                    errors.append(f"{where}: label '{rec['label']}' is not valid")
                if pt is not None and lab is None:
                    errors.append(f"{where}: Peak team without a label")
                if lab == "unknown" and pt == 0:
                    errors.append(f"{where}: label is Unknown but Peak team is 0; leave it blank")
                rec["peak_team"] = {"value": pt, "label": (lab or "unknown") if pt is not None else "unknown"}
                rec["label"] = lab or "unknown"
                projects.append(rec)

    # Systems
    systems = {}
    if sheets.get("systems"):
        heads = [h for _, h in SYSTEM_COLUMNS]
        srows, smiss = table(sheets["systems"], heads, "Category key")
        if srows is None:
            warnings.append("Systems: header row not found; skipped")
        else:
            for r in srows:
                k = r["Category key"]
                if k is None:
                    continue
                k = str(k).strip()
                if k not in CATEGORY_KEYS:
                    errors.append(f"Systems: unknown category key '{k}'")
                    continue
                st = parse_status(r["Status"])
                if st is not None and st not in STATUSES:
                    errors.append(f"Systems {k}: status '{r['Status']}' is not valid")
                for col in ("Tool(s) used", "Notes"):
                    if isinstance(r[col], str):
                        text_problems(f"Systems {k} {col}", r[col], errors, warnings)
                systems[k] = {"status": st, "tools": r["Tool(s) used"], "years": excel_date(r["Years used"]),
                              "notes": r["Notes"]}
            for k in CATEGORY_KEYS:
                if k not in systems:
                    errors.append(f"Systems: category '{k}' row is missing; never delete a row")
                elif systems[k]["status"] is None:
                    warnings.append(f"Systems {k}: no status yet (it will count as missing in `check`)")

    # Tools
    tools, tools_local = [], []
    if sheets.get("tools"):
        tools, tools_local = parse_tools(sheets["tools"], errors, warnings)

    totals = {}
    labelled = [y for y in years if y["unique_people"]["value"] is not None]
    if labelled:
        peak = max(labelled, key=lambda y: y["unique_people"]["value"])
        totals = {"years_with_counts": len(labelled), "first_year": labelled[0]["year"],
                  "last_year": labelled[-1]["year"],
                  "peak_unique_people": dict(peak["unique_people"], year=peak["year"])}
    doc = {"schema": SCHEMA, "kind": "staff", "source_format": fmt, "generated": dt.date.today().isoformat(),
           "years": years, "totals": totals, "studio_facts": facts, "projects": projects, "systems": systems,
           "validation": {"ok": not errors, "errors": errors, "warnings": warnings}}
    out = Path(a.out)
    write_json(out / "staff.json", doc)
    print(f"wrote {out / 'staff.json'}: {len(years)} years, {len(projects)} projects, {len(systems)} systems")
    if tools:
        count = {k: sum(1 for x in tools if x["used"] == k) for k in ("yes", "no", "not_sure", None)}
        write_json(out / "tools.json", {
            "schema": SCHEMA, "kind": "tools", "source_format": fmt, "generated": dt.date.today().isoformat(),
            "summary": {"rows": len(tools), "used": count["yes"], "not_used": count["no"],
                        "not_sure": count["not_sure"], "blank": count[None]},
            "not_sure": [x["tool"] for x in tools if x["used"] == "not_sure"],
            "used_without_access": [x["tool"] for x in tools if x["used"] == "yes" and not x["access"]],
            "tools": tools})
        write_json(out / ".state" / "tools-local.json", {"note": "local only; never bundled", "tools": tools_local})
        print(f"wrote {out / 'tools.json'}: {len(tools)} tools, used {count['yes']}, not sure {count['not_sure']}, "
              f"blank {count[None]}")
    for w in warnings:
        print("warning: " + w)
    for e in errors:
        print("ERROR: " + e)
    if errors:
        print(f"{len(errors)} error(s): fix them in the sheet with the studio and run `sheet` again")
        sys.exit(1)
    print("sheet OK")


# ---------------------------------------------------------------- check

def walk_numbers(obj, path, problems, skip_keys=("validation",)):
    """Find labelled-number dicts {value, label} and check them."""
    if isinstance(obj, dict):
        if "value" in obj and ("label" in obj or isinstance(obj.get("value"), (int, float)) or obj.get("value") is None):
            v, lab = obj.get("value"), obj.get("label")
            if isinstance(v, bool):
                pass
            elif isinstance(v, (int, float)) or v is None:
                if lab is None:
                    if isinstance(v, (int, float)):
                        problems.append(f"{path}: number {v} has no label")
                elif lab not in LABELS:
                    problems.append(f"{path}: label '{lab}' is not one of {', '.join(LABELS)}")
                elif lab == "unknown" and v == 0:
                    problems.append(f"{path}: 0 with label unknown; write null")
                elif lab == "estimated" and v is not None and not obj.get("method"):
                    problems.append(f"{path}: estimated without a method")
                elif v is None and lab not in ("unknown", "not_applicable"):
                    problems.append(f"{path}: null value labelled {lab}; use unknown")
        if isinstance(obj.get("labels"), dict):
            for k, lab in obj["labels"].items():
                lab = lab.get("label") if isinstance(lab, dict) else lab
                if lab not in LABELS:
                    problems.append(f"{path}.labels.{k}: label '{lab}' is not valid")
                elif lab == "unknown" and obj.get(k) == 0:
                    problems.append(f"{path}.{k}: 0 with label unknown; write null")
        for k, v in obj.items():
            if k in skip_keys:
                continue
            walk_numbers(v, f"{path}.{k}" if path else k, problems)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            walk_numbers(v, f"{path}[{i}]", problems)


def counts_in(obj):
    if isinstance(obj, bool):
        return []
    if isinstance(obj, (int, float)):
        return [obj]
    if isinstance(obj, dict):
        return [x for v in obj.values() for x in counts_in(v)]
    if isinstance(obj, list):
        return [x for v in obj for x in counts_in(v)]
    return []


def output_files(out):
    for root, dirs, files in os.walk(out):
        dirs[:] = sorted(d for d in dirs if d != ".state" and not d.startswith(".") and d not in ("raw", "__pycache__"))
        for f in sorted(files):
            yield Path(root) / f


def cmd_check(a):
    out = Path(a.out)
    if not out.is_dir():
        die(f"{out} is not a folder")
    errors, warnings = [], []
    staff = None
    if (out / "staff.json").exists():
        staff = json.loads((out / "staff.json").read_text(encoding="utf-8"))
        if not staff.get("validation", {}).get("ok", True):
            errors.append("staff.json: the staff sheet has validation errors; fix the sheet and re-run `sheet`")
    else:
        warnings.append("staff.json missing: run `studio.py sheet` on the filled staff sheet")
    sheet_sys = (staff or {}).get("systems") or {}

    # categories
    cpath = out / "categories.json"
    cats = json.loads(cpath.read_text(encoding="utf-8")).get("categories", {}) if cpath.exists() else {}
    if not cpath.exists():
        errors.append("categories.json missing: run `studio.py init`")
    status_count = {s: 0 for s in STATUSES}
    for k in CATEGORY_KEYS:
        c = cats.get(k)
        st = (c or {}).get("status") or (sheet_sys.get(k) or {}).get("status")
        if c is None and cpath.exists():
            errors.append(f"categories.json: category '{k}' was removed; every category keeps a row")
        if st is None:
            errors.append(f"category {k}: no status (one of {', '.join(STATUSES)})")
            continue
        if st not in STATUSES:
            errors.append(f"category {k}: status '{st}' is not valid")
            continue
        status_count[st] += 1
        for fl in (c or {}).get("restriction_flags", []) or []:
            if fl not in FLAGS:
                errors.append(f"category {k}: restriction flag '{fl}' is not one of {', '.join(FLAGS)}")
        if st in ("unknown", "exists_inaccessible", "confirmed_not_used"):
            zs = [x for x in counts_in({kk: vv for kk, vv in (c or {}).items() if kk not in ("years",)}) if x == 0]
            if zs:
                errors.append(f"category {k}: status {st} but it holds a 0; a count you could not measure is null with label unknown")
    for k in cats:
        if k not in CATEGORY_KEYS:
            warnings.append(f"categories.json: extra key '{k}' (not in the standard list)")

    # connectors
    npath = out / "connectors.json"
    if not npath.exists():
        errors.append("connectors.json missing: run `studio.py init`")
    else:
        conns = json.loads(npath.read_text(encoding="utf-8")).get("connectors", {})
        for g, ns in CONNECTORS.items():
            for n in ns:
                if n not in conns:
                    errors.append(f"connectors.json: '{n}' was removed; every connector keeps a row")
        for n, c in conns.items():
            st = (c or {}).get("status")
            if st is None:
                errors.append(f"connector {n}: no status")
            elif st not in STATUSES:
                errors.append(f"connector {n}: status '{st}' is not valid")

    # labels in every JSON output
    nfiles = 0
    for p in output_files(out):
        if p.suffix != ".json" or p.name in ("categories.json", "connectors.json"):
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            warnings.append(f"{p.relative_to(out)}: not valid JSON; skipped")
            continue
        nfiles += 1
        probs = []
        walk_numbers(doc, "", probs)
        errors.extend(f"{p.relative_to(out)}: {x}" for x in probs)
    for p in output_files(out):
        if p.suffix == ".md":
            txt = p.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"^\|.*\|\s*$", txt, re.M):
                cells = [c.strip().lower() for c in m.group(0).strip("|").split("|")]
                if "unknown" in cells and "0" in cells:
                    warnings.append(f"{p.relative_to(out)}: a table row has both 0 and 'unknown'; check the 0 is a real zero")
                    break

    if staff:
        for y in staff.get("years", []):
            if y.get("label") == "unknown" and any(isinstance(v, dict) and v.get("value") == 0 for v in y.values()):
                errors.append(f"staff.json {y['year']}: 0 under label unknown")
        for pr in staff.get("projects", []):
            if pr.get("ownership") not in OWNERSHIP:
                errors.append(f"staff.json project {pr.get('project')}: no ownership flag")

    print(f"categories: " + ", ".join(f"{s} {n}" for s, n in status_count.items()))
    print(f"labelled JSON files checked: {nfiles}")
    for w in warnings:
        print("warning: " + w)
    for e in errors:
        print("ERROR: " + e)
    if errors:
        print(f"check FAILED: {len(errors)} problem(s)")
        sys.exit(1)
    print("check OK")


# ---------------------------------------------------------------- bundle

SAFE_CSV = set(CSV_NAMES.values())


def bundle_candidates(out):
    picked, skipped = [], []
    for p in output_files(out):
        rel = p.relative_to(out)
        parts = set(rel.parts)
        if any(x in parts for x in ("raw", "data-raw", "exports")):
            skipped.append((rel, "raw data folder"))
            continue
        if p.name.startswith("studio-bundle-") and p.suffix == ".zip":
            continue
        if p.name == SECRETS_FILE or p.name.endswith((".env", ".env.example")) or p.name.startswith(".env"):
            skipped.append((rel, "secrets file: never sent"))
            continue
        if p.suffix not in TEXT_EXT:
            skipped.append((rel, "not a manifest or report"))
            continue
        if p.suffix == ".csv" and p.name not in SAFE_CSV and p.name != "pricing_worksheet.csv":
            skipped.append((rel, "CSV that is not the staff sheet or a worksheet"))
            continue
        if p.suffix == ".txt" and p.name != "dream.txt":
            skipped.append((rel, "text file"))
            continue
        if p.stat().st_size > 20 * 1024 * 1024:
            skipped.append((rel, "larger than 20 MB"))
            continue
        picked.append(rel)
    return picked, skipped


def cmd_bundle(a):
    out = Path(a.out)
    if not out.is_dir():
        die(f"{out} is not a folder")
    picked, skipped = bundle_candidates(out)
    leaks, secrets = [], []
    for rel in picked:
        txt = (out / rel).read_text(encoding="utf-8", errors="replace")
        if EMAIL_RE.search(txt):
            leaks.append(f"{rel}: contains an email address")
        if ABS_PATH_RE.search(txt):
            leaks.append(f"{rel}: contains an absolute path")
        what = find_secret(txt)
        if what:
            secrets.append(f"{rel}: looks like it contains {what}")
    if secrets:  # never overridable
        for x in secrets:
            print("REFUSED: " + x)
        print("bundle not written: remove the secret from the file (keys belong only in "
              f"{SECRETS_FILE}, which is never bundled) and rotate it if it was shared")
        sys.exit(1)
    if leaks and not a.allow_leaks:
        for x in leaks:
            print("REFUSED: " + x)
        print("bundle not written: remove these from the files (or pass --allow-leaks after checking them by hand)")
        sys.exit(1)
    date = a.date or dt.date.today().isoformat()
    zpath = out / f"studio-bundle-{date}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in picked:
            z.write(out / rel, rel.as_posix())
    print(f"wrote {zpath}  ({len(picked)} files)")
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            print(f"  {info.file_size:>10}  {info.filename}")
    if skipped:
        print(f"left out {len(skipped)} file(s):")
        for rel, why in skipped:
            print(f"  - {rel}  ({why})")
    print("send this zip plus the filled staff sheet")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="create workstream files, runbook, categories.json, connectors.json")
    p.add_argument("out")
    p.add_argument("--force", action="store_true", help="overwrite existing files")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("sheet", help="parse the filled staff sheet into staff.json")
    p.add_argument("src", help="filled staff-by-year.xlsx, or staff-by-year.csv (sibling CSVs are read too)")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("check", help="statuses, labels and zeros that should be unknown")
    p.add_argument("out")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("bundle", help="zip the outputs that are safe to send")
    p.add_argument("out")
    p.add_argument("--date", help="date in the zip name (default today)")
    p.add_argument("--allow-leaks", action="store_true",
                   help="write the zip even if emails or paths were found (never overrides a secret)")
    p.set_defaults(fn=cmd_bundle)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
