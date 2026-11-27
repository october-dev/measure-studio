#!/usr/bin/env python3
"""measure-studio helper. Standard library only (Python 3.9+). Read-only on the studio's data.

Subcommands:
  init <out>                     create the workstream files, runbook, categories.json and connectors.json
  sheet <xlsx|csv> --out <out>   parse the filled staff sheet into <out>/staff.json and <out>/tools.json; refuses secrets
  check <out>                    every category and connector has a status, every number a label
  summary <out>                  write studio-summary.md: per-studio totals from the measure.json files and the sheet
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
- [ ] `studio.py summary` written (`studio-summary.md`)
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


# ---------------------------------------------------------------- summary

LABEL_RANK = {"verified": 0, "self_reported": 1, "estimated": 2}
LABEL_MARK = {"verified": "", "self_reported": " (self)", "estimated": " (est.)"}
EMAIL_KINDS = {"mbox"}
CHAT_KINDS = {"slack", "discord"}
TICKET_KINDS = {"jira", "clickup", "tickets"}
DOC_KINDS = {"notion"}
DB_KINDS = {"sql", "bigquery"}
FILE_KINDS = {"files"}


class Fig:
    """A labelled number for the summary: value (or None), label, optional note."""

    def __init__(self, value, label, note=None):
        if value is None and label not in ("unknown", "not_applicable"):
            label = "unknown"
        self.value, self.label, self.note = value, label, note


def _lab(x):
    return x.get("label") if isinstance(x, dict) else x


def _dig(d, path):
    for k in path.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _default_label(doc):
    """Label for a figure the sibling did not label itself: verified for a full run, estimated for a sampled one."""
    return "estimated" if doc.get("estimate") or doc.get("mode") == "simple" else "verified"


def labelled(doc, *paths, label_keys=()):
    """First present field among paths, as a Fig. Handles {value, label} dicts and flat fields with a `labels` map."""
    labels = doc.get("labels") if isinstance(doc.get("labels"), dict) else {}
    for p in paths:
        v = _dig(doc, p)
        if isinstance(v, dict) and "value" in v:
            return Fig(v.get("value"), v.get("label") or ("unknown" if v.get("value") is None else _default_label(doc)))
        if v is None or isinstance(v, (dict, list, bool)):
            continue
        lab = None
        for k in (p,) + tuple(label_keys):
            if k in labels:
                lab = _lab(labels[k])
                break
        return Fig(v, lab or _default_label(doc))
    for k in label_keys:
        if _lab(labels.get(k)) in ("not_applicable", "unknown"):
            return Fig(None, _lab(labels[k]))
    return Fig(None, "unknown")


def combine(figs, how="sum"):
    """Sum (or max) labelled figures. Unknown parts make the total a lower bound, labelled estimated."""
    known = [f for f in figs if f.value is not None]
    if not figs or all(f.label == "not_applicable" for f in figs):
        return Fig(None, "not_applicable")
    if not known:
        return Fig(None, "unknown")
    val = sum(f.value for f in known) if how == "sum" else max(f.value for f in known)
    lab = max((f.label for f in known), key=lambda x: LABEL_RANK.get(x, 2))
    missing = sum(1 for f in figs if f.value is None and f.label != "not_applicable")
    note = None
    if missing:
        lab = "estimated"
        note = f"lower bound: {missing} of {len(figs)} unknown"
    return Fig(val, lab, note)


class Labels:
    def __init__(self):
        self.count = {k: 0 for k in LABELS}

    def fmt(self, f, unit="", pct=False):
        if not isinstance(f, Fig):
            f = Fig(f, "verified")
        self.count[f.label if f.label in self.count else "unknown"] += 1
        if f.value is None:
            return "n/a" if f.label == "not_applicable" else "unknown"
        v = f.value
        if pct:
            s = f"{v * 100:.1f}%" if v <= 1 else f"{v:.1f}%"
        elif unit == "bytes":
            s = human_bytes(v)
        elif isinstance(v, float) and not v.is_integer():
            s = f"{v:,.1f}"
        else:
            s = f"{int(v):,}"
        s += LABEL_MARK.get(f.label, "")
        if f.note:
            s += f" ({f.note})"
        return s


def human_bytes(n):
    for unit, size in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= size:
            return f"{n / size:,.1f} {unit}"
    return f"{int(n)} B"


def _date(s):
    if not isinstance(s, str):
        return None
    m = re.match(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", s)
    if not m:
        return None
    return dt.date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1))


def load_measures(out):
    """Every measure.json under <out> (never .state or raw folders), grouped by kind, with its folder label."""
    found = {"code": [], "data": [], "art": [], "disk": []}
    for p in output_files(out):
        if p.name != "measure.json":
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        kind = doc.get("kind")
        if kind in found:
            found[kind].append((p.parent.relative_to(out).as_posix(), doc))
    return found


def merged_people(codes):
    """Merge hashed people across repos (union on shared tokens). Returns (total, by_year) or None if any repo lacks them."""
    if not codes or any(not isinstance(_dig(d, "people.persons"), list) for _, d in codes):
        return None
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    persons = []
    for _, d in codes:
        for pr in d["people"]["persons"]:
            toks = [t for t in ([pr.get("key")] + list(pr.get("tokens") or [])) if t]
            if not toks:
                continue
            for t in toks[1:]:
                parent[find(t)] = find(toks[0])
            persons.append((toks[0], pr.get("months") or []))
    groups = {}
    for tok, months in persons:
        groups.setdefault(find(tok), set()).update(m[:4] for m in months if isinstance(m, str))
    by_year = {}
    for years in groups.values():
        for y in years:
            by_year[y] = by_year.get(y, 0) + 1
    return len(groups), by_year


def code_row(label, d):
    """One block-E row for a repo, from measure-code's code_table or the labelled-number shape."""
    ct = "code_table."
    lk = {"own_loc": ("own_code.own_loc",), "commits": ("git.commits",), "contributors": ("people.merged_people",),
          "blueprints": ("engine_content.blueprints",), "blueprint_nodes": ("engine_content.blueprint_nodes",),
          "pct_merged": ("code_table.pct_merged",), "prs": ("code_table.prs_total",),
          "test_files": ("tests.test_files",), "assets_own": ("own_code.assets_own",)}
    r = {"label": label}
    r["type"] = d.get("type") or _dig(d, ct + "type")
    r["engine"] = d.get("engine") or _dig(d, ct + "engine")
    r["vcs"] = d.get("vcs") or _dig(d, ct + "vcs")
    r["primary_language"] = d.get("primary_language") or _dig(d, ct + "primary_language")
    r["own_loc"] = labelled(d, "own_loc", ct + "own_loc", "own_code.own_loc", label_keys=lk["own_loc"])
    r["blueprints"] = labelled(d, "blueprints", ct + "blueprints", "engine_content.blueprints", label_keys=lk["blueprints"])
    r["blueprint_nodes"] = labelled(d, "blueprint_nodes", ct + "blueprint_nodes", "engine_content.blueprint_nodes",
                                    label_keys=lk["blueprint_nodes"])
    r["commits"] = labelled(d, "commits", ct + "commits", "git.commits", label_keys=lk["commits"])
    r["contributors"] = labelled(d, "contributors", ct + "contributors_people", "people.merged_people",
                                 label_keys=lk["contributors"])
    r["prs"] = labelled(d, "prs", ct + "prs_total", ct + "prs_merged", label_keys=lk["prs"])
    r["pct_merged"] = labelled(d, "pct_merged", ct + "pct_merged", label_keys=lk["pct_merged"])
    r["source_files"] = labelled(d, "source_files", ct + "source_files", "tree.source_files")
    r["test_files"] = labelled(d, "test_files", ct + "test_files", "tests.test_files", label_keys=lk["test_files"])
    r["first"] = d.get("first_commit") or _dig(d, ct + "first_commit") or _dig(d, "git.first_commit")
    r["last"] = d.get("last_commit") or _dig(d, ct + "last_commit") or _dig(d, "git.last_commit")
    r["assets_own"] = labelled(d, "assets_own", ct + "assets_own", label_keys=lk["assets_own"])
    r["assets_excluded"] = labelled(d, "assets_excluded", ct + "assets_excluded")
    c25, cgp = _dig(d, "cutoffs.pre_2025"), _dig(d, "cutoffs.pre_chatgpt")
    r["pre_2025"] = (Fig(c25.get("count"), c25.get("label") or _default_label(d)) if isinstance(c25, dict)
                     else labelled(d, "pre_2025_commits", "git.pre_cutoff_commits", label_keys=("git.pre_cutoff_commits",)))
    r["pre_chatgpt"] = (Fig(cgp.get("count"), cgp.get("label") or _default_label(d)) if isinstance(cgp, dict)
                        else labelled(d, "pre_chatgpt_commits", "git.pre_chatgpt_commits",
                                      label_keys=("git.pre_chatgpt_commits",)))
    r["by_year"] = {y: v.get("unique_people") for y, v in (_dig(d, "people.by_year") or {}).items()
                    if isinstance(v, dict)}
    return r


