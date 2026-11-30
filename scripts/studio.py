#!/usr/bin/env python3
"""measure-studio helper. Standard library only (Python 3.9+). Read-only on the studio's data.

Subcommands:
  init <out>                     create the workstream files, runbook, categories.json, connectors.json, systems.json,
                                 traceable.json and the studio's local salts (.state/)
  sheet <xlsx|csv> --out <out>   parse the filled staff sheet into <out>/staff.json and <out>/tools.json; refuses secrets
  check <out>                    every category and connector has a status, every number a label, and the
                                 "Before finishing" checks of SKILL.md (prints which ones fail)
  manifest <out>                 write studio-data-assessment.md: the manifest of SKILL.md section 6 (blocks A-H),
                                 counting definitions, the next inputs, and a totals-only appendix (alias: summary)
  bundle <out>                   zip the outputs that are safe to send into studio-bundle-<date>.zip
  dashboard <out> [--open]       write dashboard.html (stays local): progress, what we need from the user, what was found
  progress <out> [--step N --status done|running] [--confirm TODO_ID] [--sheet PATH]   update progress.json for the dashboard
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
    ("average_full_time", "Average full-time", True),
    ("average_contractor", "Average contractor/part-time", True),
    ("label", "Label", False),
    ("evidence", "Evidence/notes", False),
]
OPTIONAL_STAFF = {"Average full-time", "Average contractor/part-time"}  # sheets made before these columns still parse
SPLIT_KEYS = ["full_time_us", "full_time_non_us", "contractor_us", "contractor_non_us", "outsourced_people"]
STAFF_YEARS = list(range(2010, 2027))
SHEET_LABELS = ["Verified", "Estimated", "Self-reported", "Unknown"]

FACTS = [  # (key, field shown in the sheet, kind)
    ("studio_name", "Studio name (as it should appear on a buyer's form)", "text"),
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
    ("history_events", "Acquisitions, closures, office moves, server migrations (no names)", "text"),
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
    "Average full-time and Average contractor/part-time split the average headcount the same way (person-days / 365 for each group); together they should add up to Average headcount. Leave them blank if not known.",
    "A year-end headcount is not an average. For the current year, count year to date and say so in Evidence/notes.",
    "An outsourcing company is an organisation, not a person. If you only know the company or a shared account, leave 'Outsourced people' blank (unknown). Do not guess.",
    "One person with several accounts (two logins, a work and a personal handle) counts once. Bots, client observers and publisher accounts are not staff.",
    "Blank means unknown. Write 0 only when you are sure the number is zero. Never write 0 for 'don't know'.",
    "Label every row: Verified (from payroll, HR or contracts), Estimated (say how in Evidence/notes), Self-reported (from memory), Unknown.",
    "Evidence/notes: where the numbers come from (payroll export, HR system, contracts, memory). No names.",
    "Sheet 'Studio facts': the studio's name as it should appear on a buyer's form, founding year, former studio names, how the work splits across the studio model (percent, adding up to about 100), peak and current headcount, engines used, and any acquisitions, closures, office moves or server migrations (no names of people).",
    "Sheet 'Projects': one row per game, prototype, game jam, tool or engine, including cancelled ones and internal tools. Ownership: own, client-owned or unclear.",
    "Sheet 'Systems': one row per kind of system. Write which tools you used (current and retired), pick a status, and the years used.",
    "Sheet 'Tools': one row per tool, grouped by category. For each, pick 'We used it?' (Yes / No / Not sure), the years used, where the data is (an export file or folder on this machine, an admin console, or an API) and how it can be reached (Access method). Add any tool that is missing at the bottom. 'Not sure' is fine: the person running the assessment will ask you about it.",
    "Do NOT put API keys, passwords or tokens anywhere in this file; it is sent back, and `studio.py sheet` refuses a sheet that looks like it holds one. Put keys in a file called secrets.local.env on the machine running the assessment (copy templates/secrets.local.env.example, fill in only the tools you use, read-only keys where the tool offers them). That file stays on the machine: it is never sent and never added to the bundle.",
    "Send the filled file back as it is (xlsx, or the CSV files if you used those).",
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# links and remote addresses, with or without a scheme: https://x, www.x, bitbucket.org/team/repo, gitlab.com/a/b,
# git@host:org/repo, and host.tld/org/repo for any host
URL_RE = re.compile(r"\b(?:https?|ssh|git|ftp)://\S+|\bwww\.[\w-]+\.\S+|\b[\w.-]+@[\w.-]+:[\w./-]+|"
                    r"\b(?:[a-z0-9-]+\.)+[a-z]{2,24}/[\w.~-]+(?:/[\w.~-]+)*", re.I)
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
Ios North South East West New York London Berlin Paris India United States Kingdom Canada Xbox Series
PlayStation Edition Pro
Adobe After Effects Premiere Illustrator Lightroom Audition Animate Creative Acrobat Figma Canva Miro Trello Asana Linear
Monday Hub Spot Zendesk Freshdesk Intercom Help Scout Customer Support Success Sales Marketing Community Manager Managers
Lead Leads Art Director Producer Producers Quality Assurance Project Product Engineering Engineer Engineers Developer
Developers Artist Artists Technical Level Sound Audio Video Editing Front Back End Office Operations Finance Legal
Recruiting Talent Data Science Research User Experience Interface Visual Narrative Writer Writers Localisation
Localization Testing Tester Testers Release Community Social Media Account Accounts Admin Desk Chat Sheet Calendar
Meet Forms Gmail Workplace Business Enterprise Free Paid Plan Plans Server Servers Database Databases Backup Backups""".split())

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


# Block F of SKILL.md section 6: (key, workflow, output, inputs it links to, how to count), the broker's words.
WORKFLOWS = [
    ("bug_fix", "Bug \u2192 code fix", "Submitted changelist/commit", "Bug ticket + code before fix",
     "Resolved bugs whose fix changelist names the ticket key"),
    ("design_implementation", "Design doc \u2192 implementation", "Changelists", "Design page version before work",
     "Design pages linked to tickets/changelists"),
    ("perf_optimisation", "Perf capture \u2192 optimisation", "Write-up + changelist", "Capture + budget missed",
     "Resolved perf-labelled issues with a capture"),
    ("build_fix", "Broken build \u2192 fix", "Changelist that made it pass", "Failing build log + job config",
     "Failed\u2192fixed build pairs in CI history"),
    ("milestone_delivery", "Milestone \u2192 delivery notes", "Delivery notes / milestone report",
     "Scope + tickets closed + changelists", "Milestones delivered (client work)"),
    ("change_request_estimate", "Change request \u2192 estimate", "Estimate / updated schedule",
     "Client request + schedule before", "Producer's count"),
    ("art_brief_asset", "Art brief \u2192 asset", "Final asset", "Brief, references, feedback rounds",
     "Art tasks with brief + final file"),
]
WORKFLOW_KEYS = [w[0] for w in WORKFLOWS]
# systems.json: rows for platform instances measured by hand (admin consoles, p4 commands, API counts).
INTAKE_KEYS = ["productivity", "chat", "work_management", "knowledge", "crm", "it_service_desk", "erp_finance", "hr",
               "databases_telemetry", "studio_extras", "stores", "other"]
SYSTEMS_NOTE = ("One row per platform instance you measured by hand (an admin console, p4 or API counts) or know exists "
                "but could not size. Rows from measure.json files are added by `manifest` on their own. Fields: system, "
                "category (a categories.json key), intake (" + ", ".join(INTAKE_KEYS) + "), data_types, volume "
                "{value, unit, label, method, scope}, size_gb {value, label}, first, last, pre_nov_2022_share {value 0-1, "
                "label}, version_history (text), restrictions (flags), metrics {name: {value, label}} for the buyer intake "
                "block (peak_users, current_users, members, channels, messages, projects, tickets, spaces, pages, users, "
                "contacts, companies, deals, transactions, employee_records, databases, records, events, installs, "
                "changelists, builds, crash_reports, profiling_captures, art_source_files, audio_source_files), label, notes. "
                "Unknown is null with label unknown, never 0.")
SALT_FILES = {"commit": ".state/commit-salt", "link": ".state/link-salt"}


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


MIN_MEASURE_CODE = (0, 8, 4)


def _home():
    return Path(os.environ.get("HOME") or os.environ.get("USERPROFILE") or str(Path.home()))


def default_out():
    return _home() / "studio-assessment"          # ~/studio-assessment, %USERPROFILE%\\studio-assessment


def registry_file():
    return _home() / ".studio-assessments.json"   # every workspace on this machine, so a later session finds the right one


DEFAULT_OUT = Path("~/studio-assessment")


def workspace_name(p):
    try:
        d = json.loads((Path(p) / ".state" / "studio.json").read_text(encoding="utf-8"))
        return str(d.get("name") or "") or None
    except (OSError, ValueError, UnicodeDecodeError, AttributeError):
        return None


def known_workspaces():
    """[(name, path, updated)] for every workspace recorded on this machine that still exists (newest first)."""
    rows = {}
    try:
        reg = json.loads(registry_file().read_text(encoding="utf-8"))
        for r in reg.get("workspaces", []) if isinstance(reg, dict) else []:
            p = Path(str(r.get("path", "")))
            if p.is_dir() and (p / ".state").is_dir():
                rows[str(p.resolve())] = r
    except (OSError, ValueError, UnicodeDecodeError, AttributeError):
        pass
    d0 = default_out()
    if d0.is_dir() and (d0 / ".state").is_dir() and str(d0.resolve()) not in rows:
        rows[str(d0.resolve())] = {"path": str(d0), "name": workspace_name(d0)}
    out = []
    for path, r in rows.items():
        p = Path(path)
        try:
            upd = dt.datetime.fromtimestamp(max(x.stat().st_mtime for x in [p] + list(p.glob("*")))).strftime("%Y-%m-%d %H:%M")
        except (OSError, ValueError):
            upd = "?"
        out.append((workspace_name(p) or r.get("name") or p.name, p, upd))
    return sorted(out, key=lambda x: x[2], reverse=True)


def remember_workspace(out, name):
    try:
        reg = json.loads(registry_file().read_text(encoding="utf-8"))
        assert isinstance(reg, dict)
    except (OSError, ValueError, UnicodeDecodeError, AssertionError):
        reg = {"workspaces": []}
    ws = [r for r in reg.get("workspaces", []) if isinstance(r, dict) and Path(str(r.get("path", ""))).resolve() != out.resolve()]
    ws.append({"path": str(out.resolve()), "name": name})
    try:
        write_json(registry_file(), {"schema": SCHEMA, "kind": "workspaces", "workspaces": ws})
    except OSError:
        pass


def same_studio(a, b):
    """Studio names compared without case, spaces or punctuation ("Studio A" = "StudioA" = "studio-a")."""
    k = lambda x: re.sub(r"[^0-9a-z]+", "", str(x or "").lower())
    return bool(k(a)) and k(a) == k(b)


def find_workspace(name=None):
    """The one earlier workspace (by name when given), else None. With several and no name: None (ask the user)."""
    ws = known_workspaces()
    if name:
        hit = [w for w in ws if same_studio(w[0], name)]
        return hit[0][1] if hit else None
    return ws[0][1] if len(ws) == 1 else None


def resolve_out(a, must_exist=True):
    """<out> from the command line, else the only workspace on this machine; several or none: stop and say why."""
    if getattr(a, "out", None):
        return Path(a.out).expanduser()
    ws = known_workspaces()
    if len(ws) == 1:
        return ws[0][1]
    if not ws:
        die("no assessment folder found on this machine; run `studio.py init` first (or give the folder)")
    die("several assessment folders on this machine; give the folder, or ask the user which studio:\n" +
        "\n".join(f"  {n}  {p}  (updated {u})" for n, p, u in ws))


def cmd_where(a):
    ws = known_workspaces()
    if not ws:
        print(f"no earlier assessment found; start one with: studio.py init --name <studio>  (creates {default_out()})")
        sys.exit(1)
    if len(ws) > 1:
        print("several assessments on this machine; ask the user which studio this run is for:")
    for n, p, u in ws:
        codes = len(list((p / "code").glob("*/measure.json"))) if (p / "code").is_dir() else 0
        print(f"{n}  {p}  (updated {u}; {codes} code results; salts in .state/)")


def cmd_init(a):
    sname = (a.name or "").strip() or None
    ws = known_workspaces()
    if a.out:
        out = Path(a.out).expanduser()
        have = workspace_name(out)
        if have and sname and not same_studio(have, sname):
            die(f"{out} is the workspace of another studio ({have}); give a different folder for {sname}")
        sname = sname or have or out.name
    elif sname:
        out = find_workspace(sname)
        if out is None:  # a new studio: the default folder if free, else one named after the studio
            d0 = default_out()
            free = not (d0 / ".state").exists() or same_studio(workspace_name(d0), sname)
            out = d0 if free else d0.parent / ("studio-assessment-" + slug(sname))
    else:
        if len(ws) > 1:
            die("several assessment folders on this machine; rerun with --name <studio> (or give the folder):\n" +
                "\n".join(f"  {n}  {p}  (updated {u})" for n, p, u in ws))
        if ws:
            out, sname = ws[0][1], ws[0][0]  # reuse the earlier workspace and its salts
        else:
            out, sname = default_out(), "studio"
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
- [ ] Systems measured by hand recorded (`systems.json`) and traceable work counted (`traceable.json`)
- [ ] `studio.py check` passes (including the "Before finishing" checks)
- [ ] `studio.py manifest` written (`studio-data-assessment.md`)
- [ ] `studio.py bundle` made

## Next inputs that would improve the numbers

`studio.py manifest` lists them at the end of `studio-data-assessment.md` (the final report).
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
             "note": "Walk measure-data's tool list first, then these. Add any other connector the studio names.",
             "connectors": {n: {"group": g, "status": None, "notes": ""} for g, ns in CONNECTORS.items() for n in ns}}
    if not (out / "connectors.json").exists() or a.force:
        write_json(out / "connectors.json", conns)
        created.append("connectors.json")
    else:
        kept.append("connectors.json")
    for name, doc in (("systems.json", {"schema": SCHEMA, "kind": "systems", "note": SYSTEMS_NOTE, "systems": []}),
                      ("traceable.json", {
                          "schema": SCHEMA, "kind": "traceable",
                          "note": "Block F: one number per workflow, counted from the systems where you can, with its method. "
                                  "Unknown stays null. `manifest` computes bug -> fix itself from measure-code's ticket key "
                                  "hashes and measure-data's resolved bug key hashes when both used the studio link salt.",
                          "workflows": {k: {"value": None, "label": "unknown", "method": None} for k in WORKFLOW_KEYS}})):
        if not (out / name).exists() or a.force:
            write_json(out / name, doc)
            created.append(name)
        else:
            kept.append(name)
    import secrets as _secrets
    for kind, rel in SALT_FILES.items():
        p = out / rel
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(_secrets.token_hex(16) + "\n")
            created.append(rel + " (local only, never bundled)")
    for r in created:
        print("created  " + r)
    for r in kept:
        print("kept     " + r + " (exists; --force overwrites)")
    print(f"workspace ready: {out}")
    try:
        sp = out / ".state" / "studio.json"
        if not sp.exists() or a.name:
            write_json(sp, {"schema": SCHEMA, "kind": "workspace", "name": sname})
    except OSError:
        pass
    remember_workspace(out, sname)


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
    missing = [m for m in missing if m not in OPTIONAL_STAFF]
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
        aft, act, avg = nums["average_full_time"], nums["average_contractor"], nums["average_headcount"]
        for k, v in (("Average full-time", aft), ("Average contractor/part-time", act)):
            if v is not None and u is not None and v > u + 1e-9:
                errors.append(f"{where}: {k} ({v:g}) is more than Unique people ({u:g})")
        if aft is not None and act is not None and avg is not None and abs(aft + act - avg) > 0.15:
            errors.append(f"{where}: Average full-time + Average contractor/part-time = {aft + act:g}, "
                          f"but Average headcount is {avg:g}; they should add up")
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
                    if isinstance(raw, str) and key != "studio_name":
                        text_problems(where, raw, errors, warnings)
                    elif isinstance(raw, str) and EMAIL_RE.search(raw):
                        errors.append(f"{where}: contains an email address")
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