def data_sources(datas):
    out = []
    for folder, d in datas:
        for s in d.get("sources") or ([d] if d.get("source") else []):
            out.append(s)
    return out


def src_fig(s, key):
    """A count from a measure-data source, labelled with the source's primary_count label (or the run's)."""
    v = (s.get("counts") or {}).get(key)
    if key == s.get("primary_unit") and v is None:
        v = s.get("primary_count")
    lab = _lab((s.get("labels") or {}).get("primary_count")) or _default_label(s)
    return Fig(v, lab)


def cmd_summary(a):
    out = Path(a.out)
    if not out.is_dir():
        die(f"{out} is not a folder")

    def load(name):
        p = out / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    staff, tools, cats, conns = load("staff.json"), load("tools.json"), load("categories.json"), load("connectors.json")
    m = load_measures(out)
    codes = sorted(m["code"], key=lambda x: x[0])
    srcs = data_sources(m["data"])
    L = Labels()
    md = []
    add = md.append

    add("# Studio summary")
    add("")
    add("Written by `studio.py summary` from the measure.json files, `staff.json`, `tools.json`, `categories.json` and "
        "`connectors.json` in this folder. One studio, counts only: no names, no money figures. Every number carries "
        "a label: plain = verified, (est.) = estimated, (self) = self-reported; `unknown` and `n/a` are written out, "
        "never as 0. Repos appear under their folder labels only.")
    add("")
    add("Measured here: " + ", ".join(f"{len(m[k])} {k} result{'s' if len(m[k]) != 1 else ''}"
                                      for k in ("code", "data", "art", "disk")) + ".")
    add("")

    # ---- 1. headline totals
    rows = [code_row(lbl, d) for lbl, d in codes]
    commits = combine([r["commits"] for r in rows])
    pre25 = combine([r["pre_2025"] for r in rows])
    pregpt = combine([r["pre_chatgpt"] for r in rows])
    own = combine([r["own_loc"] for r in rows])
    bps = combine([r["blueprints"] for r in rows])
    bpn = combine([r["blueprint_nodes"] for r in rows])
    mp = merged_people(codes)
    if mp:
        contrib = Fig(mp[0], "estimated", None)
        contrib_how = "people merged across repos on hashed identities"
    else:
        contrib = combine([r["contributors"] for r in rows], how="max")
        contrib_how = "per-repo maximum (people could not be merged across repos)" if len(rows) > 1 else "one repo"
    spans = []  # (first, last, label, what)
    for r in rows:
        if _date(r["first"]) and _date(r["last"]):
            spans.append((_date(r["first"]), _date(r["last"]), r["commits"].label if r["commits"].value is not None
                          else "estimated", "code"))
    for s in srcs:
        sp = s.get("span") or {}
        if _date(sp.get("first")) and _date(sp.get("last")):
            spans.append((_date(sp["first"]), _date(sp["last"]),
                          _lab((s.get("labels") or {}).get("span")) or _default_label(s), "data"))
    for _, d in m["art"]:
        sp = d.get("span") or {}
        if _date(sp.get("first")) and _date(sp.get("last")):
            spans.append((_date(sp["first"]), _date(sp["last"]), "estimated", "art"))
    add("## 1. Headline totals")
    add("")
    add("| Item | Value | Notes |")
    add("|---|---|---|")
    add(f"| Repos | {L.fmt(Fig(len(rows), 'verified'))} | code results in this folder |")
    add(f"| Commits | {L.fmt(commits)} | summed across repos; repos that share history are not de-duplicated here |")
    add(f"| Commits before 2025-01-01 | {L.fmt(pre25)} | |")
    add(f"| Commits before 2022-11-30 (pre-ChatGPT) | {L.fmt(pregpt)} | |")
    add(f"| Own lines of code | {L.fmt(own)} | SKILL.md section 8 rules |")
    add(f"| Blueprints / Blueprint nodes | {L.fmt(bps)} / {L.fmt(bpn)} | Unreal projects only |")
    add(f"| Contributors (people) | {L.fmt(contrib)} | {contrib_how} |")
    if spans:
        first = min(spans, key=lambda x: x[0])
        last = max(spans, key=lambda x: x[1])
        yrs = round((last[1] - first[0]).days / 365.25, 1)
        lab = max((first[2], last[2]), key=lambda x: LABEL_RANK.get(x, 2))
        add(f"| Years of operation | {L.fmt(Fig(yrs, lab))} | {first[0].isoformat()} ({first[3]}) to "
            f"{last[1].isoformat()} ({last[3]}): first dataset start to last dataset end; disk file dates are left out |")
    else:
        add(f"| Years of operation | {L.fmt(Fig(None, 'unknown'))} | no dated dataset measured yet |")
    founded = ((staff or {}).get("studio_facts") or {}).get("founded")
    if founded:
        add(f"| Founded (staff sheet) | {founded.get('value') if founded.get('value') is not None else 'unknown'}"
            f"{LABEL_MARK.get(founded.get('label'), '')} | year, from the Studio facts sheet |")
    add(f"| Installs / users | {L.fmt(Fig(None, 'unknown'))} / {L.fmt(Fig(None, 'unknown'))} | separate units; "
        "not measured by these skills (store consoles and telemetry, if exported) |")
    add("")

    # ---- 2. communications
    add("## 2. Communications")
    add("")
    email = [s for s in srcs if s.get("source") in EMAIL_KINDS]
    chat = [s for s in srcs if s.get("source") in CHAT_KINDS]
    if email or chat:
        add("| System type | Sources | Containers | Messages | People (hashed, distinct per source) |")
        add("|---|---|---|---|---|")
        if email:
            add(f"| Email | {len(email)} | {L.fmt(combine([src_fig(s, 'mailboxes') for s in email]))} mailboxes | "
                f"{L.fmt(combine([src_fig(s, 'messages') for s in email]))} | "
                f"{L.fmt(combine([Fig(_dig(s, 'people.distinct'), _default_label(s)) for s in email], how='max'))} (max) |")
        if chat:
            add(f"| Chat | {len(chat)} | "
                f"{L.fmt(combine([src_fig(s, 'conversations') if (s.get('counts') or {}).get('conversations') is not None else src_fig(s, 'channels') for s in chat]))} channels | "
                f"{L.fmt(combine([src_fig(s, 'messages') for s in chat]))} | "
                f"{L.fmt(combine([Fig(_dig(s, 'people.distinct'), _default_label(s)) for s in chat], how='max'))} (max) |")
        add("| Meetings | - | unknown | unknown | unknown |")
    else:
        add("No email or chat export measured (measure-data). Status: see section 9.")
    add("")

    # ---- 3. files
    add("## 3. Files")
    add("")
    drives = [s for s in srcs if s.get("source") in FILE_KINDS]
    disks = sorted(m["disk"], key=lambda x: x[0])
    if drives or disks:
        add("| Where | Label | Files | Size |")
        add("|---|---|---|---|")
        for s in drives:
            add(f"| Shared drive or folder export | {s.get('label')} | {L.fmt(src_fig(s, 'files'))} | "
                f"{L.fmt(src_fig(s, 'bytes'), unit='bytes')} |")
        for folder, d in disks:
            add(f"| Machine or drive | {folder} | {L.fmt(labelled(d, 'totals.files_scanned'))} | "
                f"{L.fmt(labelled(d, 'totals.bytes_scanned', label_keys=('totals.bytes_scanned',)), unit='bytes')} |")
        types = {}
        for s in drives:
            for fam, v in (s.get("by_family") or {}).items():
                t = types.setdefault(fam, [0, 0])
                t[0] += v.get("files") or 0
                t[1] += v.get("bytes") or 0
        for _, d in disks:
            for key, v in (d.get("categories") or {}).items():
                if isinstance(v, dict) and (v.get("files") or 0) > 0:
                    t = types.setdefault(v.get("label") or key, [0, 0])
                    t[0] += v.get("files") or 0
                    t[1] += v.get("bytes") or 0
        if types:
            add("")
            add("By type (drives and disks together; a file on both is counted twice):")
            add("")
            add("| Type | Files | Size |")
            add("|---|---|---|")
            for k, (n, b) in sorted(types.items(), key=lambda x: -x[1][1]):
                add(f"| {k} | {L.fmt(Fig(n, 'verified'))} | {L.fmt(Fig(b, 'verified'), unit='bytes')} |")
    else:
        add("No drive export or disk scan measured (measure-data `files`, measure-disk).")
    add("")

    # ---- 4. code table
    add("## 4. Code repos (block E)")
    add("")
    if rows:
        add("| Repo | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits "
            "| Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Pre-2025 share "
            "| Assets own / excluded |")
        add("|" + "---|" * 17)
        for r in rows:
            share = (Fig(r["pre_2025"].value / r["commits"].value, r["pre_2025"].label)
                     if r["pre_2025"].value is not None and r["commits"].value else Fig(None, "unknown"))
            add(f"| {r['label'].split('/')[-1]} | {r['type'] or 'unknown'} | {r['engine'] or 'unknown'} | "
                f"{r['vcs'] or 'unknown'} | {L.fmt(r['own_loc'])} | {r['primary_language'] or 'unknown'} | "
                f"{L.fmt(r['blueprints'])} | {L.fmt(r['blueprint_nodes'])} | {L.fmt(r['commits'])} | "
                f"{L.fmt(r['contributors'])} | {L.fmt(r['prs'])} | {L.fmt(r['pct_merged'], pct=True)} | "
                f"{L.fmt(r['source_files'])} | {L.fmt(r['test_files'])} | {r['first'] or 'unknown'} / "
                f"{r['last'] or 'unknown'} | {L.fmt(share, pct=True)} | {L.fmt(r['assets_own'])} / "
                f"{L.fmt(r['assets_excluded'])} |")
        firsts = [r["first"] for r in rows if r["first"]]
        lasts = [r["last"] for r in rows if r["last"]]
        add(f"| **Total** | | | | **{L.fmt(own)}** | | **{L.fmt(bps)}** | **{L.fmt(bpn)}** | **{L.fmt(commits)}** | "
            f"**{L.fmt(contrib)}** | **{L.fmt(combine([r['prs'] for r in rows]))}** | | "
            f"**{L.fmt(combine([r['source_files'] for r in rows]))}** | **{L.fmt(combine([r['test_files'] for r in rows]))}** | "
            f"{min(firsts) if firsts else 'unknown'} / {max(lasts) if lasts else 'unknown'} | "
            f"{L.fmt(Fig(pre25.value / commits.value, pre25.label) if pre25.value is not None and commits.value else Fig(None, 'unknown'), pct=True)} | "
            f"{L.fmt(combine([r['assets_own'] for r in rows]))} / {L.fmt(combine([r['assets_excluded'] for r in rows]))} |")
        add("")
        add(f"Contributors total: {contrib_how}. PRs: the total where known, otherwise the merged PRs seen in git "
            "history. Repo labels are the folder names under `code/`.")
    else:
        add("No code result yet (measure-code, one folder per repo under `code/`).")
    add("")

    # ---- 5. telemetry, databases, backends
    add("## 5. Telemetry, databases and backends")
    add("")
    dbs = [s for s in srcs if s.get("source") in DB_KINDS]
    if dbs:
        add("| Source | Kind | Tables | Rows | Size | First / last |")
        add("|---|---|---|---|---|---|")
        for s in dbs:
            sp = s.get("span") or {}
            size = src_fig(s, "bytes") if (s.get("counts") or {}).get("bytes") is not None else src_fig(s, "dump_bytes")
            add(f"| {s.get('label')} | {s.get('source')} | {L.fmt(src_fig(s, 'tables'))} | {L.fmt(src_fig(s, 'rows'))} | "
                f"{L.fmt(size, unit='bytes')} | {sp.get('first') or 'unknown'} / {sp.get('last') or 'unknown'} |")
        add("")
    else:
        add("No database or warehouse export measured (measure-data `sql`, `bigquery`).")
        add("")
    if conns:
        groups = {}
        for n, c in (conns.get("connectors") or {}).items():
            groups.setdefault(c.get("group") or "other", []).append((n, c.get("status") or "no status"))
        add("Connectors check (`connectors.json`):")
        add("")
        add("| Group | Used or exists | Confirmed not used | Unknown or no status |")
        add("|---|---|---|---|")
        for g in sorted(groups):
            used = [f"{n} ({st.replace('_', ' ')})" for n, st in groups[g]
                    if st in ("inspected", "exists_inaccessible", "self_reported")]
            no = sum(1 for _, st in groups[g] if st == "confirmed_not_used")
            unk = [n for n, st in groups[g] if st not in ("inspected", "exists_inaccessible", "self_reported",
                                                           "confirmed_not_used")]
            add(f"| {g} | {', '.join(used) or '-'} | {no} | {', '.join(unk) or '-'} |")
        add("")

    # ---- 6. art, audio, engine content
    add("## 6. Art, audio and engine content")
    add("")
    arts = sorted(m["art"], key=lambda x: x[0])
    if arts:
        add("| Label | Creative files | Native source files | Exports | Engine assets | Size | Wwise / FMOD projects "
            "| Localisation files | Engine content (.uasset / .umap / .unity / .prefab / .tscn) |")
        add("|---|---|---|---|---|---|---|---|---|")
        for folder, d in arts:
            sc = d.get("studio_content") or {}
            am, loc, ec = sc.get("audio_middleware") or {}, sc.get("localisation") or {}, sc.get("engine_content") or {}
            scl = sc.get("label") or _default_label(d)
            add(f"| {folder} | {L.fmt(labelled(d, 'totals.creative_files'))} | {L.fmt(labelled(d, 'totals.native_files'))} | "
                f"{L.fmt(labelled(d, 'totals.export_files'))} | {L.fmt(labelled(d, 'totals.engine_asset_files'))} | "
                f"{L.fmt(labelled(d, 'totals.creative_bytes'), unit='bytes')} | "
                f"{L.fmt(Fig(am.get('wwise_projects'), scl))} / {L.fmt(Fig(am.get('fmod_projects'), scl))} | "
                f"{L.fmt(Fig(loc.get('files'), scl))} | "
                + " / ".join(L.fmt(Fig(ec.get(k), scl)) for k in ("uasset", "umap", "unity", "prefab", "tscn")) + " |")
        apps = {}
        for _, d in arts:
            for app, v in (d.get("by_application") or {}).items():
                apps[app] = apps.get(app, 0) + (v.get("files") or 0 if isinstance(v, dict) else 0)
        if apps:
            add("")
            add("Files by application: " + ", ".join(f"{k} {v:,}" for k, v in sorted(apps.items(), key=lambda x: -x[1]))
                + ".")
    else:
        add("No art, audio or engine content measured (measure-art).")
    if rows and bps.value is not None:
        add("")
        add(f"Unreal Blueprints (from the code results): {L.fmt(bps)} Blueprints, {L.fmt(bpn)} nodes.")
    add("")

    # ---- 7. work tracking, design docs, pipeline
    add("## 7. Work tracking, design docs, QA and pipeline")
    add("")
    tick = [s for s in srcs if s.get("source") in TICKET_KINDS]
    docs = [s for s in srcs if s.get("source") in DOC_KINDS]
    lines = []
    for s in tick:
        c = s.get("counts") or {}
        types = ", ".join(f"{k[5:]} {v:,}" for k, v in sorted(c.items()) if k.startswith("type_") and isinstance(v, int))
        lines.append(f"- Tickets ({s.get('label')}): {L.fmt(src_fig(s, 'tickets'))}" + (f"; by type: {types}" if types else ""))
    for s in docs:
        lines.append(f"- Wiki or design pages ({s.get('label')}): {L.fmt(src_fig(s, 'pages'))}")
    for folder, d in disks:
        st = d.get("studio") or {}
        slab = _lab((d.get("labels") or {}).get("studio")) or _default_label(d)
        lines.append(f"- Pipeline traces on {folder}: build logs {L.fmt(Fig(_dig(st, 'build_ci.build_logs'), slab))}, "
                     f"crash dumps {L.fmt(Fig(_dig(st, 'crash_dumps.dumps'), slab))}, profiling captures "
                     f"{L.fmt(Fig(_dig(st, 'profiling.captures'), slab))}, QA and certification documents "
                     f"{L.fmt(Fig(st.get('qa_cert_docs'), slab))}")
    md.extend(lines or ["No ticket, wiki or disk result measured yet; see the category statuses in section 9."])
    add("")

    # ---- 8. staff by year
    add("## 8. Staff by year (sheet plus git)")
    add("")
    git_by_year, git_how = {}, None
    if mp:
        git_by_year, git_how = mp[1], "people merged across repos"
    elif rows:
        for r in rows:
            for y, v in r["by_year"].items():
                if isinstance(v, int):
                    git_by_year[y] = max(git_by_year.get(y, 0), v)
        git_how = "per-repo maximum" if len(rows) > 1 else "one repo"
    years = (staff or {}).get("years") or []
    if years or git_by_year:
        add("| Year | Unique people | Full-time US | Full-time non-US | Contractor US | Contractor non-US | Outsourced "
            "| Average headcount | Label | Git authors (people) |")
        add("|---|---|---|---|---|---|---|---|---|---|")
        by = {str(y["year"]): y for y in years}
        for y in sorted(set(by) | set(git_by_year)):
            r = by.get(y)
            cells = []
            for k in ("unique_people", "full_time_us", "full_time_non_us", "contractor_us", "contractor_non_us",
                      "outsourced_people", "average_headcount"):
                v = (r or {}).get(k) or {}
                cells.append(L.fmt(Fig(v.get("value"), v.get("label") or "unknown")) if r else "-")
            g = git_by_year.get(y)
            add(f"| {y} | " + " | ".join(cells) + f" | {(r or {}).get('label', '-')} | "
                + (L.fmt(Fig(g, "estimated")) if g is not None else "-") + " |")
        add("")
        add("The staff sheet is authoritative for headcount; git authors corroborate it"
            + (f" ({git_how})." if git_how else "."))
        peak = ((staff or {}).get("totals") or {}).get("peak_unique_people")
        if peak:
            add(f"Peak unique people (sheet): {L.fmt(Fig(peak.get('value'), peak.get('label') or 'unknown'))} "
                f"in {peak.get('year')}.")
    else:
        add("No staff sheet yet (`studio.py sheet`) and no code results.")
    add("")

    # ---- 9. categories, restrictions, labels
    add("## 9. Category statuses, restrictions and labels")
    add("")
    crow = (cats or {}).get("categories") or {}
    sheet_sys = (staff or {}).get("systems") or {}
    add("| Category | Status | Tools | Restriction flags |")
    add("|---|---|---|---|")
    tally = {s: 0 for s in STATUSES}
    for k, name, _ in CATEGORIES:
        c = crow.get(k) or {}
        st = c.get("status") or (sheet_sys.get(k) or {}).get("status")
        if st in tally:
            tally[st] += 1
        tl = c.get("tools") or (sheet_sys.get(k) or {}).get("tools") or []
        tl = ", ".join(tl) if isinstance(tl, list) else str(tl)
        add(f"| {name} | {st or 'no status'} | {tl or '-'} | {', '.join(c.get('restriction_flags') or []) or '-'} |")
    add("")
    add("Statuses: " + ", ".join(f"{s.replace('_', ' ')} {n}" for s, n in tally.items()) + ".")
    projs = (staff or {}).get("projects") or []
    if projs:
        own_ct = {o: sum(1 for p in projs if p.get("ownership") == o) for o in OWNERSHIP}
        add(f"Projects (staff sheet): {len(projs)}; ownership own {own_ct['own']}, client-owned "
            f"{own_ct['client_owned']}, unclear {own_ct['unclear']}.")
    flags = {}
    for _, d in m["code"] + m["art"] + m["disk"] + [(None, s) for s in srcs]:
        for fl, v in (_dig(d, "restrictions.flags") or {}).items():
            if isinstance(v, dict) and v.get("value") is True:
                flags[fl] = flags.get(fl, 0) + 1
    if flags:
        add("Restriction flags raised by the measurements: " + ", ".join(f"{k.replace('_', ' ')} ({v} result"
                                                                          f"{'s' if v != 1 else ''})"
                                                                          for k, v in sorted(flags.items())) + ".")
    if tools:
        s = tools.get("summary") or {}
        add(f"Tools tab: {s.get('rows', 0)} tools listed; used {s.get('used', 0)}, not used {s.get('not_used', 0)}, "
            f"not sure {s.get('not_sure', 0)}, blank {s.get('blank', 0)}."
            + (f" Still to ask about: {', '.join(tools.get('not_sure') or [])}." if tools.get("not_sure") else ""))
    add("")
    add("Labels on the numbers in this summary: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in L.count.items())
        + ".")
    add("")

    text = "\n".join(md) + "\n"
    dest = out / "studio-summary.md"
    dest.write_text(text, encoding="utf-8")
    problems = [w for w, bad in (("an email address", EMAIL_RE.search(text)), ("an absolute path", ABS_PATH_RE.search(text)),
                                 ("a secret", find_secret(text))) if bad]
    print(f"wrote {dest}: {len(rows)} repos, {len(srcs)} data sources, {len(m['art'])} art, {len(m['disk'])} disk")
    for p in problems:
        print(f"warning: studio-summary.md contains {p}; fix the input it came from before `bundle`")
    print("next: python3 <skill-dir>/scripts/studio.py bundle " + str(a.out))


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
        if p.suffix == ".csv" and p.name not in SAFE_CSV:
            skipped.append((rel, "CSV that is not the staff sheet"))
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
    p = sub.add_parser("summary", help="write studio-summary.md from the measure.json files, staff.json and categories")
    p.add_argument("out")
    p.set_defaults(fn=cmd_summary)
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