def drift_status(mj, md=None):
    """(ok, why) for a drift.json beside an older measure.json. It is accepted only when drift_check 0.8.4 or later
    wrote it in the last 30 days after a successful sync, said ok_keep with no reasons, verified the earlier file's
    payload digest, and its label, commit count and file hash all match this measure.json. Anything else, a malformed
    file included, is refused (never a crash)."""
    import hashlib
    dj = mj.parent / "drift.json"
    if not dj.exists():
        return False, "no drift check"
    try:
        d = json.loads(dj.read_text(encoding="utf-8"))
        md = md if md is not None else json.loads(mj.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or not isinstance(md, dict):
            return False, "drift.json is malformed"
        pv, nw = d.get("previous"), d.get("now")
        if not isinstance(pv, dict) or not isinstance(nw, dict):
            return False, "drift.json is incomplete"
        ver = tuple(int(x) for x in re.findall(r"\d+", str(d.get("tool_version") or "0"))[:3])
        when = dt.datetime.strptime(str(d.get("checked_at") or ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        same = pv.get("file_sha256") == hashlib.sha256(mj.read_bytes()).hexdigest()
    except (OSError, ValueError, TypeError):
        return False, "drift.json is malformed"
    age = dt.datetime.now(dt.timezone.utc) - when
    git_ = md.get("git") if isinstance(md.get("git"), dict) else {}
    checks = [
        (d.get("schema") == "october.drift/v1" and d.get("tool") == "drift_check", "not a drift_check file"),
        (ver >= MIN_MEASURE_CODE, f"made by drift_check {d.get('tool_version')}; {'.'.join(map(str, MIN_MEASURE_CODE))} or later is needed"),
        (d.get("verdict") == "ok_keep" and d.get("reasons") == [], f"verdict {d.get('verdict')}"),
        (d.get("sync_status") in ("fetched", "no_remote"), "the check did not sync with the remote"),
        (isinstance(nw.get("commits_all_branches"), int), "drift.json has no current counts"),
        (pv.get("payload_verified") is True, "the earlier result's payload digest was not verified"),
        (same, "drift.json belongs to a different or changed measure.json"),
        (pv.get("commits") == git_.get("commits") and d.get("label") == md.get("label"), "label or commit count differ"),
        (dt.timedelta(0) <= age <= dt.timedelta(days=30), "older than 30 days (or dated in the future)"),
    ]
    for ok, why in checks:
        if not ok:
            return False, why
    return True, "ok_keep"


def drift_ok(mj):
    return drift_status(mj)[0]


def cmd_check(a):
    out = resolve_out(a)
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

    # code: every repo measured with measure-code 0.8.1+ (synced with its own remote, every branch counted, the right branch)
    for mj in sorted((out / "code").glob("*/measure.json")) if (out / "code").is_dir() else []:
        lbl = mj.parent.name
        try:
            d = json.loads(mj.read_text(encoding="utf-8"))
            assert isinstance(d, dict)
        except (ValueError, UnicodeDecodeError, AssertionError, OSError):
            errors.append(f"code/{lbl}: measure.json cannot be read; re-run this repo")
            continue
        if "not_a_git_repository" in (d.get("status_reasons") or []):
            continue
        ver = tuple(int(x) for x in re.findall(r"\d+", str(d.get("tool_version") or "0"))[:3])
        if ver < MIN_MEASURE_CODE:
            ok_, why_ = drift_status(mj, d)
            if ok_:
                continue  # an older result that drift_check confirmed is still right
            errors.append(f"code/{lbl}: measured with measure-code {d.get('tool_version') or 'unknown'}, which may have "
                          "missed branches, commits not yet pulled or the right branch, or double counted ported changes, "
                          f"and no valid drift check keeps it ({why_}); run drift_check, or re-run this repo with the "
                          "updated measure-code")
            continue
        sy = (d.get("sync") or {}).get("status")
        reasons_ = d.get("status_reasons") or []
        if d.get("sync") is None and "no_commits" not in reasons_:
            errors.append(f"code/{lbl}: no sync record, so it is unknown whether the copy was current; re-run with measure-code 0.8.4+")
        if "tree_not_primary" in reasons_:
            errors.append(f"code/{lbl}: the measured branch could not be checked out, so lines of code describe another "
                          "branch; free disk space or use a shorter output path and re-run")
        if (d.get("branches") or {}).get("lfs") in ("pull_failed", "git_lfs_missing"):
            warnings.append(f"code/{lbl}: LFS files of the measured branch were not fetched; Blueprint and engine content "
                            "counts are incomplete (install git-lfs or fix access and re-run)")
        if sy in ("failed", "partly_fetched"):
            errors.append(f"code/{lbl}: could not fetch from the remote, so newer commits or branches may be missing; "
                          "fix access (for example gh auth login) and re-run")
        elif sy in ("skipped", "no_remote"):
            warnings.append(f"code/{lbl}: not synced with a remote ({sy}); fine only if this local copy is the latest")
        br = d.get("branches") or {}
        if br.get("branches_with_own_work"):
            warnings.append(f"code/{lbl}: {br['branches_with_own_work']} other branches hold work not on the measured branch "
                            "(platform branches?); their commits are counted, their extra lines are reported as an estimate")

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

    sj = out / "systems.json"
    if sj.exists():
        try:
            sdoc = json.loads(sj.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            sdoc = None
            errors.append("systems.json: not valid JSON")
        for i, x in enumerate((sdoc or {}).get("systems") or []):
            where = f"systems.json row {i + 1} ({(x or {}).get('system') or 'no system name'})"
            if not isinstance(x, dict) or not x.get("system"):
                errors.append(f"{where}: needs a 'system' name")
                continue
            if x.get("category") is not None and x["category"] not in CATEGORY_KEYS:
                errors.append(f"{where}: category '{x['category']}' is not a categories.json key")
            if x.get("intake") is not None and x["intake"] not in INTAKE_KEYS:
                errors.append(f"{where}: intake '{x['intake']}' is not one of {', '.join(INTAKE_KEYS)}")
            for fl in x.get("restrictions") or []:
                if fl not in FLAGS:
                    errors.append(f"{where}: restriction flag '{fl}' is not one of {', '.join(FLAGS)}")
            for k in ("volume", "size_gb", "size_bytes", "pre_nov_2022_share"):
                if isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool):
                    errors.append(f"{where}: {k} is a bare number; write {{value, label}}")
            sh = x.get("pre_nov_2022_share")
            if isinstance(sh, dict) and isinstance(sh.get("value"), (int, float)) and not 0 <= sh["value"] <= 1:
                errors.append(f"{where}: pre_nov_2022_share is a share between 0 and 1")
            if x.get("label") is not None and x["label"] not in LABELS:
                errors.append(f"{where}: label '{x['label']}' is not valid")
            text_problems(where, json.dumps(x, ensure_ascii=False), errors, [])
    tj = out / "traceable.json"
    if tj.exists():
        try:
            tdoc = json.loads(tj.read_text(encoding="utf-8"))
            for k in (tdoc.get("workflows") or {}):
                if k not in WORKFLOW_KEYS:
                    errors.append(f"traceable.json: unknown workflow '{k}' (one of {', '.join(WORKFLOW_KEYS)})")
        except (ValueError, UnicodeDecodeError):
            errors.append("traceable.json: not valid JSON")
    for kind, rel in SALT_FILES.items():
        if not (out / rel).exists():
            warnings.append(f"{rel} missing: run `studio.py init` so every repo shares one {kind} salt")

    print(f"categories: " + ", ".join(f"{s} {n}" for s, n in status_count.items()))
    print(f"labelled JSON files checked: {nfiles}")
    for w in warnings:
        print("warning: " + w)
    for e in errors:
        print("ERROR: " + e)
    results = before_finishing(Ctx(out))
    failed = print_before_finishing(results)
    pending = [n for n, _, probs in results if probs is None]
    if errors or failed:
        print(f"check FAILED: {len(errors)} problem(s), {failed} 'Before finishing' check(s) fail")
        sys.exit(1)
    if pending:
        print("check NOT FINISHED: everything else passes, but there is no manifest yet. Run `studio.py manifest`, "
              "then `studio.py check` again before `bundle`.")
        sys.exit(1)
    print("check OK")


# ---------------------------------------------------------------- manifest (and its building blocks)

LABEL_RANK = {"verified": 0, "self_reported": 1, "estimated": 2}
LABEL_MARK = {"verified": "", "self_reported": " (self)", "estimated": " (est.)"}
EMAIL_KINDS = {"mbox"}
CHAT_KINDS = {"slack", "discord"}
TICKET_KINDS = {"jira", "clickup", "tickets"}
DOC_KINDS = {"notion"}
DB_KINDS = {"sql", "bigquery"}
FILE_KINDS = {"files"}


class Fig:
    """A labelled number for the manifest: value (or None), label, optional note."""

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
    ec = d.get("engine_content") if isinstance(d.get("engine_content"), dict) else {}

    def bpfig(k):
        """Own Blueprints first (measure-code's engine_content.own), then the code table; keeps the section's label."""
        if d.get(k) is not None:
            return labelled(d, k)
        own_v, lab = _dig(ec, "own." + k), ec.get("label")
        if own_v is not None:
            return Fig(own_v, lab or _default_label(d))
        f = labelled(d, ct + k, "engine_content." + k, label_keys=lk[k])
        if f.value is None and lab in ("not_applicable", "unknown"):
            return Fig(None, lab)
        if f.value is not None and lab in ("estimated", "self_reported") and f.label == "verified":
            f.label = lab
        return f
    r["blueprints"] = bpfig("blueprints")
    r["blueprint_nodes"] = bpfig("blueprint_nodes")
    r["project"] = d.get("project") or _dig(d, ct + "project")
    r["unreal"] = bool("unreal" in str(r["engine"] or "").lower() or _dig(d, "own_code.unreal_projects")
                       or ec.get("status") == "counted")
    r["commits"] = labelled(d, "commits", ct + "commits", "git.commits", label_keys=lk["commits"])
    p4 = d.get("perforce") if isinstance(d.get("perforce"), dict) else {}
    if _dig(d, "git.commits") is None and p4.get("status") == "counted" and d.get("commits") is None:
        r["commits"] = Fig(p4.get("submitted_changes"), p4.get("label") or "verified")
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


COMMIT_IDS_FILE = "commits.sha256.txt"
OWN_FILES_FILE = "own_files.sha256.txt"
ID_FILES = {COMMIT_IDS_FILE, OWN_FILES_FILE}
MANIFEST = "studio-data-assessment.md"
MANIFEST_INPUT_NAMES = {"measure.json", "staff.json", "tools.json", "categories.json", "connectors.json", "systems.json",
                        "traceable.json", "drift.json", "commits.sha256.txt", "own_files.sha256.txt"}


def manifest_inputs(out):
    """Content hashes of every file the manifest is built from (so 'current' never depends on file times)."""
    import hashlib
    h = {}
    for p in output_files(out):
        if p.name in MANIFEST_INPUT_NAMES:
            try:
                h[p.relative_to(out).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                pass
    return h


MANIFEST_STAMP_RX = re.compile(r"^<!-- manifest inputs: ([0-9a-f]{64}) -->$", re.M)


def inputs_digest(out):
    import hashlib
    return hashlib.sha256(json.dumps(manifest_inputs(out), sort_keys=True).encode()).hexdigest()


def manifest_current(out):
    """True when studio-data-assessment.md exists and was written from exactly the inputs present now (its last line
    records a hash of every input's content, so this holds in a copied folder and inside the bundle)."""
    m = out / MANIFEST
    if not m.exists():
        return False
    try:
        hit = MANIFEST_STAMP_RX.search(m.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return False
    return bool(hit) and hit.group(1) == inputs_digest(out)
USED = ("inspected", "exists_inaccessible", "self_reported")
GB = 1e9
# measure-data source kind -> (system, category key, intake section, data types)
KIND_SYSTEM = {
    "mbox": ("Email (mailbox export)", "communication", "productivity", "email messages and attachments"),
    "slack": ("Slack", "communication", "chat", "chat messages, threads, files shared"),
    "discord": ("Discord", "communication", "chat", "chat messages"),
    "jira": ("Jira", "work_tracking", "work_management", "tickets (bugs, tasks, stories) with comments and history"),
    "clickup": ("ClickUp", "work_tracking", "work_management", "tickets with comments and history"),
    "tickets": ("Ticket export", "work_tracking", "work_management", "tickets with comments and history"),
    "notion": ("Notion", "design_knowledge", "knowledge", "wiki and design pages, databases"),
    "sql": ("SQL database", "liveops_backend", "databases_telemetry", "database tables and rows"),
    "bigquery": ("BigQuery", "telemetry", "databases_telemetry", "telemetry and analytics tables"),
    "files": ("Shared drive or folder export", "servers_storage", "productivity", "documents, images and other files"),
}
COUNT_METRIC = {"mailboxes": "mailboxes", "messages": "messages", "mailbox_bytes": "mailbox_bytes",
                "conversations": "channels", "channels": "channels", "tickets": "tickets", "projects": "projects",
                "pages": "pages", "top_level_roots": "spaces", "databases": "databases", "datasets": "databases",
                "tables": "tables", "rows": "records", "files": "files"}
SIZE_KEYS = ("export_bytes", "bytes", "dump_bytes", "mailbox_bytes")
VERSION_WORDS = {"exported": "retained and exported", "retained_not_exported": "retained, not exported yet",
                 "not_retained": "not retained", "unknown": "unknown", "not_applicable": "n/a (not a document source)"}
EXCLUDED_WHY = {
    "build_output_or_cache": "build output and caches (Intermediate, Binaries, Saved, DerivedDataCache, Library, node_modules)",
    "engine_source": "engine source and engine forks: not the studio's to license",
    "generated": "generated code (*.generated.h, *.gen.cpp, *.Designer.cs, minified files)",
    "build_rules": "UE build rules (*.Build.cs, *.Target.cs): Epic template code",
    "vendored": "vendored libraries (ThirdParty/, External/, vendor/)",
    "third_party_plugin": "third-party plugins (CreatedBy not the studio)",
    "unsettled_plugin": "plugins not yet settled with the studio (excluded until they are)",
    "asset_store_package": "Unity Asset Store packages",
    "template_content": "template content (StarterContent, ThirdPerson, FirstPerson, Mannequins, LevelPrototyping)",
    "bought_content": "bought content (Fab/Marketplace packs, Megascans)",
    "engine_template_code": "Epic template code (copyright header names Epic Games)",
    "foreign_copyright": "files whose copyright header names another company (listed privately for the studio to confirm)",
    "duplicate_content": "a file whose content appears twice in the repo (counted once)",
    "settled_excluded": "files the studio marked excluded",
}


class Ctx:
    """Everything `check` and `manifest` read from one studio workspace."""

    def __init__(self, out):
        self.out = out

        def load(name):
            p = out / name
            if not p.exists():
                return None
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, UnicodeDecodeError):
                return None
        self.staff, self.tools = load("staff.json"), load("tools.json")
        self.cats, self.conns = load("categories.json"), load("connectors.json")
        self.systems, self.traceable = load("systems.json"), load("traceable.json")
        self.m = load_measures(out)
        self.codes = sorted(self.m["code"], key=lambda x: x[0])
        self.rows = [code_row(lbl, d) for lbl, d in self.codes]
        self.srcs = data_sources(self.m["data"])
        self.arts = sorted(self.m["art"], key=lambda x: x[0])
        self.disks = sorted(self.m["disk"], key=lambda x: x[0])
        self.commit_ids = id_union(out, self.codes, COMMIT_IDS_FILE)
        self.file_ids = id_union(out, self.codes, OWN_FILES_FILE)

    def category_status(self, key):
        c = ((self.cats or {}).get("categories") or {}).get(key) or {}
        return c.get("status") or (((self.staff or {}).get("systems") or {}).get(key) or {}).get("status")

    def category(self, key):
        return ((self.cats or {}).get("categories") or {}).get(key) or {}


def read_id_file(path):
    """(salt fingerprint, {id: second field}) from a commits.sha256.txt or own_files.sha256.txt, or None."""
    if not path.is_file():
        return None
    fp, ids = None, {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("#"):
            m = re.match(r"#\s*salt-fingerprint:\s*(\S+)", line)
            if m:
                fp = m.group(1)
            continue
        parts = line.split()
        if parts and re.fullmatch(r"[0-9a-f]{16}", parts[0]):
            ids[parts[0]] = parts[1] if len(parts) > 1 else None
    return fp, ids


def id_union(out, codes, fname):
    """Hashed id lists of every repo, grouped by salt: the union counts shared history (or a shared file) once."""
    lists = {}
    for lbl, _ in codes:
        r = read_id_file(out / lbl / fname)
        if r and r[1]:
            lists[lbl] = r
    groups = {}
    for lbl, (fp, _) in lists.items():
        groups.setdefault(fp, []).append(lbl)
    union = {}
    for fp, lbls in groups.items():
        u = {}
        for lb in lbls:
            u.update(lists[lb][1])
        union[fp] = u
    shared = []
    for fp, lbls in groups.items():
        for i, a in enumerate(lbls):
            for b in lbls[i + 1:]:
                n = len(lists[a][1].keys() & lists[b][1].keys())
                if n:
                    shared.append((a, b, n))
    return {"lists": lists, "groups": groups, "union": union, "shared": shared,
            "missing": [lbl for lbl, _ in codes if lbl not in lists]}


def short(label):
    return label.split("/")[-1]


def distinct_commits(ctx):
    """Distinct commits across the studio's repos (forks, copies, mirrors and streams counted once), the per-repo sum,
    and the distinct pre-2025 and pre-ChatGPT counts. Headline = distinct."""
    rows = {r["label"]: r for r in ctx.rows}
    per_repo = combine([r["commits"] for r in ctx.rows])
    iu = ctx.commit_ids
    if not ctx.rows:
        return {"distinct": Fig(None, "unknown"), "sum": per_repo, "pre_2025": Fig(None, "unknown"),
                "pre_chatgpt": Fig(None, "unknown"), "how": "no code results", "shared": []}
    c25 = c22 = None
    for _, d in ctx.codes:
        c25 = c25 or _dig(d, "cutoffs.pre_2025.date")
        c22 = c22 or _dig(d, "cutoffs.pre_chatgpt.date")
    c25, c22 = c25 or "2025-01-01", c22 or "2022-11-30"
    n = sum(len(u) for u in iu["union"].values())
    p25 = sum(1 for u in iu["union"].values() for day in u.values() if day and day != "unknown" and day < c25)
    p22 = sum(1 for u in iu["union"].values() for day in u.values() if day and day != "unknown" and day < c22)
    have = [rows[lb] for lb in iu["lists"]]
    miss = [rows[lb] for lb in iu["missing"]]
    parts_c = [Fig(n, combine([r["commits"] for r in have]).label if have else "verified")] if have else []
    parts_25 = [Fig(p25, "verified")] if have else []
    parts_22 = [Fig(p22, "verified")] if have else []
    distinct = combine(parts_c + [r["commits"] for r in miss])
    pre25 = combine(parts_25 + [r["pre_2025"] for r in miss])
    pre22 = combine(parts_22 + [r["pre_chatgpt"] for r in miss])
    notes = []
    if not have:
        how = "no commit id lists yet: per-repo sum, shared history not de-duplicated"
        for f in (distinct, pre25, pre22):
            if f.value is not None:
                f.label, f.note = "estimated", "upper bound: no commit id lists"
    else:
        how = (f"distinct hashed commit ids across {len(have)} repo{'s' if len(have) != 1 else ''}"
               + (f"; {len(miss)} repo{'s' if len(miss) != 1 else ''} without a list added as counted" if miss else ""))
        if miss:
            notes.append(f"upper bound: {len(miss)} repo{'s' if len(miss) != 1 else ''} without commit ids")
        if len(iu["groups"]) > 1:
            notes.append(f"{len(iu['groups'])} different salts: shared history matched only within each")
        if notes:
            for f in (distinct, pre25, pre22):
                if f.value is not None:
                    f.label, f.note = "estimated", "; ".join(notes)
    return {"distinct": distinct, "sum": per_repo, "pre_2025": pre25, "pre_chatgpt": pre22, "how": how,
            "shared": iu["shared"], "cutoffs": (c25, c22)}


def distinct_own_loc(ctx):
    """Own lines of code with a file whose content appears in two repos (a fork, a copy) counted once."""
    rows = {r["label"]: r for r in ctx.rows}
    per_repo = combine([r["own_loc"] for r in ctx.rows])
    iu = ctx.file_ids
    if not ctx.rows or not iu["lists"]:
        return {"distinct": per_repo, "sum": per_repo, "how": "per-repo sum (no own-file id lists)", "dup_loc": None}
    loc = 0
    for u in iu["union"].values():
        for v in u.values():
            try:
                loc += int(v)
            except (TypeError, ValueError):
                pass
    have = [rows[lb] for lb in iu["lists"]]
    miss = [rows[lb] for lb in iu["missing"]]
    lab = combine([r["own_loc"] for r in have]).label
    distinct = combine([Fig(loc, lab)] + [r["own_loc"] for r in miss])
    listed_sum = 0
    for lb in iu["lists"]:
        for v in iu["lists"][lb][1].values():
            try:
                listed_sum += int(v)
            except (TypeError, ValueError):
                pass
    if miss and distinct.value is not None:
        distinct.label = "estimated"
        distinct.note = f"upper bound: {len(miss)} repo{'s' if len(miss) != 1 else ''} without own-file ids"
    return {"distinct": distinct, "sum": per_repo, "dup_loc": listed_sum - loc,
            "how": f"distinct own-code file contents across {len(have)} repo{'s' if len(have) != 1 else ''}"}


def contributors_total(ctx):
    """Contributors (people) across the studio: merged on hashed identities where repos have them. A repo without
    hashed identities (Perforce, an old export) cannot be merged, so the total becomes a labelled lower bound."""
    rows = {r["label"]: r for r in ctx.rows}
    have = [(lbl, d) for lbl, d in ctx.codes if isinstance(_dig(d, "people.persons"), list) and _dig(d, "people.persons")]
    miss = [rows[lbl] for lbl, _ in ctx.codes if lbl not in {x for x, _ in have}]
    mp = merged_people(have) if have else None
    if mp and not miss:
        return Fig(mp[0], "estimated"), "people merged across repos on hashed identities", mp
    if mp:
        others = [r["contributors"] for r in miss]
        known = [f.value for f in others if f.value is not None]
        f = Fig(max([mp[0]] + known), "estimated")
        f.note = (f"lower bound; at most {mp[0] + sum(known):,} if nobody worked in both"
                  + (f"; {len(others) - len(known)} repo(s) unknown" if len(known) < len(others) else ""))
        how = (f"people merged across {len(have)} repos on hashed identities; "
               + ", ".join(short(r["label"]) for r in miss) + " cannot be merged (no hashed identities), so the larger "
               "figure is shown as a lower bound")
        return f, how, mp
    f = combine([r["contributors"] for r in ctx.rows], how="max")
    if len(ctx.rows) > 1 and f.value is not None:
        f.label = "estimated"
        f.note = f.note or "lower bound"
    return f, ("per-repo maximum (people could not be merged across repos)" if len(ctx.rows) > 1 else "one repo"), None


def bug_fix_links(ctx):
    """Bug -> code fix cases: resolved bug keys (measure-data) that a commit message names (measure-code), matched on
    hashed keys. Returns (Fig or None, method or reason)."""
    commit_keys, code_salt, capped = set(), set(), False
    for _, d in ctx.codes:
        tr = d.get("ticket_refs") or {}
        if tr.get("key_hashes"):
            commit_keys |= set(tr["key_hashes"])
            code_salt.add(bool(tr.get("link_salt_used")))
            capped |= bool(tr.get("key_hashes_capped"))
    bug_keys, data_salt, nsrc, est = set(), set(), 0, False
    for s in ctx.srcs:
        tr = s.get("traceable") or {}
        keys = (tr.get("resolved_key_hashes") or {}).get("bug") or []
        if keys:
            bug_keys |= set(keys)
            data_salt.add(bool(tr.get("key_salt_used")))
            capped |= bool(tr.get("capped"))
            est |= tr.get("label") == "estimated"
            nsrc += 1
    if not commit_keys and not bug_keys:
        return None, ("needs measure-code ticket keys and a ticket export measured by measure-data (resolved bug keys), "
                      "both run with the studio link salt")
    if not bug_keys:
        return None, "commit messages name ticket keys, but no ticket export with resolved bug keys was measured"
    if not commit_keys:
        return None, "resolved bug keys were measured, but no commit message names a ticket key"
    if code_salt != data_salt or len(code_salt) > 1:
        return None, "the ticket keys were hashed with different salts: re-run with the same --link-salt"
    n = len(commit_keys & bug_keys)
    lab = "estimated" if capped or est else "verified"
    nrepo = sum(1 for _, d in ctx.codes if (d.get("ticket_refs") or {}).get("key_hashes"))
    method = (f"resolved bug keys from {nsrc} ticket export{'s' if nsrc != 1 else ''} that a commit message names in "
              f"{nrepo} repo{'s' if nrepo != 1 else ''}, matched on hashed keys; each bug once")
    if capped:
        method += "; a key list was capped, so this is a floor"
    return Fig(n, lab), method


def workflow_figs(ctx):
    """{key: (Fig, method)} for block F: traceable.json first, then what the measurements allow, else unknown."""
    tw = ((ctx.traceable or {}).get("workflows") or {})
    out = {}
    for key, *_ in WORKFLOWS:
        w = tw.get(key) or {}
        if w.get("value") is not None:
            out[key] = (Fig(w["value"], w.get("label") or "unknown"), w.get("method") or "no method given")
            continue
        if key == "bug_fix":
            f, how = bug_fix_links(ctx)
            if f is not None:
                out[key] = (f, how)
                continue
            out[key] = (Fig(None, "unknown"), w.get("method") or how)
            continue
        out[key] = (Fig(None, w.get("label") if w.get("label") == "not_applicable" else "unknown"),
                    w.get("method") or WORKFLOW_NEEDS.get(key, "not counted yet"))
    return out


WORKFLOW_NEEDS = {
    "design_implementation": "needs design pages linked to tickets or changelists (wiki export with page history)",
    "perf_optimisation": "needs a count of resolved perf-labelled issues that carry a capture (JQL or the tracker's filter)",
    "build_fix": "needs CI build history: failed then fixed build pairs (Jenkins, TeamCity, Horde or Actions history)",
    "milestone_delivery": "needs the producer's count of milestones delivered with notes (client work)",
    "change_request_estimate": "needs the producer's count of change requests with an estimate",
    "art_brief_asset": "needs a count of art tasks that link a brief to a final file (tracker or art database)",
}


def fig_from(v, default_label="self_reported"):
    """A Fig from a labelled-number dict or a bare number (systems.json)."""
    if isinstance(v, dict):
        return Fig(v.get("value"), v.get("label") or ("unknown" if v.get("value") is None else default_label))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return Fig(v, default_label)
    return Fig(None, "unknown")


def years_span(first, last):
    a, b = _date(first), _date(last)
    if a and b:
        return a, b
    return None


def system_rows(ctx):
    """Block D: one row per platform instance (code repos, measured exports, art libraries, disks, systems.json rows,
    then tools and connectors the studio uses that nothing measured yet)."""
    rows = []
    for r, (lbl, d) in zip(ctx.rows, ctx.codes):
        commits = r["commits"]
        pre = (Fig(r["pre_chatgpt"].value / commits.value, r["pre_chatgpt"].label)
               if r["pre_chatgpt"].value is not None and commits.value else Fig(None, "unknown"))
        flags = [k for k, v in ((_dig(d, "restrictions.flags") or {}).items()) if isinstance(v, dict) and v.get("value") is True]
        if _dig(d, "restrictions.ownership") == "client_owned" and "client_owned" not in flags:
            flags.insert(0, "client_owned")
        vcs = r["vcs"] or "unknown VCS"
        unit = "commits" if "perforce" not in str(vcs).lower() else ("changelists" if "git" not in str(vcs).lower()
                                                                      else "commits and changelists")
        rows.append({"system": f"Code: {short(lbl)} ({vcs})", "category": "source_control", "intake": "codebase",
                     "data_types": "source code and history" + (", Unreal Blueprints" if r["blueprints"].value else ""),
                     "volume": commits, "unit": unit, "size": labelled(d, "size_bytes"),
                     "first": r["first"], "last": r["last"], "pre": pre,
                     "version": "every revision (full history)" if commits.value else "unknown",
                     "restrictions": flags, "label": commits.label, "metrics": {}, "measured": True,
                     "tools": {t.split(":", 1)[1].lower() for t in d.get("tags") or [] if str(t).startswith("connector:")}})
        p4 = d.get("perforce") or {}
        if p4.get("status") == "counted":
            rows[-1]["metrics"]["changelists"] = Fig(p4.get("submitted_changes"), p4.get("label") or "verified")
    for s in ctx.srcs:
        kind = s.get("source")
        name, cat, intake, types = KIND_SYSTEM.get(kind, (str(kind), None, "other", "records"))
        lab = _lab((s.get("labels") or {}).get("primary_count")) or _default_label(s)
        counts = s.get("counts") or {}
        size_k = next((k for k in SIZE_KEYS if counts.get(k) is not None), None)
        cg = _dig(s, "cutoffs.pre_chatgpt") or {}
        pre = (Fig(cg.get("share"), cg.get("label") or lab) if cg.get("share") is not None
               else Fig(s.get("pre_chatgpt_share"), lab) if s.get("pre_chatgpt_share") is not None else Fig(None, "unknown"))
        vh = s.get("version_history")
        vh = vh.get("status") if isinstance(vh, dict) else vh
        flags = [k for k, v in (_dig(s, "restrictions.flags") or {}).items() if isinstance(v, dict) and v.get("value") is True]
        if _dig(s, "restrictions.ownership") == "client_owned" and "client_owned" not in flags:
            flags.insert(0, "client_owned")
        metrics = {}
        for k, v in counts.items():
            mk = COUNT_METRIC.get(k)
            if mk and isinstance(v, (int, float)) and not isinstance(v, bool):
                if mk in metrics and metrics[mk].value is not None:
                    metrics[mk] = Fig(metrics[mk].value + v, lab)
                else:
                    metrics[mk] = Fig(v, lab)
        if kind == "files" and counts.get("bytes") is not None:
            metrics["drive_bytes"] = Fig(counts["bytes"], lab)
        if _dig(s, "people.distinct") is not None and kind in CHAT_KINDS | EMAIL_KINDS:
            metrics["distinct_people"] = Fig(_dig(s, "people.distinct"), _lab((s.get("labels") or {}).get("people.distinct")) or lab)
        tools = {t.split(":", 1)[1].lower() for t in s.get("tags") or [] if str(t).startswith("connector:")}
        if kind in ("slack", "discord", "jira", "clickup", "notion", "bigquery"):
            tools.add(kind)
        sp = s.get("span") or {}
        rows.append({"system": f"{name}: {s.get('label') or kind}", "category": cat, "intake": intake, "data_types": types,
                     "volume": Fig(s.get("primary_count"), lab), "unit": s.get("primary_unit") or "items",
                     "size": Fig(counts.get(size_k), lab) if size_k else Fig(None, "unknown"),
                     "first": sp.get("first"), "last": sp.get("last"), "pre": pre,
                     "version": VERSION_WORDS.get(vh, vh or "unknown"), "restrictions": flags, "label": lab,
                     "metrics": metrics, "measured": True, "tools": tools, "file_dates": kind in ("files", "drive")})
    for folder, d in ctx.arts:
        sc = d.get("studio_content") or {}
        am = sc.get("audio_middleware") or {}
        scl = sc.get("label") or _default_label(d)
        sp = d.get("span") or {}
        cg = _dig(d, "cutoffs.pre_chatgpt") or {}
        vol = labelled(d, "totals.creative_files")
        metrics = {"art_source_files": labelled(d, "totals.native_files"),
                   "audio_projects": combine([Fig(am.get("wwise_projects"), scl), Fig(am.get("fmod_projects"), scl)])}
        if _dig(d, "totals.audio_files") is not None:
            metrics["audio_source_files"] = labelled(d, "totals.audio_files")
        flags = [k for k, v in (_dig(d, "restrictions.flags") or {}).items() if isinstance(v, dict) and v.get("value") is True]
        rows.append({"system": f"Art and audio library: {short(folder)}", "category": "art_source", "intake": "studio_extras",
                     "data_types": "art and audio source, exports, engine content, localisation", "volume": vol,
                     "unit": "creative files", "size": labelled(d, "totals.creative_bytes"),
                     "first": sp.get("first"), "last": sp.get("last"),
                     "pre": Fig(cg.get("share"), cg.get("label") or "estimated") if cg.get("share") is not None else Fig(None, "unknown"),
                     "version": "unknown (a file listing shows the current version only)", "restrictions": flags,
                     "label": vol.label, "metrics": metrics, "measured": True, "tools": set(), "file_dates": True})
    for folder, d in ctx.disks:
        st = d.get("studio") or {}
        slab = _lab((d.get("labels") or {}).get("studio")) or _default_label(d)
        vol = labelled(d, "totals.files_scanned")
        sp = d.get("span") or {}
        rows.append({"system": f"Machine or drive: {short(folder)}", "category": "servers_storage", "intake": "studio_extras",
                     "data_types": "files of every kind, build logs, crash dumps, profiling captures", "volume": vol,
                     "unit": "files", "size": labelled(d, "totals.bytes_scanned", label_keys=("totals.bytes_scanned",)),
                     "first": sp.get("first"), "last": sp.get("last"), "pre": Fig(None, "unknown"),
                     "version": "unknown (a file listing shows the current version only)",
                     "restrictions": [], "label": vol.label, "measured": True, "tools": set(), "disk": True,
                     "metrics": {"builds": Fig(_dig(st, "build_ci.build_logs"), slab),
                                 "crash_reports": Fig(_dig(st, "crash_dumps.dumps"), slab),
                                 "profiling_captures": Fig(_dig(st, "profiling.captures"), slab)}})
    for x in (ctx.systems or {}).get("systems") or []:
        if not isinstance(x, dict) or not x.get("system"):
            continue
        vol = fig_from(x.get("volume"))
        if x.get("size_gb") is not None:
            sg = fig_from(x.get("size_gb"))
            size = Fig(sg.value * GB if sg.value is not None else None, sg.label)
        else:
            size = fig_from(x.get("size_bytes"))
        unit = (x.get("volume") or {}).get("unit") if isinstance(x.get("volume"), dict) else x.get("unit")
        rows.append({"system": str(x["system"]), "category": x.get("category"), "intake": x.get("intake") or "other",
                     "data_types": x.get("data_types") or "unknown", "volume": vol, "unit": unit or "items",
                     "size": size, "first": x.get("first"), "last": x.get("last"),
                     "pre": fig_from(x.get("pre_nov_2022_share")), "version": x.get("version_history") or "unknown",
                     "restrictions": list(x.get("restrictions") or []), "label": x.get("label") or vol.label,
                     "metrics": {k: fig_from(v) for k, v in (x.get("metrics") or {}).items()}, "measured": vol.value is not None,
                     "tools": {t.lower() for t in x.get("tools") or []} | {str(x["system"]).split(" (")[0].split(":")[0].lower()}})
    covered = set()
    for r in rows:
        covered |= r["tools"]
        covered.add(r["system"].lower())

    def is_covered(name):
        parts = [x.strip() for x in name.lower().split(" / ")]
        return any(n in covered or any(n in c for c in covered) for n in parts)
    seen = set()
    for t in (ctx.tools or {}).get("tools") or []:
        if t.get("used") != "yes" or is_covered(t["tool"]) or t["tool"].lower() in seen:
            continue
        seen.add(t["tool"].lower())
        yrs = str(t.get("years") or "")
        m = re.findall(r"(19|20)(\d\d)", yrs)
        first = "".join(m[0]) if m else None
        last = "".join(m[-1]) if m else None
        rows.append({"system": f"{t['tool']} (not measured yet)", "category": None, "intake": "other",
                     "data_types": f"{t.get('category') or 'unknown'} (Tools tab)", "volume": Fig(None, "unknown"),
                     "unit": "", "size": Fig(None, "unknown"), "first": first, "last": last, "pre": Fig(None, "unknown"),
                     "version": "unknown", "restrictions": [], "label": "self_reported", "metrics": {}, "measured": False,
                     "tools": {t["tool"].lower()}, "access": t.get("access")})
    for n, c in ((ctx.conns or {}).get("connectors") or {}).items():
        if (c or {}).get("status") in USED and not is_covered(n) and n.lower() not in seen:
            seen.add(n.lower())
            rows.append({"system": f"{n} (not measured yet)", "category": None, "intake": "other",
                         "data_types": f"{c.get('group') or 'connector'} (connectors check)", "volume": Fig(None, "unknown"),
                         "unit": "", "size": Fig(None, "unknown"), "first": None, "last": None, "pre": Fig(None, "unknown"),
                         "version": "unknown", "restrictions": [], "label": c.get("status").replace("exists_inaccessible", "unknown"),
                         "metrics": {}, "measured": False, "tools": {n.lower()}})
    return rows


def metric(rows, intake, *names, how="sum"):
    """A labelled total of the first metric name present in the rows of one intake section."""
    figs = []
    for r in rows:
        if intake is not None and r["intake"] != intake:
            continue
        if intake is None and names and names[0] == "users" and r["intake"] in ("crm", "erp_finance", "knowledge",
                                                                                   "productivity"):
            continue  # tool seats are not players
        for nm in names:
            if nm in r["metrics"]:
                figs.append(r["metrics"][nm])
                break
    return combine(figs, how=how) if figs else Fig(None, "unknown")


def span_of(rows, intake=None):
    ds = []
    for r in rows:
        if intake and r["intake"] != intake:
            continue
        sp = years_span(r["first"], r["last"])
        if sp:
            ds.append(sp)
    if not ds:
        return None
    return min(a for a, _ in ds), max(b for _, b in ds)


def fmt_span(sp):
    if not sp:
        return "unknown"
    yrs = round((sp[1] - sp[0]).days / 365.25, 1)
    return f"{sp[0].year}-{sp[1].year} ({yrs:g} years)"


def fmt_date(s):
    return s if s else "unknown"


def worst_label(figs):
    labs = [f.label for f in figs if isinstance(f, Fig)]
    if not labs:
        return "unknown"
    known = [x for x in labs if x in LABEL_RANK]
    if not known:
        return "unknown" if "unknown" in labs else labs[0]
    w = max(known, key=lambda x: LABEL_RANK[x])
    return w + (" (some unknown)" if "unknown" in labs else "")


def plain(f, unit=""):
    """A figure without its label marker, for tables with a Label column."""
    if f.value is None:
        return "n/a" if f.label == "not_applicable" else "unknown"
    if unit == "gb":
        g = f.value / GB
        return f"{g:,.1f}" if g >= 0.1 else "<0.1"
    if unit == "pct":
        return f"{f.value * 100:.0f}%" if f.value <= 1 else f"{f.value:.0f}%"
    v = f.value
    s = f"{v:,.1f}" if isinstance(v, float) and not v.is_integer() else f"{int(v):,}"
    return s + (f" ({f.note})" if f.note else "")


def before_finishing(ctx, manifest_text=None):
    """SKILL.md's "Before finishing" list, checked on the workspace: [(number, text, problems)]."""
    out = []
    # 1. unknowns, estimates, partial exports
    p1 = []
    for p in output_files(ctx.out):
        if p.suffix != ".json":
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        probs = []
        walk_numbers(doc, "", probs)
        p1 += [f"{p.relative_to(ctx.out)}: {x}" for x in probs if "0 with label unknown" in x or "estimated without" in x]
    for s in ctx.srcs:
        lab = _lab((s.get("labels") or {}).get("primary_count"))
        if (s.get("estimate") or s.get("mode") == "simple" or s.get("partial")) and lab == "verified":
            p1.append(f"data source {s.get('label')}: a sampled or partial export is labelled verified")
    for r, (lbl, d) in zip(ctx.rows, ctx.codes):
        if (d.get("estimate") or d.get("mode") == "simple") and r["own_loc"].label == "verified":
            p1.append(f"{short(lbl)}: a simple-mode run shows own lines of code as verified")
    out.append((1, "Unknowns are not zeros; estimates are not shown as counts; a partial export is not a studio total.", p1))
    # 2. category statuses and ownership
    p2 = [f"category {k}: no status" for k in CATEGORY_KEYS if ctx.category_status(k) not in STATUSES]
    for pr in (ctx.staff or {}).get("projects") or []:
        if pr.get("ownership") not in OWNERSHIP:
            p2.append(f"project {pr.get('project')}: no ownership flag")
    if ctx.staff is None:
        p2.append("no staff sheet (staff.json): projects and their ownership are not recorded")
    out.append((2, "Every category in section 2 has a status, and every project has an ownership flag.", p2))
    # 3. restrictions flagged
    p3 = []
    client = {pr.get("project") for pr in (ctx.staff or {}).get("projects") or [] if pr.get("ownership") == "client_owned"}
    for r, (lbl, d) in zip(ctx.rows, ctx.codes):
        if r.get("project") in client and _dig(d, "restrictions.ownership") != "client_owned" \
                and _dig(d, "restrictions.flags.client_owned.value") is not True:
            p3.append(f"{short(lbl)}: project {r['project']} is client-owned in the staff sheet but the code result is not flagged")
    allflags = set()
    for k in CATEGORY_KEYS:
        allflags |= set(ctx.category(k).get("restriction_flags") or [])
    for x in (ctx.systems or {}).get("systems") or []:
        allflags |= set((x or {}).get("restrictions") or [])
    raised = {}
    for lbl, d in ctx.codes + ctx.arts + ctx.disks + [(s.get("label"), s) for s in ctx.srcs]:
        for fl, v in (_dig(d, "restrictions.flags") or {}).items():
            if isinstance(v, dict) and v.get("value") is True:
                raised.setdefault(fl, []).append(short(str(lbl)))
    for fl in ("platform_nda", "third_party_middleware", "player_personal_data", "staff_personal_data", "client_owned", "secrets"):
        if fl in raised and fl not in allflags:
            p3.append(f"{fl.replace('_', ' ')} raised by {', '.join(sorted(set(raised[fl])))} but not recorded on any "
                      "category in categories.json")
    need = {"communication": "staff_personal_data", "business_systems": "staff_personal_data",
            "player_support_community": "player_personal_data", "liveops_backend": "player_personal_data"}
    for k, fl in need.items():
        c = ctx.category(k)
        if ctx.category_status(k) in USED and fl not in (c.get("restriction_flags") or []) \
                and "no personal data" not in str(c.get("notes") or "").lower():
            p3.append(f"category {k} is used but has no {fl} flag (or a note saying it holds no personal data)")
    out.append((3, "Client-owned, platform-NDA, middleware and personal data are flagged, not silently counted or dropped.", p3))
    # 4. own code only
    p4 = []
    for r, (lbl, d) in zip(ctx.rows, ctx.codes):
        n = short(lbl)
        if r["own_loc"].value is None and r["own_loc"].label != "not_applicable":
            p4.append(f"{n}: own lines of code not counted (run measure-code in full mode)")
        un = _dig(d, "own_code.unsettled") or {}
        open_items = [k.replace("_", " ") for k, v in un.items() if v]
        if open_items:
            p4.append(f"{n}: script flags not settled with the studio: {', '.join(open_items)}")
        bc = d.get("blueprint_counter") or {}
        inc = sum((v.get("value") or 0) for v in bc.values() if isinstance(v, dict))
        if _dig(d, "engine_content.partial_reason") == "counts incomplete" or inc:
            p4.append(f"{n}: the Blueprint counter flagged LFS pointers, cooked or unreadable assets: counts incomplete")
    if ctx.file_ids["lists"] or len(ctx.rows) > 1:
        shared = {(a, b) for a, b, _ in ctx.commit_ids["shared"]}
        for a, b in sorted(shared):
            if a in ctx.file_ids["missing"] or b in ctx.file_ids["missing"]:
                p4.append(f"{short(a)} and {short(b)} share history but lack own-file id lists, so shared files would be "
                          "counted twice: re-run measure-code with the studio --commit-salt-file")
    out.append((4, "Code figures are own code only (section 8), with Perforce streams counted once, every script flag "
                   "settled, and bought or template Content folders excluded.", p4))
    # 5. Blueprint projects
    p5 = []
    for r in ctx.rows:
        if r["unreal"] and r["blueprints"].value is None and r["blueprints"].label != "not_applicable":
            p5.append(f"{short(r['label'])}: an Unreal project without Blueprint figures (run the Blueprint counter)")
        if r["own_loc"].value == 0 and r["blueprints"].value is None:
            p5.append(f"{short(r['label'])}: 0 lines of code with no Blueprint figures")
    out.append((5, "Blueprint-heavy projects show Blueprints and nodes, never a bare 0 lines of code.", p5))
    # 6. people, not accounts
    p6 = []
    for r, (lbl, d) in zip(ctx.rows, ctx.codes):
        if r["contributors"].value is None and _dig(d, "git.authors_human") is not None:
            p6.append(f"{short(lbl)}: only author accounts are known; merge them into people (measure-code people block)")
    out.append((6, "Contributors are people, not accounts (the same email under two names is one person).", p6))
    # 7. traceable work methods
    p7 = []
    tw = (ctx.traceable or {}).get("workflows") or {}
    for k, w in tw.items():
        if k not in WORKFLOW_KEYS:
            p7.append(f"traceable.json: unknown workflow '{k}'")
        elif isinstance(w, dict) and w.get("value") is not None and not w.get("method"):
            p7.append(f"traceable.json {k}: a count without its method")
        elif isinstance(w, dict) and w.get("value") is not None and w.get("label") not in LABELS:
            p7.append(f"traceable.json {k}: no valid label")
    out.append((7, "Traceable-work counts state their method.", p7))
    # 8. the manifest itself
    p8 = []
    if manifest_text is None and (ctx.out / MANIFEST).exists():
        manifest_text = (ctx.out / MANIFEST).read_text(encoding="utf-8", errors="replace")
    if manifest_text is None:
        p8 = None
    else:
        if not getattr(ctx, "_writing_manifest", False) and not manifest_current(ctx.out):
            p8.append(f"{MANIFEST} is older than the results: run `manifest` again, then `check`")
        for what, bad in (("an email address", EMAIL_RE.search(manifest_text)), ("an absolute path", ABS_PATH_RE.search(manifest_text)),
                          ("a link or remote address", URL_RE.search(manifest_text)),
                          ("something that looks like a credential", find_secret(manifest_text))):
            if bad:
                p8.append(f"{MANIFEST} contains {what}")
        if re.search(r"(?m)^\s*(diff --git|@@ |#include |def |class \w+[:(])", manifest_text):
            p8.append(f"{MANIFEST} seems to hold raw content (code)")
    out.append((8, "The manifest contains no names, raw content or credentials.", p8))
    return out


def print_before_finishing(results):
    print("Before finishing (SKILL.md):")
    failed = 0
    for n, text, probs in results:
        if probs is None:
            print(f"  PENDING {n}. {text} (run `manifest`, then `check` again)")
            continue
        print(f"  {'PASS' if not probs else 'FAIL'}  {n}. {text}")
        for p in probs:
            print(f"        - {p}")
        failed += bool(probs)
    return failed


def next_inputs(ctx, wf, dc, own, intake_unknown=()):
    """The smallest set of next inputs that would improve the numbers, most valuable first."""
    items = []
    years = (ctx.staff or {}).get("years") or []
    unk = [str(y["year"]) for y in years if y.get("label") == "unknown"]
    est = [str(y["year"]) for y in years if y.get("label") in ("estimated", "self_reported")]
    if ctx.staff is None:
        items.append("The filled staff sheet (staff-by-year.xlsx): staff by year, projects and ownership (blocks B and C).")
    elif unk:
        items.append(f"Staff records for {', '.join(unk)} (payroll or HR export): those years are unknown in block B.")
    if est:
        items.append(f"Payroll or HR exports for {', '.join(est)}, to turn estimated or self-reported headcounts into verified ones.")
    if ctx.commit_ids["missing"] and ctx.rows:
        items.append("Commit id lists for " + ", ".join(short(x) for x in ctx.commit_ids["missing"])
                     + ": re-run measure-code with `--commit-salt-file <out>/.state/commit-salt`, so shared history counts once.")
    if len(ctx.commit_ids["groups"]) > 1:
        items.append("One salt for every repo: re-run measure-code with the same `--commit-salt-file` on every repo.")
    for r, (lbl, d) in zip(ctx.rows, ctx.codes):
        un = [k.replace("_", " ") for k, v in (_dig(d, "own_code.unsettled") or {}).items() if v]
        if un:
            items.append(f"Settle {short(lbl)}'s own-code questions with the studio ({', '.join(un)}) and re-run with --settle.")
    nop = [short(lbl) for lbl, d in ctx.codes if not (isinstance(_dig(d, "people.persons"), list) and _dig(d, "people.persons"))]
    if nop and len(ctx.codes) > 1:
        items.append("Hashed people lists for " + ", ".join(nop) + " (for Perforce, the studio's mapping of accounts to "
                     "people), so contributors can be merged across all repos instead of shown as a lower bound.")
    for key, name, *_ in WORKFLOWS:
        f, how = wf[key]
        if f.value is None:
            items.append(f"Traceable work, {name}: {how}.")
    cats = [k for k in CATEGORY_KEYS if ctx.category_status(k) in (None, "unknown")]
    if cats:
        items.append("A status for " + ", ".join(cats) + " (in use or not, and where the data is).")
    inacc = [k for k in CATEGORY_KEYS if ctx.category_status(k) == "exists_inaccessible"]
    if inacc:
        items.append("Read-only access or an admin count for " + ", ".join(inacc) + " (it exists but could not be measured).")
    if ctx.tools and ctx.tools.get("not_sure"):
        items.append("Answers for the tools marked 'Not sure': " + ", ".join(ctx.tools["not_sure"]) + ".")
    unmeasured = [r["system"].replace(" (not measured yet)", "") for r in system_rows(ctx) if not r["measured"]]
    if unmeasured:
        items.append("Counts for systems in use but not measured yet: " + ", ".join(unmeasured[:12])
                     + (f" and {len(unmeasured) - 12} more" if len(unmeasured) > 12 else "") + ".")
    vh = [r["system"] for r in system_rows(ctx) if r["measured"] and str(r["version"]).startswith("unknown")
          and r["category"] in ("design_knowledge", "servers_storage", "art_source")]
    if vh:
        items.append("Whether prior versions are kept and exportable for: " + ", ".join(vh) + ".")
    names = [n for n, c in ((ctx.conns or {}).get("connectors") or {}).items() if (c or {}).get("status") in (None, "unknown")]
    if names:
        items.append("A status for the connectors " + ", ".join(names) + ".")
    if intake_unknown:
        items.append("Buyer intake fields still unknown (admin reports or the tool's analytics page): "
                     + "; ".join(intake_unknown) + ".")
    return items


def cmd_manifest(a):
    out = resolve_out(a)
    if not out.is_dir():
        die(f"{out} is not a folder")
    ctx = Ctx(out)
    L = Labels()
    md = []
    add = md.append
    staff = ctx.staff or {}
    facts = staff.get("studio_facts") or {}
    projs = staff.get("projects") or []
    rows = ctx.rows
    dc = distinct_commits(ctx)
    own = distinct_own_loc(ctx)
    contrib, contrib_how, mp = contributors_total(ctx)
    bps = combine([r["blueprints"] for r in rows])
    bpn = combine([r["blueprint_nodes"] for r in rows])
    sysrows = system_rows(ctx)
    wf = workflow_figs(ctx)
    date = a.date or dt.date.today().isoformat()

    def fact(k):
        f = facts.get(k) or {}
        return Fig(f.get("value"), f.get("label") or "unknown")

    name = fact("studio_name").value
    add("# Studio data assessment" + (f": {name}" if name else ""))
    add("")
    add(f"Written by `studio.py manifest` on {date} from this folder's measure.json files, `staff.json`, `tools.json`, "
        "`categories.json`, `connectors.json`, `systems.json` and `traceable.json`. It is the manifest of SKILL.md "
        "section 6 (blocks A to H), then the counting definitions, the smallest set of next inputs, and a totals-only "
        "appendix. Counts only: no names of people, no raw content, no credentials and no money figures.")
    add("")
    add("**Labels.** Every figure carries one: a plain figure is **verified**, `(est.)` is **estimated** (its method is "
        "stated), `(self)` is **self-reported**, and `unknown` / `n/a` are written out. Unknown is never 0. Tables with a "
        "Label column give the label of the row's main figure.")
    add("")

    # ---------------- A
    add("## A. Studio summary")
    add("")
    bits = []
    founded = fact("founded")
    # years of operation come from dated records (commits, messages, tickets, rows), never file times: copied or stock
    # files carry dates that say nothing about when the studio worked
    spans = span_of([r for r in sysrows if not r.get("disk") and not r.get("file_dates") and r["measured"]])
    if founded.value is not None:
        bits.append(f"Founded in {founded.value}{LABEL_MARK.get(founded.label, '')}"
                    + (f"; its datasets run from {spans[0].isoformat()} to {spans[1].isoformat()}" if spans else "") + ".")
    elif spans:
        bits.append(f"Founding year unknown; its datasets run from {spans[0].isoformat()} to {spans[1].isoformat()}.")
    else:
        bits.append("Operating dates unknown.")
    fn = fact("former_names")
    bits.append(f"Former names: {fn.value if fn.value is not None else 'unknown'}{LABEL_MARK.get(fn.label, '') if fn.value is not None else ''}.")
    he = fact("history_events")
    if he.value:
        bits.append(f"History: {he.value}{LABEL_MARK.get(he.label, '')}.")
    model = [("own IP", "model_own_ip_pct"), ("work-for-hire / co-development", "model_work_for_hire_pct"),
             ("porting", "model_porting_pct"), ("art/QA outsourcing", "model_outsourcing_pct"),
             ("publishing", "model_publishing_pct"), ("live ops", "model_live_ops_pct")]
    mparts = [f"{lbl} {plain(fact(k))}%{LABEL_MARK.get(fact(k).label, '')}" if fact(k).value is not None
              else f"{lbl} unknown" for lbl, k in model]
    bits.append("Studio model: " + ", ".join(mparts) + ".")
    pk, py, cur = fact("peak_headcount"), fact("peak_headcount_year"), fact("current_headcount")
    bits.append(f"Peak headcount {L.fmt(pk)}" + (f" in {py.value}" if py.value is not None else "")
                + f"; current headcount {L.fmt(cur)}.")
    if projs:
        types = {}
        for p in projs:
            types[p.get("type") or "unknown"] = types.get(p.get("type") or "unknown", 0) + 1
        bits.append(f"Projects: {len(projs)} (" + ", ".join(f"{k} {v}" for k, v in sorted(types.items(), key=lambda x: -x[1]))
                    + "; ownership: " + ", ".join(f"{o.replace('_', '-')} {sum(1 for p in projs if p.get('ownership') == o)}"
                                                  for o in OWNERSHIP) + ").")
    else:
        bits.append("Projects: unknown (no staff sheet yet).")
    eng = fact("engines_used")
    bits.append(f"Engines used: {eng.value if eng.value else 'unknown'}{LABEL_MARK.get(eng.label, '') if eng.value else ''}.")
    add(" ".join(bits))
    add("")

    # ---------------- B
    add("## B. Staff by year")
    add("")
    years = staff.get("years") or []
    git_by_year, git_how = {}, None
    if mp:
        git_by_year, git_how = mp[1], "people merged across repos with hashed identities"
    elif rows:
        for r in rows:
            for y, v in r["by_year"].items():
                if isinstance(v, int):
                    git_by_year[y] = max(git_by_year.get(y, 0), v)
        git_how = "per-repo maximum" if len(rows) > 1 else "one repo"
    if years:
        add("| Year | Unique people | Avg full-time | Avg contractor/part-time | US / non-US | Combined avg | Label |")
        add("|---|---|---|---|---|---|---|")
        for y in years:
            def g(k):
                v = y.get(k) or {}
                return Fig(v.get("value"), v.get("label") or "unknown")
            us = [g("full_time_us"), g("contractor_us")]
            non = [g("full_time_non_us"), g("contractor_non_us")]
            usf = Fig(sum(f.value for f in us), us[0].label) if all(f.value is not None for f in us) else Fig(None, "unknown")
            nonf = Fig(sum(f.value for f in non), non[0].label) if all(f.value is not None for f in non) else Fig(None, "unknown")
            avg = g("average_headcount")
            aft, act = g("average_full_time"), g("average_contractor")
            if avg.value is None and aft.value is not None and act.value is not None:
                avg = Fig(round(aft.value + act.value, 2), aft.label)
            yl = f"{y['year']} (year to date)" if y.get("year_to_date") else str(y["year"])
            add(f"| {yl} | {L.fmt(g('unique_people'))} | {L.fmt(aft)} | {L.fmt(act)} | {L.fmt(usf)} / {L.fmt(nonf)} | "
                f"{L.fmt(avg)} | {str(y.get('label', 'unknown')).replace('_', ' ')} |")
        add("")
        add("Unique people count everyone who worked that year (employees, contractors, freelancers and outsourcing-partner "
            "people who worked in the studio's tools); US / non-US splits unique people; averages are person-days / 365. "
            "Source: the studio's staff sheet, which is authoritative for headcount.")
        oy = [str(y["year"]) for y in years if (y.get("outsourced_people") or {}).get("value") is None
              and y.get("label") != "unknown" and (y.get("unique_people") or {}).get("value") is not None]
        if oy:
            add(f"Outsourced headcount not known for {', '.join(oy)}: an outsourcing company is an organisation, so its "
                "people stay unknown rather than guessed.")
    else:
        add("No staff sheet yet (`studio.py sheet`). Every year is unknown.")
    if git_by_year:
        add("")
        add(f"Corroboration from commit history ({git_how}; people, estimated): "
            + ", ".join(f"{y} {v}" for y, v in sorted(git_by_year.items())) + ".")
    add("")

    # ---------------- C
    add("## C. Projects")
    add("")
    if projs:
        add("| Project | Type | Engine + version | Platforms | Status | Dates | Ownership | Label |")
        add("|---|---|---|---|---|---|---|---|")
        for p in projs:
            dates = f"{p.get('start') or 'unknown'} to {p.get('end') or ('now' if p.get('status') in ('live', 'in development') else 'unknown')}"
            own_s = {"own": "own IP", "client_owned": "client-owned (contract to check)", "unclear": "unclear"}.get(
                p.get("ownership"), "unknown")
            add(f"| {p.get('project') or 'unknown'} | {p.get('type') or 'unknown'} | {p.get('engine') or 'unknown'} | "
                f"{p.get('platforms') or 'unknown'} | {p.get('status') or 'unknown'} | {dates} | {own_s} | "
                f"{str(p.get('label') or 'unknown').replace('_', ' ')} |")
        add("")
        add("Project labels are neutral (no real titles); a client is never named. Ownership is recorded, not ruled on.")
    else:
        add("No project list yet (the Projects sheet of the staff sheet).")
    add("")

    # ---------------- D
    add("## D. Systems manifest")
    add("")
    add("One row per platform instance: measured code repos and exports, art libraries and drives, systems measured by "
        "hand (`systems.json`), then tools and connectors the studio uses that nothing has measured yet (kept as rows "
        "marked unknown).")
    add("")
    add("| System | Data types | Volume (count + unit) | Size (GB) | Date range | Pre-Nov-2022 share | Version history "
        "| Restrictions (section 3) | Label |")
    add("|---|---|---|---|---|---|---|---|---|")
    for r in sysrows:
        vol = L.fmt(r["volume"])
        if r["volume"].value is not None and r["unit"]:
            mark = LABEL_MARK.get(r["volume"].label, "")
            vol = (vol[:-len(mark)] if mark and vol.endswith(mark) else vol) + f" {r['unit']}" + mark
        size = plain(r["size"], "gb") + LABEL_MARK.get(r["size"].label, "") if r["size"].value is not None else L.fmt(r["size"])
        if r["size"].value is not None:
            L.count[r["size"].label if r["size"].label in L.count else "unknown"] += 1
        rng = (f"{fmt_date(r['first'])} to {fmt_date(r['last'])}" if r["first"] or r["last"] else "unknown")
        add(f"| {r['system']} | {r['data_types']} | {vol} | {size} | {rng} | {L.fmt(r['pre'], pct=True)} | "
            f"{r['version']} | {', '.join(x.replace('_', ' ') for x in r['restrictions']) or '-'} | "
            f"{str(r['label']).replace('_', ' ')} |")
    add("")
    add("Category status (every category of SKILL.md section 2):")
    add("")
    add("| Category | Status | Tools | Restriction flags |")
    add("|---|---|---|---|")
    tally = {s: 0 for s in STATUSES}
    sheet_sys = staff.get("systems") or {}
    for k, cname, _ in CATEGORIES:
        c = ctx.category(k)
        st = ctx.category_status(k)
        if st in tally:
            tally[st] += 1
        tl = c.get("tools") or (sheet_sys.get(k) or {}).get("tools") or []
        tl = ", ".join(tl) if isinstance(tl, list) else str(tl)
        add(f"| {cname} | {(st or 'NO STATUS').replace('_', ' ')} | {tl or '-'} | "
            f"{', '.join(x.replace('_', ' ') for x in c.get('restriction_flags') or []) or '-'} |")
    add("")
    add("Statuses: " + ", ".join(f"{s.replace('_', ' ')} {n}" for s, n in tally.items()) + ".")
    if ctx.conns:
        groups = {}
        for n, c in (ctx.conns.get("connectors") or {}).items():
            groups.setdefault(c.get("group") or "other", []).append((n, c.get("status") or "no status"))
        add("Connectors check: " + "; ".join(
            f"{g}: " + (", ".join(f"{n} ({st.replace('_', ' ')})" for n, st in groups[g] if st in USED) or "none used")
            + f" ({sum(1 for _, st in groups[g] if st == 'confirmed_not_used')} confirmed not used"
            + (f", unknown: {', '.join(n for n, st in groups[g] if st not in USED + ('confirmed_not_used',))}"
               if any(st not in USED + ("confirmed_not_used",) for _, st in groups[g]) else "") + ")"
            for g in sorted(groups)) + ".")
    if ctx.tools:
        s = ctx.tools.get("summary") or {}
        add(f"Tools tab: {s.get('rows', 0)} tools listed; used {s.get('used', 0)}, not used {s.get('not_used', 0)}, "
            f"not sure {s.get('not_sure', 0)}, blank {s.get('blank', 0)}."
            + (f" Still to ask about: {', '.join(ctx.tools.get('not_sure') or [])}." if ctx.tools.get("not_sure") else ""))
    add("")

    # ---------------- E
    add("## E. Code")
    add("")
    if rows:
        add("| Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits "
            "| Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded |")
        add("|" + "---|" * 16)
        for r in rows:
            proj = short(r["label"]) + (f": {r['project']}" if r.get("project") and r["project"] != short(r["label"]) else "")
            add(f"| {proj} | {r['type'] or 'unknown'} | {r['engine'] or 'unknown'} | {r['vcs'] or 'unknown'} | "
                f"{L.fmt(r['own_loc'])} | {r['primary_language'] or 'unknown'} | {L.fmt(r['blueprints'])} | "
                f"{L.fmt(r['blueprint_nodes'])} | {L.fmt(r['commits'])} | {L.fmt(r['contributors'])} | {L.fmt(r['prs'])} | "
                f"{L.fmt(r['pct_merged'], pct=True)} | {L.fmt(r['source_files'])} | {L.fmt(r['test_files'])} | "
                f"{r['first'] or 'unknown'} / {r['last'] or 'unknown'} | {L.fmt(r['assets_own'])} / {L.fmt(r['assets_excluded'])} |")
        firsts = [r["first"] for r in rows if r["first"]]
        lasts = [r["last"] for r in rows if r["last"]]
        add(f"| **Total** | | | | **{L.fmt(own['distinct'])}** | | **{L.fmt(bps)}** | **{L.fmt(bpn)}** | "
            f"**{L.fmt(dc['distinct'])}** | **{L.fmt(contrib)}** | **{L.fmt(combine([r['prs'] for r in rows]))}** | | "
            f"**{L.fmt(combine([r['source_files'] for r in rows]))}** | **{L.fmt(combine([r['test_files'] for r in rows]))}** | "
            f"{min(firsts) if firsts else 'unknown'} / {max(lasts) if lasts else 'unknown'} | "
            f"{L.fmt(combine([r['assets_own'] for r in rows]))} / {L.fmt(combine([r['assets_excluded'] for r in rows]))} |")
        add("")
        add(f"- **Commits (Total row): {L.fmt(dc['distinct'])} distinct**, the headline; the per-repo sum is "
            f"{L.fmt(dc['sum'])}. How: {dc['how']}.")
        for a_, b_, n_ in dc["shared"]:
            add(f"  - {short(a_)} and {short(b_)} share {n_:,} commits (a fork, copy or mirror): counted once.")
        add(f"- **Own lines of code (Total row): {L.fmt(own['distinct'])}**; the per-repo sum is {L.fmt(own['sum'])}. "
            f"How: {own['how']}" + (f"; {own['dup_loc']:,} lines in files that appear in more than one repo are counted once"
                                    if own.get("dup_loc") else "") + ".")
        add(f"- **Contributors (Total row):** {contrib_how}. Bots are not people.")
        p4 = [(short(lbl), d["perforce"]) for lbl, d in ctx.codes if (d.get("perforce") or {}).get("status") == "counted"]
        for n_, p in p4:
            add(f"- **Perforce ({n_}):** {L.fmt(Fig(p.get('submitted_changes'), p.get('label') or 'verified'))} submitted "
                f"changelists across {p.get('paths')} stream{'s' if p.get('paths') != 1 else ''} or path"
                f"{'s' if p.get('paths') != 1 else ''}, each changelist once (every stream's history added); code counted "
                "once, from the latest working stream.")
        add("- PRs: the total where the hosting service gave it, otherwise merged PRs seen in git history; % merged needs "
            "the service's PR list.")
        add("")
        add("What was excluded and why:")
        add("")
        agg = {}
        for lbl, d in ctx.codes:
            for k, v in (_dig(d, "own_code.excluded") or {}).items():
                if isinstance(v, dict):
                    e = agg.setdefault(k, {"files": 0, "loc": 0, "repos": set()})
                    e["files"] += v.get("files") or 0
                    e["loc"] += v.get("loc") or 0
                    e["repos"].add(short(lbl))
        listed = False
        for k in sorted(agg, key=lambda x: -agg[x]["loc"]):
            e = agg[k]
            add(f"- {EXCLUDED_WHY.get(k, k.replace('_', ' '))}: {e['files']:,} files, {e['loc']:,} lines "
                f"({', '.join(sorted(e['repos']))}).")
            listed = True
        for lbl, d in ctx.codes:
            for x in d.get("excluded") or []:
                add(f"- {short(lbl)}: {x}.")
                listed = True
            cf = _dig(d, "own_code.content_folders") or {}
            if cf.get("template") or cf.get("bought"):
                add(f"- {short(lbl)}: {cf.get('template', 0)} template and {cf.get('bought', 0)} bought top-level Content "
                    "folders, with their Blueprints (settled with the studio).")
                listed = True
        if own.get("dup_loc"):
            add(f"- Shared files across repos (forks and copies): {own['dup_loc']:,} lines counted once.")
            listed = True
        if not listed:
            add("- Nothing listed by the code results yet.")
    else:
        add("No code result yet (measure-code, one folder per repo under `code/`).")
    add("")

    # ---------------- F
    add("## F. Traceable work")
    add("")
    add("| Workflow | Output | Inputs it links to | How to count | Approx. cases |")
    add("|---|---|---|---|---|")
    for key, wname, output, inputs, how in WORKFLOWS:
        f, _ = wf[key]
        add(f"| {wname} | {output} | {inputs} | {how} | {L.fmt(f)} |")
    add("")
    add("Method used for each number (one number per workflow, no ranges):")
    add("")
    for key, wname, *_ in WORKFLOWS:
        f, method = wf[key]
        add(f"- {wname}: " + (f"{plain(f)}, {f.label.replace('_', ' ')}: {method}." if f.value is not None
                               else f"{'n/a' if f.label == 'not_applicable' else 'unknown'}: {method}."))
    add("")

    # ---------------- G
    add("## G. Totals")
    add("")
    add("Totals within each unit only: tickets are never added to files, nor messages to rows.")
    add("")
    measured = [r for r in sysrows if r["measured"]]
    size = combine([r["size"] for r in sysrows])
    unsized = sum(1 for r in sysrows if r["size"].value is None)
    allspan = span_of([r for r in sysrows if not r.get("disk") and not r.get("file_dates") and r["measured"]])
    add("| Total | Value | Notes |")
    add("|---|---|---|")
    add(f"| Systems (rows in block D) | {L.fmt(Fig(len(sysrows), 'verified'))} | {len(measured)} measured, "
        f"{len(sysrows) - len(measured)} in use but not measured yet |")
    sz = (plain(Fig(size.value, size.label), "gb") + LABEL_MARK.get(size.label, "")) if size.value is not None else "unknown"
    L.count[size.label if size.label in L.count else "unknown"] += 1
    add(f"| Total size (GB) | {sz} | " + (f"lower bound: {unsized} of {len(sysrows)} systems unsized" if unsized else "every system sized")
        + "; drives and disks can hold copies of other systems |")
    add(f"| Overall date range | {fmt_span(allspan)} | " + (f"{allspan[0].isoformat()} to {allspan[1].isoformat()}; " if allspan else "")
        + "first dataset start to last dataset end; file dates (disks, drive exports, art) left out |")
    add(f"| Own lines of code | {L.fmt(own['distinct'])} | {own['how']} |")
    add(f"| Blueprints / Blueprint nodes | {L.fmt(bps)} / {L.fmt(bpn)} | own Content folders of Unreal projects |")
    add(f"| Commits (distinct) | {L.fmt(dc['distinct'])} | per-repo sum {L.fmt(dc['sum'])} |")
    add(f"| Contributors (people) | {L.fmt(contrib)} | {contrib_how} |")
    for label_, fig in (("Email messages", metric(sysrows, "productivity", "messages")),
                        ("Chat messages", metric(sysrows, "chat", "messages")),
                        ("Tickets", metric(sysrows, "work_management", "tickets")),
                        ("Wiki and design pages", metric(sysrows, "knowledge", "pages")),
                        ("Database and telemetry records", metric(sysrows, "databases_telemetry", "records")),
                        ("Files on shared drives", metric(sysrows, "productivity", "files"))):
        add(f"| {label_} | {L.fmt(fig)} | one unit |")
    peak = (staff.get("totals") or {}).get("peak_unique_people")
    if peak:
        add(f"| Peak unique people in a year | {L.fmt(Fig(peak.get('value'), peak.get('label') or 'unknown'))} | "
            f"{peak.get('year')}, staff sheet |")
    add("")

    # ---------------- H
    add("## H. Buyer intake summary")
    add("")
    add("One row per item, so any buyer's intake form can be filled from it. `unknown` where not established.")
    add("")
    add("| Section | Field | Value | Label |")
    add("|---|---|---|---|")

    h_unknown = []

    def h(section, field, value, label=None):
        if (isinstance(value, Fig) and value.value is None and value.label == "unknown") or value == "unknown":
            h_unknown.append(f"{section.split(' (')[0]}: {field.lower()}")
        if isinstance(value, Fig):
            L.count[value.label if value.label in L.count else "unknown"] += 1
            label = label or value.label
            value = plain(value)
        elif isinstance(value, tuple):
            label = label or worst_label(list(value))
        if isinstance(label, tuple):
            label = worst_label(list(label)) if label else "unknown"
        add(f"| {section} | {field} | {value} | {str(label or 'unknown').replace('_', ' ')} |")

    def gbfig(f):
        return Fig(round(f.value / GB, 1) if f.value is not None else None, f.label, f.note)

    def years_of(intake):
        sp = span_of(sysrows, intake)
        return (fmt_span(sp), "verified" if sp else "unknown")
    nm = fact("studio_name")
    h("Company", "Name", nm.value or "unknown", nm.label if nm.value else "unknown")
    h("Company", "Date founded", str(founded.value) if founded.value is not None else "unknown", founded.label)
    h("Company", "Contact name and title", "filled in by the studio on the buyer's form (no names in this manifest)",
      "not_applicable")
    h("Company", "Date completed", date, "verified")
    h("Staff by year", "Full-time and contractor or part-time, US / non-US", "see the table below and block B",
      "verified" if years else "unknown")
    h("Productivity suite (M365, Google Workspace)", "Peak active users", metric(sysrows, "productivity", "peak_users", how="max"))
    h("Productivity suite (M365, Google Workspace)", "Current active users", metric(sysrows, "productivity", "current_users", how="max"))
    h("Productivity suite (M365, Google Workspace)", "Mailboxes", metric(sysrows, "productivity", "mailboxes"))
    h("Productivity suite (M365, Google Workspace)", "Mailbox storage (GB)", gbfig(metric(sysrows, "productivity", "mailbox_bytes")))
    h("Productivity suite (M365, Google Workspace)", "Drive storage (GB)", gbfig(metric(sysrows, "productivity", "drive_bytes")))
    h("Productivity suite (M365, Google Workspace)", "Years of use", *years_of("productivity"))
    h("Chat (Slack, Teams, Discord)", "Peak members", metric(sysrows, "chat", "peak_members", "members", how="max"))
    h("Chat (Slack, Teams, Discord)", "Current members", metric(sysrows, "chat", "current_members"))
    h("Chat (Slack, Teams, Discord)", "Channels", metric(sysrows, "chat", "channels"))
    h("Chat (Slack, Teams, Discord)", "Messages", metric(sysrows, "chat", "messages"))
    h("Chat (Slack, Teams, Discord)", "Years", *years_of("chat"))
    h("Work management (Jira and similar)", "Projects", metric(sysrows, "work_management", "projects"))
    h("Work management (Jira and similar)", "Tickets", metric(sysrows, "work_management", "tickets"))
    h("Work management (Jira and similar)", "Years", *years_of("work_management"))
    h("Knowledge (Confluence, Notion)", "Peak users", metric(sysrows, "knowledge", "peak_users", how="max"))
    h("Knowledge (Confluence, Notion)", "Current users", metric(sysrows, "knowledge", "current_users", how="max"))
    h("Knowledge (Confluence, Notion)", "Spaces", metric(sysrows, "knowledge", "spaces"))
    h("Knowledge (Confluence, Notion)", "Pages", metric(sysrows, "knowledge", "pages"))
    for f_ in ("users", "contacts", "companies", "deals"):
        h("CRM", f_.capitalize(), metric(sysrows, "crm", f_))
    h("IT service desk", "Tickets", metric(sysrows, "it_service_desk", "tickets"))
    h("IT service desk", "Years", *years_of("it_service_desk"))
    h("ERP / finance", "Users", metric(sysrows, "erp_finance", "users"))
    h("ERP / finance", "Transactions", metric(sysrows, "erp_finance", "transactions"))
    h("HR system", "Historical employee records", metric(sysrows, "hr", "employee_records"))
    h("Databases & telemetry", "Databases", metric(sysrows, "databases_telemetry", "databases"))
    h("Databases & telemetry", "Records", metric(sysrows, "databases_telemetry", "records"))
    h("Databases & telemetry", "Queries or events", metric(sysrows, "databases_telemetry", "events"))
    for r in rows:
        figs = (r["contributors"], r["own_loc"], r["blueprints"], r["blueprint_nodes"])
        h("Codebase", short(r["label"]),
          f"platform {r['vcs'] or 'unknown'}; engine {r['engine'] or 'unknown'}; contributors {L.fmt(r['contributors'])}; "
          f"own LOC {L.fmt(r['own_loc'])}; Blueprints {L.fmt(r['blueprints'])}, nodes {L.fmt(r['blueprint_nodes'])}", figs)
    if not rows:
        h("Codebase", "Repos", Fig(None, "unknown"))
    p4c = combine([r["metrics"]["changelists"] for r in sysrows if "changelists" in r["metrics"]]) \
        if any("changelists" in r["metrics"] for r in sysrows) else Fig(None, "unknown")
    p4s = combine([r["size"] for r in sysrows if "perforce" in r["system"].lower()]) \
        if any("perforce" in r["system"].lower() for r in sysrows) else Fig(None, "unknown")
    h("Studio extras", "Perforce changelists", p4c)
    h("Studio extras", "Perforce size (GB)", gbfig(p4s))
    for f_, keys in (("Builds (CI history or build logs)", ("builds",)), ("Crash reports", ("crash_reports",)),
                     ("Profiling captures", ("profiling_captures",)), ("Art source files", ("art_source_files",)),
                     ("Audio source files", ("audio_source_files",))):
        figs = [r["metrics"][k] for r in sysrows if not r.get("disk") for k in keys
                if k in r["metrics"] and r["metrics"][k].value is not None]
        if not figs:  # build logs and dumps found on disks only when no system history was counted
            figs = [r["metrics"][k] for r in sysrows if r.get("disk") for k in keys if k in r["metrics"]]
        h("Studio extras", f_, combine(figs) if figs else Fig(None, "unknown"))
    known_wf = [(n_, wf[k][0]) for k, n_, *_ in WORKFLOWS if wf[k][0].value is not None]
    h("Studio extras", "Traceable-work counts (block F)",
      "; ".join(f"{n_} {L.fmt(f)}" for n_, f in known_wf) or "unknown", tuple(f for _, f in known_wf) or "unknown")
    restr = sorted({x for r in sysrows for x in r["restrictions"]} | {x for k in CATEGORY_KEYS for x in ctx.category(k).get("restriction_flags") or []})
    est = L.count["estimated"]
    notes = []
    if he.value:
        notes.append(f"history: {he.value}")
    if restr:
        notes.append("restrictions recorded: " + ", ".join(x.replace("_", " ") for x in restr))
    unk_years = [str(y["year"]) for y in years if y.get("label") == "unknown"]
    if unk_years:
        notes.append("staff unknown for " + ", ".join(unk_years))
    notes.append(f"estimated figures are marked (est.) and their methods stated ({est} so far in this manifest)")
    h("Notes", "Caveats, migrations, restrictions, estimates", "; ".join(notes), "not_applicable")
    add("")
    if years:
        yl = [y for y in years]
        add("Staff by year for the intake form (unique people in each group):")
        add("")
        add("| Group | " + " | ".join(str(y["year"]) for y in yl) + " |")
        add("|---|" + "---|" * len(yl))
        for k, gname in (("full_time_us", "Full-time US"), ("full_time_non_us", "Full-time non-US"),
                         ("contractor_us", "Contractor or part-time US"), ("contractor_non_us", "Contractor or part-time non-US")):
            add(f"| {gname} | " + " | ".join(L.fmt(Fig((y.get(k) or {}).get('value'), (y.get(k) or {}).get('label') or 'unknown'))
                                              for y in yl) + " |")
        add("")

    # ---------------- definitions
    c25, c22 = dc.get("cutoffs") or ("2025-01-01", "2022-11-30")
    add("## Counting definitions")
    add("")
    for line in [
        "**Unique people (year):** everyone who worked that year, employees, contractors, freelancers and outsourcing-partner people working in the studio's tools; one person with several accounts counts once; bots, client observers and publisher accounts are not staff.",
        "**Average headcount:** person-days worked in the year / 365 (one person for six months = 1 unique person, about 0.5 average). The current year is year to date.",
        "**Own lines of code:** non-blank lines (comments included) in code files, after the section 8 exclusions (engine source, third-party plugins, bought or template content, build rules, vendored and generated code, files with another company's copyright header); a file whose content appears twice, in one repo or across repos, counts once.",
        "**Blueprints and Blueprint nodes:** own Blueprint assets and their graph nodes from the Blueprint counter (identical Blueprints once), the stand-in for lines of code in Unreal projects; plugins and bought or template Content folders excluded.",
        f"**Commits (distinct):** commits and Perforce changelists in the measured history; a commit present in several repos (a fork, copy, mirror or stream) counts once, matched on salted hashed ids (`commits.sha256.txt`). The per-repo sum is shown next to it. Pre-2025 = before {c25}; pre-Nov-2022 (pre-ChatGPT) = before {c22}.",
        "**Contributors (people):** commit authors without bots or agents, merged on email, GitHub login and normalised name, and across repos on hashed identities; people, not accounts.",
        "**Volumes:** each system reports its own unit (messages, tickets, pages, rows, files, changelists); units are never added together. GB = 10^9 bytes.",
        "**Pre-Nov-2022 share:** the share of a system's dated items before 2022-11-30, which buyers treat as proof of human work.",
        "**Years of operation / date range:** from the first dataset's start to the last dataset's end; file dates (disks, drive and folder exports, art libraries) are left out: copied or stock files say nothing about when the studio worked.",
        "**Traceable work:** finished cases whose output and inputs can be linked (block F); bug to fix = resolved bug tickets whose key a commit message names, matched on hashed keys.",
        "**Labels:** verified = measured within the stated scope; estimated = calculated from a sample or assumption (method stated); self-reported = told, not measured; unknown = not established (never 0); n/a = not applicable.",
    ]:
        add(f"- {line}")
    add("")

    # ---------------- next inputs
    add("## The smallest set of next inputs that would improve the numbers")
    add("")
    items = next_inputs(ctx, wf, dc, own, h_unknown)
    if items:
        for i, x in enumerate(items, 1):
            add(f"{i}. {x}")
    else:
        add("Nothing open: every block is established.")
    add("")

    # ---------------- appendix
    add("## Appendix: totals only, by repo and by system")
    add("")
    add("The same studio's figures with no per-project split: headline totals, communications, files and one row per "
        "repo (neutral labels).")
    add("")
    add("| Item | Value | Notes |")
    add("|---|---|---|")
    add(f"| Repos | {L.fmt(Fig(len(rows), 'verified'))} | code results in this folder |")
    add(f"| Commits (distinct) | {L.fmt(dc['distinct'])} | per-repo sum {L.fmt(dc['sum'])} |")
    add(f"| Commits before {c25} | {L.fmt(dc['pre_2025'])} | distinct |")
    add(f"| Commits before {c22} (pre-ChatGPT) | {L.fmt(dc['pre_chatgpt'])} | distinct |")
    add(f"| Own lines of code | {L.fmt(own['distinct'])} | SKILL.md section 8 rules; shared files once |")
    add(f"| Blueprints / Blueprint nodes | {L.fmt(bps)} / {L.fmt(bpn)} | Unreal projects only |")
    add(f"| Contributors (people) | {L.fmt(contrib)} | {contrib_how} |")
    if allspan:
        yrs = round((allspan[1] - allspan[0]).days / 365.25, 1)
        ends = [r for r in sysrows if r["measured"] and not r.get("disk") and years_span(r["first"], r["last"])]
        r0 = min(ends, key=lambda r: years_span(r["first"], r["last"])[0])
        r1 = max(ends, key=lambda r: years_span(r["first"], r["last"])[1])
        lab = max((str(r0["label"]), str(r1["label"])), key=lambda x: LABEL_RANK.get(x, 2))
        lab = lab if lab in LABEL_RANK else "estimated"
        add(f"| Years of operation | {L.fmt(Fig(yrs, lab))} | {allspan[0].isoformat()} to {allspan[1].isoformat()}: first "
            "dataset start to last dataset end |")
    else:
        add(f"| Years of operation | {L.fmt(Fig(None, 'unknown'))} | no dated dataset yet |")
    add(f"| Installs / users | {L.fmt(metric(sysrows, None, 'installs'))} / {L.fmt(metric(sysrows, None, 'users'))} | "
        "separate units; installs summed across stores and analytics, users from analytics |")
    add("")
    add("Communications (totals per system type):")
    add("")
    add("| System type | Systems | Containers | Messages |")
    add("|---|---|---|---|")
    em = [r for r in sysrows if r["intake"] == "productivity" and "mailboxes" in r["metrics"]]
    ch = [r for r in sysrows if r["intake"] == "chat"]
    add(f"| Email | {len(em)} | {L.fmt(metric(sysrows, 'productivity', 'mailboxes'))} mailboxes | "
        f"{L.fmt(metric(sysrows, 'productivity', 'messages'))} |")
    add(f"| Chat | {len(ch)} | {L.fmt(metric(sysrows, 'chat', 'channels'))} channels | {L.fmt(metric(sysrows, 'chat', 'messages'))} |")
    add("| Meetings | none measured | unknown | unknown |")
    add("")
    add("Files (shared drives, NAS, disks):")
    add("")
    add("| Where | Files | Size (GB) |")
    add("|---|---|---|")
    frows = [r for r in sysrows if r["category"] == "servers_storage" or r["system"].startswith("Art and audio")]
    for r in frows:
        sz_ = (plain(r["size"], "gb") + LABEL_MARK.get(r["size"].label, "")) if r["size"].value is not None else "unknown"
        add(f"| {r['system']} | {L.fmt(r['volume'])} | {sz_} |")
    if not frows:
        add("| none measured | unknown | unknown |")
    add("")
    add("Code repos:")
    add("")
    add("| Repo | Engine / language | Own LOC | Commits | Contributors (people) | First / last commit | Pre-2025 share "
        "| Blueprints / nodes |")
    add("|---|---|---|---|---|---|---|---|")
    for r in rows:
        share = (Fig(r["pre_2025"].value / r["commits"].value, r["pre_2025"].label)
                 if r["pre_2025"].value is not None and r["commits"].value else Fig(None, "unknown"))
        add(f"| {short(r['label'])} | {r['engine'] or 'unknown'} / {r['primary_language'] or 'unknown'} | {L.fmt(r['own_loc'])} | "
            f"{L.fmt(r['commits'])} | {L.fmt(r['contributors'])} | {r['first'] or 'unknown'} / {r['last'] or 'unknown'} | "
            f"{L.fmt(share, pct=True)} | {L.fmt(r['blueprints'])} / {L.fmt(r['blueprint_nodes'])} |")
    if rows:
        add(f"| **Total** | | **{L.fmt(own['distinct'])}** | **{L.fmt(dc['distinct'])}** (distinct) | **{L.fmt(contrib)}** | | "
            f"{L.fmt(Fig(dc['pre_2025'].value / dc['distinct'].value, dc['pre_2025'].label) if dc['pre_2025'].value is not None and dc['distinct'].value else Fig(None, 'unknown'), pct=True)} | "
            f"**{L.fmt(bps)}** / **{L.fmt(bpn)}** |")
    add("")
    add("Labels on the figures in this manifest: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in L.count.items()) + ".")
    add("")

    text = "\n".join(md) + "\n"
    dest = out / MANIFEST
    text += f"\n<!-- manifest inputs: {inputs_digest(out)} -->\n"
    dest.write_text(text, encoding="utf-8")
    print(f"wrote {dest}: {len(rows)} repos, {len(ctx.srcs)} data sources, {len(ctx.arts)} art, {len(ctx.disks)} disk, "
          f"{len(sysrows)} systems")
    failed = print_before_finishing(before_finishing(ctx, text))
    if failed:
        print(f"{failed} 'Before finishing' check(s) fail: fix them, then run `manifest` again")
    print("next: python3 <skill-dir>/scripts/studio.py check " + str(out) + ", then bundle")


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
        if p.name in (DASHBOARD_FILE, PROGRESS_FILE):
            skipped.append((rel, "local dashboard file: never sent"))
            continue
        if p.name in ("settle.json", "settle.example.json") or "draft" in p.name.lower():
            skipped.append((rel, "working file (settling decisions or a draft): holds repo paths or unchecked text, never sent"))
            continue
        if p.name == "drift.json":
            import hashlib
            mj = p.parent / "measure.json"
            try:
                prev = (json.loads(p.read_text(encoding="utf-8")).get("previous") or {}).get("file_sha256")
                cur = hashlib.sha256(mj.read_bytes()).hexdigest() if mj.exists() else None
            except (OSError, ValueError, AttributeError):
                prev, cur = None, "x"
            if prev != cur:
                skipped.append((rel, "drift check of an earlier result that was re-measured since"))
                continue
        if p.name in ("drift-table.md", "drift-table.csv"):
            newest = max([x.stat().st_mtime for x in out.glob("code/*/drift.json")] +
                         [x.stat().st_mtime for x in out.glob("code/*/measure.json")] + [0])
            if p.stat().st_mtime < newest:
                skipped.append((rel, "drift table older than the results: rebuild it with drift_check.py --table"))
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
        if p.suffix == ".txt" and p.name != "dream.txt" and p.name not in ID_FILES:
            skipped.append((rel, "text file"))
            continue
        if p.stat().st_size > (200 if p.name in ID_FILES else 20) * 1024 * 1024:
            skipped.append((rel, "larger than 20 MB"))
            continue
        picked.append(rel)
    return picked, skipped


BUNDLE_MANIFEST = "bundle-manifest.json"


def cmd_bundle(a):
    out = resolve_out(a)
    if not out.is_dir():
        die(f"{out} is not a folder")
    if not manifest_current(out):
        die(f"bundle not written: {MANIFEST} is missing or older than the results; run `studio.py manifest`, "
            "then `studio.py check`, then `bundle`")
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
    import hashlib
    man = {"schema": SCHEMA, "kind": "bundle_manifest",
           "files": {rel.as_posix(): hashlib.sha256((out / rel).read_bytes()).hexdigest() for rel in picked}}
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in picked:
            z.write(out / rel, rel.as_posix())
        z.writestr(BUNDLE_MANIFEST, json.dumps(man, indent=1, sort_keys=True))
    print(f"wrote {zpath}  ({len(picked)} files)")
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            print(f"  {info.file_size:>10}  {info.filename}")
    if skipped:
        print(f"left out {len(skipped)} file(s):")
        for rel, why in skipped:
            print(f"  - {rel}  ({why})")
    print("send this zip plus the filled staff sheet")


# ---------------------------------------------------------------- progress and the local dashboard

RUN_STEPS = [
    (0, "Update the skills and find every repo"),
    (1, "Set up the workspace"),
    (2, "Staff sheet"),
    (3, "Machines and drives"),
    (4, "Code"),
    (5, "Data exports and connectors"),
    (6, "Art, audio and engine content"),
    (7, "Connectors check and categories"),
    (8, "Check"),
    (9, "Manifest"),
    (10, "Bundle"),
]
PROGRESS_FILE = "progress.json"
DASHBOARD_FILE = "dashboard.html"
EXPORT_HOWTO = {
    "figma": "In each team, open every file you own and use File > Save local copy (.fig); or ask an admin for a bulk export.",
    "canva": "In Canva, select designs in Projects and download them (PDF or PNG); teams can bulk-download from the Projects view.",
    "notion": "Settings > Workspace > Export all workspace content (Markdown & CSV, include subpages and files).",
    "slack": "Workspace settings > Import/Export Data > Export (an owner or admin can export public channels; Business+ can export all).",
    "discord": "Use a server export tool you trust, or Settings > Privacy > Request all of my data for your own messages.",
    "jira": "Settings > System > Backup manager > Create backup for cloud (with attachments), then download it.",
    "confluence": "Settings > Backup and restore > Create backup (include attachments), then download it.",
    "trello": "Board menu > More > Print, export and share > Export as JSON, for each board (or an admin workspace export).",
    "clickup": "Settings > Workspace > Export (CSV of tasks); download docs from each Doc's menu.",
    "google drive": "Google Takeout (takeout.google.com): pick Drive, then download the archive.",
    "google workspace": "Admin console > Data > Data export: export all users' data (an admin needs to start it).",
    "gmail": "Google Takeout: pick Mail; you get an .mbox file per account.",
    "microsoft 365": "Purview / eDiscovery export for mail (PST) and OneDrive/SharePoint, or ask your admin.",
    "miro": "Board menu > Export (PDF or image) for each board; Enterprise admins can export all boards.",
    "asana": "Project menu > Export/Print > JSON or CSV, for each project (admins can export the organisation).",
    "linear": "Settings > Workspace > Import/Export > Export to CSV.",
    "github issues": "Use the gh CLI or the repository's Settings > Export (or the migration API) to download issues and pull requests.",
    "gitlab issues": "Project > Settings > General > Export project, then download the archive.",
    "google play console": "Download reports > Statistics: copy the Cloud Storage URI and give it to the agent (it can copy the reports read-only).",
    "play console": "Download reports > Statistics: copy the Cloud Storage URI and give it to the agent (it can copy the reports read-only).",
    "app store connect": "Sales and Trends / App Analytics: export reports for each app, or create a read-only API key for the agent.",
    "steam": "Steamworks > Sales and activation reports and Wishlist reports: download the CSVs.",
    "firebase": "Link Analytics to BigQuery, or export Firestore/Realtime Database from the console; give the agent read-only access.",
    "mixpanel": "Project settings > Export, or a read-only service account for the agent (raw event export API).",
    "google analytics": "Link GA4 to BigQuery, or export reports from Explore; give the agent read-only (Viewer) access.",
    "ga4": "Link GA4 to BigQuery, or export reports from Explore; give the agent read-only (Viewer) access.",
    "sentry": "Settings > Data export, or a read-only auth token for the agent.",
    "unity analytics": "Unity Dashboard > Analytics > Data Explorer export, or raw data export if enabled.",
    "perforce": "Give the agent a read-only login to the server; it counts changelists without downloading files.",
}
EXPORT_FALLBACK = "Use the tool's export or admin download; ask the agent if you're unsure."
EXPORT_HOWTO.update({
    "whatsapp": "In each company group: menu > More > Export chat (without media is fine). Save the files.",
    "instagram": "Settings > Your activity > Download your information (JSON) for the company account.",
    "telegram": "Telegram Desktop > Settings > Advanced > Export Telegram data; pick the company groups and channels.",
    "microsoft teams": "Ask your admin for a Purview / eDiscovery export of team channels.",
    "google chat": "Google Takeout (or the Admin console data export): pick Google Chat.",
    "zoom": "Zoom web > Recordings and Reports > download cloud recordings, transcripts and usage reports.",
    "outlook / exchange online": "Export each mailbox to PST (Outlook > File > Open & Export), or ask your admin.",
    "youtube analytics": "YouTube Studio > Analytics > Advanced mode > Export (CSV), for the whole channel lifetime.",
    "youtube": "YouTube Studio > Analytics > Advanced mode > Export (CSV), for the whole channel lifetime.",
    "linkedin": "Company page admin > Analytics > Export, for followers, visitors and updates.",
})
# Why each kind of data matters, in plain words for the person filling it in (each line 18 words or fewer).
WHY_CHAT = "Team chat shows how the game was really made: decisions, bugs, playtests. Buyers value it highly."
WHY_SOCIAL = "Community and marketing history: what players saw and how they reacted."
WHY_TASKS = "Tasks and bugs link to code changes, one of the most valuable things a buyer gets."
WHY_DESIGN = "Design history behind the game's screens, art and ideas."
WHY_DOCS = "Design docs and decisions explain why the game is built the way it is."
WHY_PLAYERS = "Real player numbers and crashes prove the game shipped and was played."
WHY_EMAIL = "Email holds the studio's history with partners, platforms, publishers and players."
WHY_CODE = "Code history is the core of the assessment; every commit and branch counts."
WHY_MEET = "Meeting recordings and notes capture decisions nobody wrote down elsewhere."
PERSONAL_NOTE = "Only company groups and channels; it's counted here, never sent."
TOOL_WHY = {
    **{k: ("high", WHY_CHAT) for k in ("slack", "discord", "whatsapp", "telegram", "microsoft teams", "teams", "google chat",
                                         "facebook messenger", "mattermost", "rocket.chat", "zulip", "lark")},
    **{k: ("medium", WHY_SOCIAL) for k in ("instagram", "youtube", "youtube analytics", "tiktok", "x", "twitter", "x / twitter",
                                             "facebook", "reddit", "linkedin", "twitch")},
    **{k: ("high", WHY_TASKS) for k in ("jira", "trello", "clickup", "linear", "asana", "github issues", "gitlab issues",
                                          "azure devops", "monday.com", "youtrack", "shortcut", "hacknplan")},
    **{k: ("medium", WHY_DESIGN) for k in ("figma", "canva", "miro", "adobe xd", "sketch", "figjam")},
    **{k: ("medium", WHY_DOCS) for k in ("notion", "confluence", "google drive", "google docs", "dropbox", "onedrive", "box",
                                           "coda", "obsidian")},
    **{k: ("high", WHY_PLAYERS) for k in ("google play console", "play console", "app store connect", "steam", "firebase", "ga4",
                                            "google analytics", "mixpanel", "sentry", "unity analytics", "gameanalytics",
                                            "amplitude", "crashlytics", "playfab", "appsflyer", "adjust")},
    **{k: ("medium", WHY_EMAIL) for k in ("gmail", "outlook / exchange online", "outlook", "microsoft 365", "google workspace",
                                            "zoho mail", "self-hosted email")},
    **{k: ("high", WHY_CODE) for k in ("perforce", "github", "gitlab", "bitbucket", "plastic scm", "svn")},
    **{k: ("low", WHY_MEET) for k in ("zoom", "google meet", "loom")},
}
PERSONAL_CHAT = {"whatsapp", "instagram", "telegram", "discord", "facebook messenger"}
CATEGORY_WHY = {
    "messaging": ("high", WHY_CHAT), "project management": ("high", WHY_TASKS), "code management": ("high", WHY_CODE),
    "analytics": ("high", WHY_PLAYERS), "stores": ("high", WHY_PLAYERS), "design": ("medium", WHY_DESIGN),
    "document storage": ("medium", WHY_DOCS), "emailing": ("medium", WHY_EMAIL), "support": ("medium",
    "Player support tickets show real problems players hit and how the team fixed them."),
    "infra & databases": ("medium", "Backend data shows how the live game ran: players, matches, economies."),
    "crm": ("low", "Customer and partner records add business context to the studio's history."),
    "automation": ("low", "Automations show how the studio's work was wired together."),
    "finance": ("low", "Finance tools are listed only; their data is usually held back."),
}
WHY_FALLBACK = ("low", "Any record of how the studio worked adds context for a buyer.")
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def tool_why(name, category=None):
    """Priority and one plain line on why a tool's data matters: by tool name, then by sheet category."""
    key = str(name or "").lower().strip()
    hit = TOOL_WHY.get(key) or TOOL_WHY.get(key.split(" (")[0].strip())
    if not hit:
        hit = CATEGORY_WHY.get(str(category or "").lower().strip(), WHY_FALLBACK)
    pri, why = hit
    if key in PERSONAL_CHAT or key.split(" (")[0].strip() in PERSONAL_CHAT:
        why = why + " " + PERSONAL_NOTE
    return pri, why


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-") or "tool"


def load_progress(out):
    p = out / PROGRESS_FILE
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        d = {}
    d.setdefault("steps", {})
    d.setdefault("confirmed", [])
    return d


def cmd_progress(a):
    out = resolve_out(a)
    if not out.is_dir():
        die(f"{out} is not a folder")
    d = load_progress(out)
    if a.step is not None:
        if a.step not in [n for n, _ in RUN_STEPS]:
            die("--step must be 0 to 10")
        d["steps"][str(a.step)] = a.status or "done"
    for t in a.confirm or []:
        if t not in d["confirmed"]:
            d["confirmed"].append(t)
    if a.sheet:
        d["sheet_path"] = str(Path(a.sheet).expanduser().resolve())
    write_json(out / PROGRESS_FILE, d)
    print(f"updated {out / PROGRESS_FILE}")


def _check_report(out):
    """(passes, error lines) of `check`, without printing."""
    import contextlib
    buf = io.StringIO()
    ok = False
    try:
        with contextlib.redirect_stdout(buf):
            cmd_check(argparse.Namespace(out=str(out)))
        ok = True
    except SystemExit as e:
        ok = e.code in (0, None)
    except Exception:
        ok = False
    errs = [ln[len("ERROR: "):] for ln in buf.getvalue().splitlines() if ln.startswith("ERROR: ")]
    _check_report.only_manifest_missing = (not ok) and "check NOT FINISHED" in buf.getvalue()
    return ok, errs


def _check_passes(out):
    return _check_report(out)[0]


def _nonempty_dir(p):
    """A folder holding at least one real file (dotfiles such as .DS_Store and empty files do not count)."""
    try:
        return p.is_dir() and any(x.is_file() and not any(part.startswith(".") for part in x.relative_to(p).parts)
                                  and x.stat().st_size > 0 for x in p.rglob("*"))
    except OSError:
        return False


CODE_HOSTS = {"github", "gitlab", "bitbucket", "azure-devops", "azure-repos", "gitea", "codeberg", "git", "perforce",
              "helix-core", "plastic-scm", "unity-version-control", "svn", "subversion"}
SUITE_PARTS = {"google-workspace": {"mbox", "files"}, "microsoft-365": {"mbox", "files", "teams"},
               "office-365": {"mbox", "files", "teams"}}
SUITE_COVERED_BY = set(SUITE_PARTS)
SOURCE_ALIASES = {"gmail": "mbox", "outlook": "mbox", "email": "mbox", "google-drive": "files", "dropbox": "files",
                  "onedrive": "files", "box": "files", "sharepoint": "files", "mysql": "sql", "postgresql": "sql",
                  "postgres": "sql", "google-bigquery": "bigquery", "microsoft-teams": "teams"}


def _bundle_fresh(out, bundle):
    """The bundle holds exactly the files it would hold now, byte for byte (compared by content hash against the
    bundle's own manifest, not by file times, so a copied old zip does not count as fresh)."""
    import hashlib
    try:
        picked, _ = bundle_candidates(out)
        with zipfile.ZipFile(bundle) as z:
            man = json.loads(z.read(BUNDLE_MANIFEST).decode("utf-8"))
        files = man.get("files") if isinstance(man, dict) else None
        if not isinstance(files, dict):
            return False
        now = {rel.as_posix(): hashlib.sha256((out / rel).read_bytes()).hexdigest() for rel in picked}
        return now == files
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, UnicodeDecodeError):
        return False


def dashboard_state(out):
    prog = load_progress(out)
    m = load_measures(out)
    tools_doc = {}
    try:
        tools_doc = json.loads((out / "tools.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        pass
    staff = None
    try:
        staff = json.loads((out / "staff.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        pass
    cats = {}
    try:
        cats = json.loads((out / "categories.json").read_text(encoding="utf-8")).get("categories", {})
    except (OSError, ValueError, UnicodeDecodeError):
        pass
    bundles = sorted(out.glob("studio-bundle-*.zip"), key=lambda p: p.stat().st_mtime)
    passes, errs = _check_report(out) if (out / "categories.json").exists() else (False, [])
    fresh = bool(bundles) and _bundle_fresh(out, bundles[-1])
    conf0 = set(prog["confirmed"])
    kind_ok = lambda k: not any(e_.startswith(k + "/") for e_ in errs)
    manifest = out / "studio-data-assessment.md"
    auto = {
        1: (out / "categories.json").exists(),
        2: staff is not None and (staff.get("validation") or {}).get("ok", True),
        3: bool(m["disk"]) and "drives" in conf0,           # the user said there are no more drives
        4: bool(m["code"]) and kind_ok("code"),              # every repo passes the code checks
        5: bool(m["data"]) and kind_ok("data"),
        6: bool(m["art"]) and kind_ok("art"),
        7: bool(cats) and all((c or {}).get("status") for c in cats.values()),
        8: passes or getattr(_check_report, "only_manifest_missing", False),
        9: manifest_current(out) and passes,
        10: fresh and passes,
    }
    steps = []
    for n, title in RUN_STEPS:
        st = prog["steps"].get(str(n))
        if n in auto and n != 0:
            # a step the files can judge is done only when its own check passes, whatever was recorded
            st = "done" if auto[n] else ("running" if st in ("done", "running") else "waiting")
        elif st not in ("done", "running"):
            st = "waiting"
        steps.append((n, title, st))
    data_srcs = set()
    for lbl_, d_ in m["data"]:
        items = [d_] + [x for x in (d_.get("sources") or []) if isinstance(x, dict)]
        for it in items:  # one file per source (older) or one file with a sources list (measure-data 0.4+)
            for v_ in (it.get("source"), it.get("source_type"), it.get("tool_name")):
                if isinstance(v_, str) and v_:
                    data_srcs.add(slug(v_))
        data_srcs.add(slug(lbl_.split("/")[-1]))
    if {"mbox", "files"} & data_srcs:  # a suite is covered once its mail or drive export is measured
        data_srcs.update(SUITE_COVERED_BY & {k for k, v in SUITE_PARTS.items() if v & data_srcs})
    tools = [t for t in (tools_doc.get("tools") or []) if isinstance(t, dict)]
    found_tools = {"measured": 0, "waiting": 0, "not_used": 0, "unknown": 0}
    export_todo = []
    for t in tools:
        u = t.get("used")
        if u == "no":
            found_tools["not_used"] += 1
            continue
        if u != "yes":
            found_tools["unknown"] += 1
            continue
        name = str(t.get("tool") or "")
        sl = slug(name)
        names_ = {slug(x) for x in name.split("/") if x.strip()} | {sl}
        covered = (_nonempty_dir(out / "exports" / sl)
                   or any(n_ in data_srcs or SOURCE_ALIASES.get(n_) in data_srcs for n_ in names_)
                   or (bool(m["code"]) and any(n_ in CODE_HOSTS for n_ in names_)))
        if covered:
            found_tools["measured"] += 1
        else:
            found_tools["waiting"] += 1
            export_todo.append((name, t.get("category")))
    todos = []
    conf = set(prog["confirmed"])

    def add(tid, title, how, done=False, priority="medium", why=None):
        todos.append({"id": tid, "title": title, "how": how, "done": done or tid in conf, "priority": priority, "why": why})
    sheet_path = prog.get("sheet_path")
    sheet_why = "The sheet tells the agent which tools and people to count; without it, most data is missed."
    if staff is None:
        add("sheet", "Fill in the studio sheet",
            "Open the sheet, go through each tab: staff per year as numbers (no names), the tools you used, projects "
            "and studio facts. Tell the agent when you're done.", priority="high", why=sheet_why)
    else:
        ok = (staff.get("validation") or {}).get("ok", True)
        add("sheet", "Fill in the studio sheet" + ("" if ok else " (the agent found problems to fix)"),
            "Read in. If you change it, tell the agent to read it again.", done=ok, priority="high", why=sheet_why)
    add("drives", f"Connect every drive and machine that holds studio data ({len(m['disk'])} measured so far)",
        "External disks, backup drives, NAS shares, old laptops. Plug them in or tell the agent where they are; "
        "it measures each one read-only. Tell the agent when there are no more.", done="drives" in conf, priority="high",
        why="Most source files and art live on drives; nothing on an unconnected drive gets counted.")
    code_docs = [d for _, d in m["code"]]
    sync_bad = sum(1 for d in code_docs if (d.get("sync") or {}).get("status") in ("failed", "partly_fetched"))
    add("git", "Sign in to every place your code is hosted" + (f" ({sync_bad} repos could not be reached)" if sync_bad else ""),
        "GitHub: gh auth login. GitLab: glab auth login. Azure DevOps: az login. Others: make sure git over SSH works. "
        "Read access is enough.", done=bool(code_docs) and not sync_bad, priority="high", why=WHY_CODE)
    unsettled = sum(1 for d in code_docs if any((_dig(d, "own_code.unsettled") or {}).values()))
    if unsettled:
        add("settle", f"Answer own-code questions for {unsettled} repos",
            "The agent will ask whether some folders, plugins or files are yours or third-party. Answer in the chat.")
    if code_docs and not any((d.get("commit_buckets") or {}).get("ai_from") for d in code_docs):
        add("ai-from", "Tell the agent roughly when your team started using AI tools heavily",
            "A month and year is enough. If never, say so.")
    for name, cat in export_todo:
        tid = "export-" + slug(name)
        pri, why = tool_why(name, cat)
        add(tid, f"Export {name}", EXPORT_HOWTO.get(name.lower().strip(), EXPORT_HOWTO.get(name.split(" (")[0].lower().strip(), EXPORT_FALLBACK))
            + f" Put the files in exports/{slug(name)}/ inside the assessment folder.", priority=pri, why=why)
    ns = tools_doc.get("not_sure") or []
    if ns:
        add("not-sure", f"Answer about {len(ns)} tools marked 'Not sure'",
            "The agent will ask about each one in the chat: used or not, and where the data is.")
    found = {"Repositories": len(m["code"]), "Machines and drives": len(m["disk"]), "Data sources": len(m["data"]),
             "Art and content folders": len(m["art"])}
    send = None
    if passes and fresh and manifest_current(out):  # a bundle made after the last change, current manifest, check passing
        send = {"bundle": str(bundles[-1].resolve()), "sheet": sheet_path}
    return {"steps": steps, "todos": todos, "found": found, "tools": found_tools, "send": send,
            "sheet_path": sheet_path, "passes": passes}


def render_dashboard(st, when):
    e = html.escape

    def link(p):
        return f'<a href="{e(Path(p).as_uri())}">{e(Path(p).name)}</a>' if p else "<em>tell the agent where it is</em>"
    mark = {"done": "&#10003;", "running": "&#8230;", "waiting": "&#9675;"}
    rows = "".join(f'<li class="{s}"><span>{mark[s]}</span> {n}. {e(t)} <small>{s.replace("waiting", "to do")}</small></li>'
                   for n, t, s in st["steps"])
    open_todos = sorted((t for t in st["todos"] if not t["done"]), key=lambda t: PRIORITY_ORDER.get(t.get("priority"), 1))

    def item(t):
        pri = t.get("priority") or "medium"
        tag = f'<span class="tag {e(pri)}">{e(pri.capitalize())}</span> '
        why = f'<br><span class="why">Why: {e(t["why"])}</span>' if t.get("why") else ""
        return f'<li>{tag}<b>{e(t["title"])}</b>{why}<br><small>{e(t["how"])}</small></li>'
    td = "".join(item(t) for t in open_todos)
    td += "".join(f'<li class="done"><span>&#10003;</span> <b>{e(t["title"])}</b></li>' for t in st["todos"] if t["done"])
    td = td or "<li>Nothing right now.</li>"
    fd = "".join(f"<tr><td>{e(k)}</td><td>{v}</td></tr>" for k, v in st["found"].items())
    tl = st["tools"]
    fd += (f"<tr><td>Tools</td><td>{tl['measured']} measured &middot; {tl['waiting']} waiting on you &middot; "
           f"{tl['not_used']} not used &middot; {tl['unknown']} unknown</td></tr>")
    sheet = f"<p>Studio sheet: {link(st['sheet_path'])}</p>" if st["sheet_path"] else ""
    send = ""
    if st["send"]:
        send = (f'<section class="send"><h2>Send these 2 files</h2><ol><li>{link(st["send"]["bundle"])}</li>'
                f'<li>{link(st["send"]["sheet"])}</li></ol><small>Counts only: no code, files, names or keys.</small></section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Studio data assessment</title><style>
:root{{color-scheme:light dark;--fg:#1d1d1f;--bg:#fff;--mut:#6e6e73;--line:#e5e5ea;--ok:#1a7f37;--acc:#0a66c2}}
@media (prefers-color-scheme:dark){{:root{{--fg:#f2f2f7;--bg:#1c1c1e;--mut:#a1a1a6;--line:#3a3a3c;--ok:#4ac26b;--acc:#5aa9ff}}}}
body{{font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--fg);background:var(--bg);max-width:720px;margin:2rem auto;padding:0 1rem}}
h1{{font-size:1.4rem;margin:0}}h2{{font-size:1.05rem;margin:1.6rem 0 .4rem}}small,.mut{{color:var(--mut)}}
ul{{list-style:none;padding:0;margin:0}}li{{padding:.45rem 0;border-bottom:1px solid var(--line)}}
li.done{{color:var(--mut)}}li.done b{{text-decoration:line-through}}li span{{display:inline-block;width:1.2em}}
li.done span{{color:var(--ok)}}li.running span{{color:var(--acc)}}table{{border-collapse:collapse;width:100%}}
td{{padding:.35rem 0;border-bottom:1px solid var(--line)}}td+td{{text-align:right}}a{{color:var(--acc)}}
.tag{{font-size:.72rem;font-weight:600;border:1px solid currentColor;border-radius:4px;padding:0 .3em;margin-right:.2em}}
.tag.high{{color:#c0392b}}.tag.medium{{color:var(--acc)}}.tag.low{{color:var(--mut)}}.why{{font-size:.9rem}}
.send{{border:2px solid var(--ok);border-radius:10px;padding:.2rem 1rem 1rem;margin-top:1.6rem}}
</style></head><body>
<h1>Studio data assessment</h1><p class="mut">Updated {e(when)}. The agent refreshes this page after each step; reload to see changes.</p>
{send}<h2>What we need from you</h2><ul>{td}</ul>{sheet}
<h2>Progress</h2><ul>{rows}</ul>
<h2>What we found</h2><table>{fd}</table>
<p class="mut">This page stays on your computer. Only the bundle zip and the sheet are ever sent.</p>
</body></html>
"""


def cmd_dashboard(a):
    out = resolve_out(a)
    if not out.is_dir():
        die(f"{out} is not a folder")
    st = dashboard_state(out)
    text = render_dashboard(st, now_local())
    probs = []
    if EMAIL_RE.search(text):
        probs.append("an email address")
    what = find_secret(text)
    if what:
        probs.append(what)
    if probs:
        die("dashboard not written: it would contain " + ", ".join(probs) + "; fix the source file the agent names")
    path = out / DASHBOARD_FILE
    path.write_text(text, encoding="utf-8")
    print(f"wrote {path}")
    if a.open:
        import webbrowser
        webbrowser.open(path.resolve().as_uri())


def main(argv=None):
    for _stream in (sys.stdout, sys.stderr):  # a Windows console in cp1252 must never crash a run on a character
        try:
            _stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog="studio.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("where", help="list the assessment folders on this machine (name, folder, last updated)")
    p.set_defaults(fn=cmd_where)
    p = sub.add_parser("init", help="create workstream files, runbook, categories.json, connectors.json")
    p.add_argument("out", nargs="?", help=f"assessment folder (default: this studio's earlier one, else {DEFAULT_OUT})")
    p.add_argument("--name", help="the studio's name: keeps several studios' workspaces on one machine apart")
    p.add_argument("--force", action="store_true", help="overwrite existing files")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("sheet", help="parse the filled staff sheet into staff.json")
    p.add_argument("src", help="filled staff-by-year.xlsx, or staff-by-year.csv (sibling CSVs are read too)")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("check", help="statuses, labels and zeros that should be unknown")
    p.add_argument("out", nargs="?", help="assessment folder (default: the only one on this machine)")
    p.set_defaults(fn=cmd_check)
    for name, hlp in (("manifest", "write studio-data-assessment.md: the manifest (blocks A-H), definitions, next inputs"),
                      ("summary", "alias of manifest (writes studio-data-assessment.md)")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("out", nargs="?", help="assessment folder (default: the only one on this machine)")
        p.add_argument("--date", help="date completed, shown in the manifest (default today)")
        p.set_defaults(fn=cmd_manifest)
    p = sub.add_parser("bundle", help="zip the outputs that are safe to send")
    p.add_argument("out", nargs="?", help="assessment folder (default: the only one on this machine)")
    p.add_argument("--date", help="date in the zip name (default today)")
    p.add_argument("--allow-leaks", action="store_true",
                   help="write the zip even if emails or paths were found (never overrides a secret)")
    p.set_defaults(fn=cmd_bundle)
    p = sub.add_parser("dashboard", help="write dashboard.html: progress, what we need from you, what was found (stays local)")
    p.add_argument("out", nargs="?", help="assessment folder (default: the only one on this machine)")
    p.add_argument("--open", action="store_true", help="open it in the browser")
    p.set_defaults(fn=cmd_dashboard)
    p = sub.add_parser("progress", help="record a step's status or a confirmed to-do for the dashboard")
    p.add_argument("out", nargs="?", help="assessment folder (default: the only one on this machine)")
    p.add_argument("--step", type=int)
    p.add_argument("--status", choices=["done", "running"])
    p.add_argument("--confirm", action="append", metavar="TODO_ID")
    p.add_argument("--sheet", help="where the filled studio sheet is, for the dashboard's link")
    p.set_defaults(fn=cmd_progress)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
