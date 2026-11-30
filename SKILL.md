---
name: assess-studio-data
description: Use when a games studio (developer, co-development or work-for-hire studio, porting or outsourcing house, publisher, live-ops team) wants to know what data it holds that an AI lab or data buyer such as Mercor could license - "how much data do we have", "fill in a buyer's data intake form", "size our Perforce / Jira / Confluence", "what can we sell from our games", "data manifest for our studio". Covers source control, tracking, design docs, builds, crashes, telemetry, profiling, QA, art and audio pipelines, client work, staff history by year. Also counts code per repo (own lines of code, Unreal Blueprints and nodes, commits, contributors, Git and Perforce) - "lines of code per repo", "how many Blueprints", "code inventory", "repo metadata". Produces a studio data manifest with a code table, not a valuation or legal opinion.
---

# Studio Data Assessment (games)

Buyers price a studio on four things:
1. **Systems and volumes**: which platforms the data sits in and how much each holds.
2. **Code**: own lines of code, commits and contributors per repo; for Unreal, also Blueprints and Blueprint nodes (a Blueprint-only game has 0 lines of code but can hold thousands of nodes). Section 8 covers this part.
3. **Complete pieces of work**: how many finished jobs can be traced end to end (bug ticket → fixing changelist, design page → implementation, perf capture → fix). This matters more for a studio than raw volume.
4. **Staff history**: how many people worked there each year, and for how long.

Everything in this skill serves those four outputs. It is an initial assessment. Do not value the data, give legal conclusions, contact buyers, upload or bulk-export data, or change permissions. Each needs a separate instruction from the user.

## The one rule that matters most

Every material number carries a label:

- **Verified**: measured directly, within a stated scope ("41,200 submitted changelists on the main Perforce server, //depot only").
- **Estimated**: calculated from a sample or assumption. State the method and the uncertainty.
- **Self-reported**: someone told you; nothing was measured.
- **Unknown**: not established. **Never write zero for unknown.**
- **Not applicable**: say why.

An unlabelled guess that turns out wrong kills trust in the whole package. Never claim to have inspected a system you could not access.

## Pick a mode

**Quick mode**: the information comes from a conversation, a questionnaire or one or two sources. Produce the manifest (section 6) directly, mostly self-reported, plus a short list of what would verify it. Most first buyer conversations need only this.

**Full mode**: you have authorised access to several systems (Perforce, Jira, Confluence, admin consoles, network drives) and the user wants a real audit. Use the workstreams in section 7.

## 1. Studio footprint (do this first)

1. **Staff history by year**: full-time vs contractors and outsourcers, US-based vs non-US (buyers' intake forms usually split both ways). Rules in section 5.
2. **Operating dates**: founding, former names, acquisitions, closures, office moves, server migrations (old Perforce/SVN servers often hold the early history).
3. **Studio model**: own IP, work-for-hire / co-development for clients, porting, art/QA outsourcing, publishing, live operations. Most studios mix these; estimate the share of work in each.
4. **Project list**: one row per game, prototype, game jam, tool, engine or build system. For each: engine and version, platforms, genre, status (shipped, live, cancelled, prototype), dates, team size at peak, and **ownership: own IP, client-owned, or unclear**. Include cancelled projects and internal tools. They are often the most licensable.
5. **System map**: use the checklist in section 2, current and retired.

Opening question batch, for example: *"When did the studio start, roughly how many staff and contractors each year, which games and tools did you make (own and for clients), and which systems hold your code, tickets, design docs, builds, chat and email?"* Then targeted follow-ups.

## 2. What to look for

Check every category for every studio. Tools named are examples; record what the studio actually used, including retired tools and in-house systems.

| Category | Look for | Typical tools / formats |
|---|---|---|
| **Source control** | Depots, streams, branches, repos, changelists/commits, shelves, old servers, local-only repos | Perforce / Helix Core (self-hosted or hosted), Plastic SCM / Unity VCS, Git + LFS (GitHub, GitLab, Bitbucket, Azure DevOps), SVN |
| **Work tracking** | Bugs, tasks, features, epics, sprints, with comments and history; per project | Jira, HacknPlan, Codecks, YouTrack, Trello, Asana, Monday, ShotGrid/Flow, ftrack, Hansoft |
| **Design & knowledge** | Game design documents, feature specs, tech design, wikis, post-mortems, with page history | Confluence, Notion, Google Docs, SharePoint/Word, Miro, Milanote |
| **Builds & CI** | Build jobs, build logs, failure history, release builds | Jenkins, TeamCity, Unreal Horde / UGS, Buildkite, GitHub Actions, Unity Build Automation, in-house build systems |
| **Crash & error reports** | Crash dumps, call stacks, counts by build | Sentry, Backtrace, BugSplat, Crashlytics, Unreal Crash Reporter |
| **Performance & profiling** | Captures, frame-time/memory budgets, perf reports | Unreal Insights (`.utrace`), PIX, RenderDoc, Superluminal, Tracy, Unity Profiler, console profilers |
| **Telemetry & player analytics** | Event streams, dashboards, A/B tests, economy data | GameAnalytics, Unity Analytics, PlayFab, deltaDNA, Amplitude, BigQuery, custom pipelines |
| **QA & playtesting** | Test plans, test cases, QA vendor reports, certification (TRC/XR/Lotcheck) reports, playtest recordings and surveys | TestRail, Zephyr, spreadsheets, PlaytestCloud, OBS recordings |
| **Art & animation source** | Concept art, layered source, 3D models, sculpts, rigs, animation, materials, art briefs and feedback | Photoshop (PSD), Maya, Blender, 3ds Max, ZBrush, Substance, Houdini; FBX, ABC. A cooked build or flattened export is not source |
| **Engine content** | Levels, Blueprints, prefabs, scenes, data tables | `.uasset`, `.umap`, `.unity`, `.prefab`, `.tscn` |
| **Audio** | Middleware projects, source audio, VO scripts and recordings | Wwise, FMOD; WAV |
| **Narrative & localisation** | Dialogue, scripts, string tables, translations, loc QA | Ink, Yarn, articy:draft, Crowdin, Lokalise, spreadsheets |
| **Production & client management** | Contracts, SOWs, milestone schedules, estimates, change requests, delivery notes, publisher reports | MS Project, Excel, SharePoint, email |
| **Communication** | Mailboxes (incl. former staff and shared), chat channels and DMs, meeting recordings | Outlook/M365, Gmail/Workspace, Slack, Teams, Discord (internal), Zoom |
| **Player support & community** | Support tickets, store reviews, Discord community, social | Zendesk, Helpshift, Steam reviews |
| **Live ops & backend** | Player accounts, economy, matchmaking, server logs | PlayFab, Nakama, Photon, AccelByte, Firebase, custom backends |
| **Business systems** | HR, finance, ERP, CRM, IT service desk | BambooHR, Xero, HubSpot, Jira Service Management |
| **Servers & local storage** | NAS, network drives, build machines, backup drives, staff workstations | SMB shares (mapped drives), S3 buckets, external drives |

To find tools not on the list: ask *"anything self-built or that we haven't covered?"*; check SaaS lines in expenses and card statements; check the SSO app list (Entra, Google Workspace, Okta); follow mentions in docs and tickets ("uploaded to…", "see build #…").

Give every category a status: **inspected**, **exists but inaccessible**, **self-reported**, **confirmed not used**, or **unknown**. Never silently drop one.

## 3. Ownership and restrictions (record, don't rule)

Studios hold a lot that they cannot license. Record these per source and project so the buyer sees them; do not decide the legal question.

| Flag | What it means |
|---|---|
| **Client-owned** | Work-for-hire / co-development output usually belongs to the client under the contract. Note the client (as a code, not the name) and that the contract needs checking |
| **Platform-holder NDA** | Sony, Microsoft, Nintendo, Apple/Google SDKs, devkit docs, certification requirements. Not licensable; list where they sit |
| **Third-party middleware & engine** | Engine source, audio and physics middleware, video codecs, platform SDKs, marketplace/Asset Store packs, purchased art and audio |
| **Player personal data** | Player accounts, support tickets, Discord community, telemetry with IDs. Count them, flag them as personal data |
| **Staff personal data** | HR, payroll, contracts. Excluded from licensing by default |
| **Secrets** | Keys, `.env`, password-manager exports found in repos or drives |

## 4. Measure volumes

Report each unit separately; never add tickets to files. Prefer admin reports and read-only metadata queries over reading content.

| Source | Measure | How (read-only) |
|---|---|---|
| Perforce | depots/streams, submitted changelists, shelved, users, date range, depot size | `p4 depots`, `p4 streams`, `p4 changes -s submitted //depot/...` (count), `p4 users`, `p4 sizes -s //depot/...` |
| Git hosts | repos, commits, PRs, issues, contributors | `git rev-list --all --count`, `gh repo list`, `gh pr list --state all` |
| Code | own LOC, Blueprints and Blueprint nodes per repo | **Section 8** |
| Jira and similar | projects, issues by type (bug/task/story), resolved vs open, comments, date range | JQL counts: `project = X AND issuetype = Bug` |
| Confluence / wikis | spaces, pages, page versions, attachments | space admin or REST `content` counts |
| Builds | jobs, total builds, retained logs, date range | CI admin / build history |
| Crashes, telemetry | reports or events per month, retention window | vendor dashboard / admin export metadata |
| Profiling captures | count, formats, size | file listing |
| Art, audio, engine content | files by type (PSD, FBX, uasset, WAV…), size, native vs exported | file listing or `p4 sizes` on content paths |
| Email, chat | mailboxes, messages, channels, members (peak and current), date range | M365/Workspace admin reports, Slack analytics |
| SharePoint / Drive / NAS | files, size, version history | admin storage reports |

For each source also give: **how much predates Nov 2022**. Buyers treat pre-ChatGPT work as proof the data is real human work, so it is worth stating.

Version history: for each document source, say whether prior versions are retained and exportable (Confluence page history, SharePoint versions, Perforce revisions). Design pages *as they were before implementation* are valuable, so this matters.

## 5. Workforce rules

Count everyone who worked each year: employees, direct contractors, freelancers, and people from outsourcing partners (art, QA, porting) who worked in the studio's own tools.

Per year, report **unique people** and **annual average** (person-days / 365), split into full-time vs contractor/part-time and US-based vs non-US. One person for six months = 1 unique, ~0.5 average.

- An outsourcing company is an organisation, not a person. If only its name or a shared account is known, its headcount is unknown. Don't guess.
- Merge one person's several accounts (e.g. `JaneD`, `JaneD_studio`, a GitHub handle) into one.
- Evidence order: service dates, then monthly snapshots, then labelled self-reports. Perforce/Jira users corroborate but don't prove employment. Bots, client observers and publisher accounts are not staff.
- A year-end headcount is not an annual average. Current year = labelled year-to-date.
- Keep names out of the manifest.

## 6. The manifest (main output)

**A. Studio summary**: one paragraph: operating dates, former names, studio model and split, peak and current headcount, number of projects (own / client / prototypes / tools), engines used.

**B. Staff by year**

| Year | Unique people | Avg full-time | Avg contractor/part-time | US / non-US | Combined avg | Label |
|---|---|---|---|---|---|---|

**C. Projects**

| Project | Type (own game / client game / prototype / tool / engine) | Engine + version | Platforms | Status | Dates | Ownership | Label |
|---|---|---|---|---|---|---|---|

**D. Systems manifest**, one row per platform instance:

| System | Data types | Volume (count + unit) | Size (GB) | Date range | Pre-Nov-2022 share | Version history | Restrictions (section 3) | Label |
|---|---|---|---|---|---|---|---|---|

**E. Code**: the summary table from the finished code count (section 8), not the script's first pass (own LOC, Blueprints and nodes, language/engine, commits, people, first/last commit, assets own/excluded).

**F. Traceable work**: for each workflow, how many finished cases exist where the output and its inputs can be linked. Count from the systems where you can, and state the method:

| Workflow | Output | Inputs it links to | How to count | Approx. cases |
|---|---|---|---|---|
| Bug → code fix | Submitted changelist/commit | Bug ticket + code before fix | Resolved bugs whose fix changelist names the ticket key | |
| Design doc → implementation | Changelists | Design page version before work | Design pages linked to tickets/changelists | |
| Perf capture → optimisation | Write-up + changelist | Capture + budget missed | Resolved perf-labelled issues with a capture | |
| Broken build → fix | Changelist that made it pass | Failing build log + job config | Failed→fixed build pairs in CI history | |
| Milestone → delivery notes | Delivery notes / milestone report | Scope + tickets closed + changelists | Milestones delivered (client work) | |
| Change request → estimate | Estimate / updated schedule | Client request + schedule before | Producer's count | |
| Art brief → asset | Final asset | Brief, references, feedback rounds | Art tasks with brief + final file | |

One number per workflow, no ranges; mark it estimated if it is.

**G. Totals**: systems count, total size in GB, overall date range, total own LOC, total Blueprints and Blueprint nodes. Totals within each unit only.

**H. Buyer intake summary**: buyers send their own intake forms, and they ask for the same things. End the report with this block so any form can be filled from it. One row per item; "unknown" where not established; label every figure.

| Section | Fields |
|---|---|
| Company | name, date founded, contact name and title, date completed |
| Staff by year | full-time (US / non-US), contractor or part-time (US / non-US), one column per year |
| Productivity suite (M365, Google Workspace) | peak and current active users, mailbox storage, drive storage, years of use |
| Chat (Slack, Teams, Discord) | peak and current members, channels, messages, years |
| Work management (Jira and similar) | projects, tickets, years |
| Knowledge (Confluence, Notion) | peak and current users, spaces, pages |
| CRM | users, contacts, companies, deals |
| IT service desk | tickets, years |
| ERP / finance | users, transactions |
| HR system | historical employee records |
| Databases & telemetry | databases, records, queries or events |
| Codebase | per repo: platform, name, engine, contributors (people), own LOC, Blueprints and Blueprint nodes (section 8) |
| Studio extras | Perforce size and changelists, builds, crash reports, profiling captures, art/audio source counts, traceable-work counts (block F) |
| Notes | caveats, migrations, restrictions (section 3), which figures are estimates |

Rules: aggregate only, with no raw messages, code, names or credentials. Keep inaccessible or unsized systems as rows marked unknown. Don't state a buyer's pricing or estimate sale value.

## 7. Full mode: workstreams

Spawn real agents (two or more at once) if the runtime allows; otherwise run the workstreams in sequence and say so. One file each, one owner per system:

| Workstream | File | Owns |
|---|---|---|
| Workforce (top priority) | `research/01-workforce.md` | Staff by year, operating history, identity merging |
| Source control & code | `research/02-code.md` | Perforce/Git/Plastic servers incl. old ones; counts code per section 8 |
| Tracking, design & production | `research/03-production.md` | Jira, Confluence, schedules, milestones, client deliveries, traceable-work counts |
| Builds, crashes, telemetry, QA | `research/04-pipeline.md` | CI, crash reports, profiling, telemetry, QA and cert |
| Art, audio & content | `research/05-content.md` | Source art, engine content, audio, narrative, localisation |
| Communication & business | `research/06-comms-business.md` | Email, chat, SharePoint/Drive, HR/finance (counted, flagged) |

Each file: title, owner, status, last updated (with timezone), scope, append-only log, findings with labels and methods, inaccessible sources, handoffs. The lead keeps `assessment-runbook.md` with a newest-first version table and resumes from it on later runs. Final report: `studio-data-assessment.md` with the manifest from section 6, counting definitions, and the smallest set of next inputs that would improve the numbers.

## 8. Counting code (own code only)

One row per project with the fields buyers price on. Read-only: never build, run tests, install, push or upload. Use ordinary commands (`git`, `p4`, file listings) and your own judgement; the only helper is the Blueprint counter in the appendix, and only for Unreal projects.

**What buyers ask for, per repo:** name, primary language and/or engine, own lines of code (Unreal: also Blueprints and Blueprint nodes), commits, contributors (people), first and last commit, assets included or excluded. Useful extras: PRs and % merged, source and test file counts, Perforce shelves.

**Steps**
1. **List every code location first:** Git hosts (orgs and personal accounts holding company work), Perforce servers current and old, Plastic/SVN, local-only repos on staff machines and network drives. Ask "is there an old server?"; old servers often hold most of the history.
2. **Count from a clean copy:** a fresh clone with full history, or the live working copy. Never a backup folder, a zip or a packaged build. Unreal/Unity repos need the real asset files: pull LFS content for `Content/` (`git lfs pull --include "Content/**"`).
3. **History:** Git: `git rev-list --all --count`, `git log --all --format='%an|%ae|%aI'` for people and first/last dates. Perforce: `p4 changes -s submitted //depot/path/...`, `p4 users`. PRs: `gh pr list --state all --json state,author`. Count Perforce streams' code once (latest working stream) but add all streams' history.
4. **Lines of code:** non-blank lines in code files (comments included), by language, after the exclusions below. Skip `Intermediate/`, `Binaries/`, `Saved/`, `DerivedDataCache/`, `Library/`, `node_modules/`, build output. Count a file whose content appears twice (branches, copies) once.
5. **Unreal Blueprints:** a Blueprint game shows 0 lines of code but can hold thousands of nodes. Never report a bare 0. Write the appendix script to a temp file and run `python count_blueprints.py "<project folder>"` (Python 3.8+, nothing to install, UE 4.x to 5.8). It reports Blueprints, Blueprint nodes (the stand-in for lines of code), Level Blueprint nodes and other graphs (Behavior Trees, Sound Cues, Niagara, Materials) per top-level `Content/` folder and per plugin, and flags LFS pointers and cooked (packaged) assets, which mean the counts are incomplete.
6. **People:** merge one person's accounts (same email, same handle, `JaneD` / `JaneD_studio`, work and personal email). Report people, not accounts; list bots separately; say how you merged.
7. **Settle with the studio:** mark each top-level `Content/` folder own, template or bought; confirm any Java/Kotlin/C#/scripts inside an Unreal project are the studio's own (often Android/iOS template or SDK glue); a few commits over a few days means a fresh upload, so find the real history or say it is missing.

**Excluded (the studio can't license it):** engine source (`Engine/`, engine forks); third-party plugins, code and their Blueprints (Unreal `.uplugin` `CreatedBy` not the studio; Unity Asset Store packages); bought or template content (Fab/Marketplace packs, Megascans, `StarterContent`, `ThirdPerson`/`FirstPerson`/`Mannequins`/`LevelPrototyping`); Epic template code and UE build rules (`*.Build.cs`, `*.Target.cs`); vendored libraries (`ThirdParty/`, `External/`, `vendor/`); generated code (`*.generated.h`, `*.gen.cpp`, `*.Designer.cs`, minified files); unchanged framework boilerplate; files whose copyright header names another company (exclude, list with LOC so the studio can confirm). Kept: headers naming the studio or a former name, UE's default "Fill out your copyright notice", files with no header outside third-party folders.

**Code table (block E):** Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits | Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded. Add a Total row and a short "what was excluded and why" list.

**Common mistakes:** 0 LOC for a Blueprint game with no Blueprint figures; counting Blueprints by the `BP_` prefix; counting `Plugins/` or a marketplace pack as the studio's work; counting an LFS-skipped clone or a packaged build (0 Blueprints); adding every Perforce stream's LOC; reporting accounts as contributors; sending code instead of counts.

## Before finishing

- Unknowns are not zeros; estimates are not shown as counts; a partial export is not a studio total.
- Every category in section 2 has a status, and every project has an ownership flag.
- Client-owned, platform-NDA, middleware and personal data are flagged, not silently counted or dropped.
- Code figures are own code only (section 8), with Perforce streams counted once, every script flag settled, and bought or template Content folders excluded.
- Blueprint-heavy projects show Blueprints and nodes, never a bare 0 lines of code.
- Contributors are people, not accounts (the same email under two names is one person).
- Traceable-work counts state their method.
- The manifest contains no names, raw content or credentials.

## Appendix: Blueprint counter (Unreal projects only)

Save as `count_blueprints.py` in a temp folder and run it on each Unreal project folder. Read-only.

```python
#!/usr/bin/env python3
"""Count Unreal Blueprints and Blueprint nodes in one project folder, read-only.
Python 3.8+, no packages, no Unreal install. Usage: python count_blueprints.py <project folder>
Prints one line per top-level Content folder and per plugin, then totals."""
import collections, hashlib, os, struct, sys

TAG = 0x9E2A83C1
COOKED = 0x80000000  # PKG_FilterEditorOnly: set on packaged-build assets
BP_CLASSES = {"Blueprint", "WidgetBlueprint", "AnimBlueprint", "EditorUtilityBlueprint",
              "EditorUtilityWidgetBlueprint", "ControlRigBlueprint", "GameplayAbilityBlueprint",
              "LevelScriptBlueprint"}
OTHER = (("BehaviorTreeGraphNode", "Behavior Tree"), ("BehaviorTreeDecoratorGraphNode", "Behavior Tree"),
         ("SoundCueGraphNode", "Sound Cue"), ("Niagara", "Niagara"),
         ("EnvironmentQueryGraphNode", "EQS"), ("MaterialGraphNode", "Material"))
SKIP = {".git", ".svn", ".p4", "Intermediate", "Binaries", "Saved", "DerivedDataCache", "node_modules"}
MAX = 256 * 1024 * 1024


class R:
    def __init__(self, d): self.d, self.o = d, 0
    def i32(self):
        v = struct.unpack_from("<i", self.d, self.o)[0]; self.o += 4; return v
    def fstr(self):
        n = self.i32()
        if n < 0:
            s = self.d[self.o:self.o - 2 * n].decode("utf-16-le", "replace"); self.o += -2 * n
        else:
            s = self.d[self.o:self.o + n].decode("latin-1"); self.o += n
        return s.rstrip("\x00")


def names(data, size, hash_first):
    r = R(data)
    if r.i32() & 0xFFFFFFFF != TAG: return None
    legacy = r.i32()
    if legacy != -4: r.i32()
    ue4 = r.i32()
    if legacy <= -8: r.i32()
    r.i32()
    if hash_first: r.o += 24  # UE 5.6+
    if legacy <= -2:
        n = r.i32()
        if not 0 <= n < 10000: raise ValueError
        if legacy < -5: r.o += n * 20
        elif legacy < -2:
            for _ in range(n): r.o += 20; r.fstr()
        else: r.o += n * 8
    if not hash_first: r.i32()
    r.fstr()
    flags = struct.unpack_from("<I", data, r.o)[0]; r.o += 4
    count, offset = r.i32(), r.i32()
    if not (0 < count < 2_000_000 and 0 < offset < size): raise ValueError
    r.o, out = offset, []
    for _ in range(count):
        out.append(r.fstr())
        if ue4 >= 504: r.o += 4
    return flags, out


def read(path):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            data = fh.read(64 * 1024)
            if data.startswith(b"version https://git-lfs"): return ("lfs pointer", 0, None)
            info = None
            for step in (1024 * 1024, None, "stop"):
                for hf in (False, True):
                    try:
                        info = names(data, size, hf)
                        if info and all(n and n.isprintable() for n in info[1][:20]): break
                        info = None
                    except (struct.error, ValueError, UnicodeDecodeError):
                        info = None
                if info or len(data) >= size or step == "stop" or (step is None and size > MAX): break
                fh.seek(0); data = fh.read(step) if step else fh.read()
            if not info: return ("unreadable", 0, None)
            flags, nm = info
            if flags & COOKED: return ("cooked", 0, None)
            ns = set(nm)
            is_bp = bool(ns & BP_CLASSES) or any(n.startswith(("K2Node_", "AnimGraphNode_")) for n in nm)
            other = next((lab for p, lab in OTHER if any(n.startswith(p) for n in nm)), None)
            if "NodeGuid" not in ns or "StructProperty" not in ns or not (is_bp or other):
                return ("asset", 0, None)
            if len(data) < size:
                if size > MAX: return ("unreadable", 0, None)
                fh.seek(0); data = fh.read()
            idx = {n: i for i, n in enumerate(nm)}
            nodes = data.count(struct.pack("<iiii", idx["NodeGuid"], 0, idx["StructProperty"], 0))
            if is_bp: return ("blueprint", nodes, hashlib.sha1(data).hexdigest())
            return ("graph:" + other, nodes, None)
    except OSError:
        return ("unreadable", 0, None)


def group(rel):
    p = rel.replace("\\", "/").split("/")
    if "Plugins" in p and p.index("Plugins") + 1 < len(p): return "Plugins/" + p[p.index("Plugins") + 1]
    if "Content" in p and p.index("Content") + 2 < len(p): return "Content/" + p[p.index("Content") + 1]
    return "Content (top level)"


def main(root):
    rows, seen = collections.defaultdict(collections.Counter), set()
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in (".uasset", ".umap"): continue
            path = os.path.join(d, f)
            kind, nodes, sha = read(path)
            c = rows[group(os.path.relpath(path, root))]
            c["files"] += 1
            if kind == "blueprint":
                if sha in seen: c["duplicate blueprints"] += 1; continue
                seen.add(sha)
                key = "level blueprint" if ext == ".umap" else "blueprint"
                c[key + "s"] += 1; c[key + " nodes"] += nodes
            elif kind.startswith("graph:"):
                c[kind[6:] + " graphs"] += 1; c[kind[6:] + " nodes"] += nodes
            elif kind != "asset":
                c[kind] += 1
    total = collections.Counter()
    for g in sorted(rows):
        total.update(rows[g])
        print(g + ": " + ", ".join(f"{k} {v:,}" for k, v in sorted(rows[g].items())))
    print("TOTAL: " + ", ".join(f"{k} {v:,}" for k, v in sorted(total.items())))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
```

---

<!-- Everything above this line is the original assess-studio-data skill, unchanged and used with its author's permission. Everything below was added by October (MIT). -->

## October orchestration (added)

This section makes this skill the **one skill a studio runs**. It keeps every rule above and adds the tooling that measures each part. `<skill-dir>` means the folder holding this SKILL.md. The helper `<skill-dir>/scripts/studio.py` needs only Python 3.9+ and its standard library; `<skill-dir>/scripts/count_blueprints.py` is the appendix's Blueprint counter, copied verbatim, and needs Python 3.8+. Nothing here uploads data or changes a system. The only network use is measure-code's read-only `git fetch` from each repository's own remote before measuring (plus LFS files for Unreal and Unity projects); it changes git's record of the remote, never the checkout, the working tree or local commits, and pushes nothing. Every step writes counts only.

### Sibling skills it calls

Install each one next to this skill (same skills folder for your agent: `~/.claude/skills/`, `~/.codex/skills/`, or any folder you point Grok, Hermes or another agent at):

| Order | Skill | What it measures here | Install |
|---|---|---|---|
| 1 | [measure-disk](https://github.com/october-dev/measure-disk) | Every machine and drive: kinds of data, tools that left traces, build logs, crash dumps, profiling captures, Perforce/Plastic/SVN metadata | `git clone https://github.com/october-dev/measure-disk <skills>/measure-disk` |
| 2 | [measure-code](https://github.com/october-dev/measure-code) | Each repo, following section 8: own lines of code after the exclusions (and the whole-tree total beside it), commits, contributors (hashed, merged), PRs, source and test files, first/last commit, per-year people, ticket keys in commits, an AI-authorship check with three commit buckets (pre-2025, human 2025-26, AI-assisted), engine modifications counted as own code; for Unreal projects it runs the Blueprint counter. Produces the block-E code table, plus hashed commit and own-file id lists so shared history and shared files count once across the studio's repos | `git clone https://github.com/october-dev/measure-code <skills>/measure-code` |
| 3 | [measure-data](https://github.com/october-dev/measure-data) | Exports and connectors: chat, mail, tickets, wikis, databases, telemetry, Drive and its tool list (about 250 tools) | `git clone https://github.com/october-dev/measure-data <skills>/measure-data` |
| 4 | [measure-art](https://github.com/october-dev/measure-art) | Art and animation source, audio middleware projects, engine content, localisation tables | `git clone https://github.com/october-dev/measure-art <skills>/measure-art` |

These four are all a studio run needs. `studio.py manifest` (step 9) writes the final report, `studio-data-assessment.md`, and `studio.py bundle` (step 10) packs it with everything else that is safe to send.

If you were told to install master-valuate: it isn't needed for a studio run. Skip it; the bundle is the deliverable.

If a sibling is missing, say so, mark the categories it would have measured `unknown`, and carry on. Never invent its numbers. Follow each sibling's own SKILL.md for its flags and privacy rules.

### When someone just asks you to run this

A studio usually pastes a one-line request ("run a full data assessment of our studio with measure-studio"). That is enough: everything below is the default, so don't wait for more instructions.

- **Find the earlier workspace first:** `studio.py where` lists every assessment on this machine (studio name, folder, last updated; kept in `~/.studio-assessments.json`). If one matches this studio, reuse it as `<out>`: its salts in `.state/` must stay the same. If several are listed, ask the user which studio this is; never guess. Otherwise `studio.py init --name <studio>` creates `~/studio-assessment` (on Windows `%USERPROFILE%\studio-assessment`; a second studio on the same machine gets its own folder) and records it. `check`, `dashboard`, `progress` and `bundle` default to the only workspace when there is exactly one.
- **Open the dashboard first:** after `studio.py init <out>`, run `studio.py dashboard <out> --open`. It is one local page with the progress, what you need from the user (with short how-tos) and what was found. Refresh it after every step (`studio.py progress <out> --step N --status done`, then `dashboard` again) and point the user to it whenever you need something from them. Record where the sheet is with `progress <out> --sheet <path>`, and confirm finished to-dos with `--confirm <id>`.
- Run the **full mode**, all ten steps of the run order, starting at step 0 (update the skills, find and fully clone every repo, check host access). If code was already measured with an older measure-code, follow "Already ran an older version?" instead of re-running everything.
- **If a sign-in is needed** (for example `gh auth login` or an SSH key), pause, tell the user exactly what to run, and wait: it is interactive and only they can do it. Don't skip the repo.
- **Other machines:** for each other laptop, build machine or PC the user names, have measure-disk run there with the same skills (the same one-line request on that machine works), then copy its `disk/<label>/` folder back into this `<out>/disk/`. Don't copy raw data.
- **Ask the user, once, near the start:** the studio's name and any former names (pass each with `--studio-name`); roughly when the team began using AI tools heavily (`--ai-from`); which machines and drives the studio's data lives on (ask them to connect every drive that holds studio data, however many: never assume a number); and whether a staff sheet was filled before (reuse it if so).
- **Staff sheet:** copy `templates/staff-by-year.xlsx` to the user's desktop and walk them through it tab by tab: staff per year as numbers only (no names), every tool ever used, projects and studio facts. Read-only keys go in `secrets.local.env`, never in the sheet.
- **Exports:** for each tool the sheet marks as used that you can't reach with a connector or read-only key, ask the user to export it into `<out>/exports/<tool>/` (the dashboard shows how) and measure what lands there with measure-data. When you ask, say in one sentence why that data matters (the dashboard's "Why" line, e.g. team chat shows how the game was really made), ask for the most important (High) ones first, and for chat apps add that only company groups and channels count and nothing is sent.
- **Settle with the user** every flagged folder, plugin and copyright header (own code only), and ask about every tool marked "Not sure" or that you can't reach. If they changed an engine and a stock copy of the starting version exists, use `--engine-baseline`.
- **Finish** with `studio.py check` passing and `studio.py bundle`. Then tell the user to send two files: the bundle zip and the filled sheet. Nothing else leaves the machine.

### Already ran an older version?

Use this when the user says code was already measured with an older measure-code (before 0.8.4), or `studio.py check` refuses older code results. Don't re-run everything; check first. Work unattended, read-only on the repos (never push, commit or change branches).

1. Do step 0: update this skill and every sibling, and check access to every git host (`gh auth status`, glab, az, Bitbucket, SSH). If a sign-in is needed, pause and ask the user to do it. measure-code must be 0.8.4 or later (it has `scripts/drift_check.py`).
2. Find the earlier output folder `<out>`: `studio.py where` first, then search the user's folders for `code/<label>/measure.json` with `.state/commit-salt` beside it; ask the user only if you can't find it. For each repo label in it, find the local copy of that repo; if there is none, use its clone URL.
3. For each label: `python3 <measure-code>/scripts/drift_check.py <repo or --url URL> --previous <out>/code/<label>/measure.json --commit-salt-file <out>/.state/commit-salt`. Usually seconds (longer for big repos with `--url`); it writes `drift.json` beside the earlier result and never changes the checkout. Never pass `--no-sync`: an unsynced check can't keep a result.
4. Build the table: `python3 <measure-code>/scripts/drift_check.py --table <out>` (writes `drift-table.md` and `.csv`). For any `check_failed` row, fix access and repeat step 3 for it.
5. Re-run measure-code (step 4 of the run order, same label and the same salts) only on the `rerun` rows. Leave `ok_keep` rows as they are.
6. Rebuild the table (`drift_check.py --table <out>`; rows of re-measured repos drop out), then run `studio.py check <out>` and `studio.py bundle <out>` again. The check accepts an older result only when a complete `ok_keep` drift.json from drift_check 0.8.4 or later, at most 30 days old, made after a successful sync, matching its file, label and commit count, sits beside it.
7. Tell the user how many repos were kept and re-run, and to send the same two files as always: the new bundle zip (the drift table is inside it) and the filled sheet.

### Run order

Every sibling skill runs in **full mode** by default. Use a sibling's simple (sampled) mode only when the user explicitly asks for a quick look, for example "run in simple mode first".

0. **Update the skills and the repos first.** Run `git -C <skills>/<name> pull` for this skill and every sibling before each run, so you use the latest rules (measure-code must be 0.8.4 or later; `studio.py check` refuses code measured before 0.8.4 unless a valid drift check keeps it). Then list **every** repository of the studio: every organisation and account on every host (`gh repo list <org> --limit 1000`; `glab repo list`; `az repos list`; the Bitbucket workspace's repository list), local-only repos on the machines, and Perforce/Plastic/SVN depots. A game often spans several repos (client, server, tools, art); measure each one. **Any repo with no local copy: clone it in full with every branch** (`git clone <url>`, never `--depth` or `--single-branch`). An existing local copy can be used as it is, since measure-code brings it up to date itself (next steps), but it needs read access to its remote: check every host you use before starting (`gh auth status`, `glab auth status`, `az account show`, or `ssh -T git@<host>` for SSH remotes) and fix any that fail.
1. **Set up the workspace.** `python3 <skill-dir>/scripts/studio.py where` first; reuse this studio's earlier folder if it lists one. Otherwise `python3 <skill-dir>/scripts/studio.py init --name <studio>` (default `~/studio-assessment`, or `init <out> --name <studio>`) creates the six workstream files of section 7 (`research/01-workforce.md` to `research/06-comms-business.md`), `assessment-runbook.md`, `categories.json` (one row per category, status empty), `connectors.json` (the connectors check, status empty), `systems.json` (systems you measure by hand) and `traceable.json` (block F, every workflow unknown), plus two random salts that stay on this machine: `<out>/.state/commit-salt` and `<out>/.state/link-salt`. Use one `<out>` folder per studio, outside the data. Then `studio.py dashboard <out> --open`, and refresh it after every later step.
2. **Staff sheet.** Send the studio `<skill-dir>/templates/staff-by-year.xlsx` (or the CSVs beside it for people without Excel). When it comes back: `python3 <skill-dir>/scripts/studio.py sheet <filled.xlsx|staff-by-year.csv> --out <out>`. It writes `<out>/staff.json` with labels and refuses names, emails and inconsistent totals, and turns the sheet's **Tools tab** into `<out>/tools.json`. It refuses the whole sheet, writing nothing, if any cell looks like a key, token or password. Fix what it names with the studio; never edit a figure to get past a check. **Before step 3, read the Tools tab** (see "Tools tab and keys" below): it decides which tools the later steps cover and how each is reached.
3. **measure-disk** on every machine and drive the studio uses (laptops, build machines, NAS, backup drives). Its "tools detected" list is the starting point for the categories and connectors below. Output: `<out>/disk/<machine-label>/`.
4. **measure-code** on each repo, one output folder per repo: `<out>/code/<repo-label>/`, always with the studio's salts:
   ```bash
   python3 <measure-code>/scripts/measure_code.py <repo> --out <out>/code/<repo-label> --label <repo-label> \
       --commit-salt-file <out>/.state/commit-salt --link-salt "$(cat <out>/.state/link-salt)" \
       [--ai-from <YYYY-MM-DD>] [--engine-baseline <pristine engine folder>]
   ```
   Ask the studio once when the team began using AI tools heavily; if it gives a date, pass the same `--ai-from` to every repo (a self-reported count, kept apart from the verified buckets). For a repo that holds an engine (an Unreal `Engine/` folder or custom engine build, an embedded Unity package, a Cocos engine copy), ask for a pristine copy of the same upstream version and pass it with `--engine-baseline` (see "Code metrics").
   **Every branch, latest commits.** Before measuring, measure-code fetches every branch and tag of the repo's own remote (a single-branch or shallow clone included) without touching the checkout, counts commits on all branches once each (copies of the same change on platform branches once too), and measures files on the remote's default branch, or the branch with the most source if the default is empty or trivially small, so an empty `main` next to a full `master`, or a checkout that is behind, no longer hides work. Platform branches (console, mobile, PC) in one repo are all counted; work found only on them is reported per branch under `branches`. Other remotes are not counted, and their shared history is never subtracted (a backup mirror or teammate's fork holds the studio's own commits). **For an engine fork, pass `--exclude-remote <upstream>`** so the engine's own history and people are left out; pass `--remote <name>` only for a remote that is also the studio's own. If `report.md` says the sync failed or the measured branch could not be checked out, fix it and re-run that repo; don't send results from such a run.

   **Other machines** (a second laptop, a build machine, a NAS host): install the same skills there (same versions: `git pull` each), copy this workspace's two salt files `<out>/.state/commit-salt` and `<out>/.state/link-salt` to that machine over a private channel (a USB stick or `scp`; never chat, email or the bundle), and run measure-disk, and measure-code on any repos that live only there, into a folder of the same shape (`disk/<machine-label>/`, `code/<repo-label>/`) with those salts. Then copy those result folders back into the main `<out>` (`<out>/disk/<machine-label>`, `<out>/code/<repo-label>`; never their `.state/`) and run `studio.py check`: it merges them like local results. Delete the copied salt files from the other machine afterwards.
   It follows section 8 (own code only, Perforce streams' code counted once, every flag settled with the studio) and, for Unreal projects, runs the Blueprint counter. With the shared commit salt, each repo's `commits.sha256.txt` and `own_files.sha256.txt` use the same hashed ids, so the manifest counts a fork, copy, mirror or second stream once (section 8: "count a file whose content appears twice once"). Measure every copy you find, forks and mirrors included: the manifest de-duplicates them. Use neutral repo labels (`repo-a`, `repo-b`), never real names, in anything you send.
5. **measure-data** on each export and connector: `<out>/data/`, with the same `--link-salt "$(cat <out>/.state/link-salt)"`, so its resolved bug keys match measure-code's ticket keys (block F, bug to fix). Walk its tool list with the user.
6. **measure-art** on art, audio and engine content folders: `<out>/art/<label>/`.
7. **Connectors check** (below), then fill `categories.json` (status, tools, restriction flags) from steps 2 to 6. Record every platform instance you counted by hand (an admin console, `p4 sizes`, a REST count) or know exists but could not size in `systems.json`, and the traceable-work counts you could make in `traceable.json` (see "Systems by hand and traceable work" below).
8. **Check.** `python3 <skill-dir>/scripts/studio.py check <out>`. It fails if a category or connector has no status, a number has no label, an estimate has no method, or a zero sits where the label says unknown, and it runs the "Before finishing" list above, printing PASS or FAIL for each item with what failed: unknowns and estimates, category statuses and project ownership, restriction flags (a client-owned project's repo, personal data in communication, business, community and backend systems, NDA and middleware raised by a measurement), own code only (unsettled script flags, incomplete Blueprint counts, shared history without file ids), Blueprint figures on Unreal projects, people rather than accounts, a method on every traceable-work count, and a clean manifest. Fix and re-run until the only thing left is "NOT FINISHED" (no current manifest yet), then go to step 9.
9. **Manifest.** `python3 <skill-dir>/scripts/studio.py manifest <out>` (`summary` is an alias) reads every `measure.json` and id list under `<out>` with `staff.json`, `tools.json`, `categories.json`, `connectors.json`, `systems.json` and `traceable.json`, and writes `<out>/studio-data-assessment.md`: the final report of section 7, the manifest of section 6 with blocks A to H, the counting definitions and the smallest set of next inputs (see "The manifest" below). It then runs the "Before finishing" checks on the result. Re-run it whenever a result changes.
   Then run `check` again: until a manifest written from the current results exists, `check` says "NOT FINISHED" and `bundle` refuses.
10. **Bundle.** `python3 <skill-dir>/scripts/studio.py bundle <out>` zips only what is safe to send (`studio-data-assessment.md`, reports, `measure.json` files, the hashed `commits.sha256.txt` and `own_files.sha256.txt` lists, `staff.json`, `tools.json`, `categories.json`, `connectors.json`, `systems.json`, `traceable.json`, the research notes) into `<out>/studio-bundle-<date>.zip` and prints every file in it. It never includes `.state/` folders (so never the salts) or raw data, and refuses files that contain an email address or an absolute path.

**Quick mode** (section "Pick a mode" above) is for when the information comes from a conversation or questionnaire, not from systems: steps 1, 2, 7, 8, 9 and 10, with most categories `self_reported` or `unknown` (fine if labelled). Whenever a sibling skill does run, it runs in full mode unless the user explicitly asked for simple mode. **Full mode**: all ten steps, with the workstreams of section 7 run by parallel agents where the runtime allows.

### Labels

Every material number carries one label. The broker's words above map to these keys in every JSON file:

| Label above | Key |
|---|---|
| Verified | `verified` |
| Estimated | `estimated` (needs a `method` string) |
| Self-reported | `self_reported` |
| Unknown | `unknown` (value is `null`, never `0`) |
| Not applicable | `not_applicable` (say why in `notes`) |

A labelled number is written `{"value": 41200, "label": "verified", "method": null, "scope": "main server, //depot only"}`, or a flat field plus a sibling `labels` map, as the sibling skills do.

### Two cutoffs

Report both, wherever dates exist:

- `pre_2025`: share and count before **2025-01-01** (`--cutoff`).
- `pre_chatgpt`: share and count before **2022-11-30** (`--cutoff-early`). This is the "predates Nov 2022" figure in section 4 above.

Pass the same two dates to every sibling.

measure-code also splits every commit into exactly one of three buckets, so a repo that straddles 2025 splits per commit: `pre_2025` (before the cutoff), `human_2025_26` (from the cutoff on, no AI mark and normal pace) and `ai_assisted` (from the cutoff on, an explicit AI mark or a high-pace person-day). The pre-ChatGPT count stays as above, inside `pre_2025`. Offer the buckets separately, each with its label. If an installed sibling does not yet accept `--cutoff-early`, update it (`git pull`); if it still does not, report `pre_chatgpt` as `unknown` for that source rather than guessing.

### Category status

`categories.json` has exactly one row per category of section 2, under these keys. Each gets a status: `inspected`, `exists_inaccessible`, `self_reported`, `confirmed_not_used` or `unknown`. Never delete a row.

| Key | Category in section 2 |
|---|---|
| `source_control` | Source control |
| `work_tracking` | Work tracking |
| `design_knowledge` | Design & knowledge |
| `builds_ci` | Builds & CI |
| `crash_reports` | Crash & error reports |
| `profiling` | Performance & profiling |
| `telemetry` | Telemetry & player analytics |
| `qa_playtest` | QA & playtesting |
| `art_source` | Art & animation source |
| `engine_content` | Engine content |
| `audio` | Audio |
| `narrative_localisation` | Narrative & localisation |
| `production_client` | Production & client management |
| `communication` | Communication |
| `player_support_community` | Player support & community |
| `liveops_backend` | Live ops & backend |
| `business_systems` | Business systems |
| `servers_storage` | Servers & local storage |

### Restriction flags

Per source and per project, record any of: `client_owned`, `platform_nda`, `third_party_middleware`, `player_personal_data`, `staff_personal_data`, `secrets` (section 3 above). Record them; do not rule on them. Ownership defaults to `own` (the seller owns the studio's data) unless the studio says a project is client-owned or unclear, but the NDA, middleware and personal-data flags still apply.

### Connectors check

Before writing any output, walk measure-data's tool list (about 250 tools) with the user (the Tools tab already holds it, with the studio's answers), then ask explicitly about each of these. Each gets a status (same five values as categories) in `connectors.json`:

- **Telemetry:** Mixpanel, Amplitude, GA4 / BigQuery, GameAnalytics, Unity Analytics, PostHog.
- **Backends:** Supabase, Firebase, PlayFab, Nakama, AWS, GCP, Cloudflare (R2, D1, Workers).
- **Stores:** Google Play Console, App Store Connect, Steam.
- **Ads:** AdMob, Google Ads, Meta, AppLovin, Unity Ads.

Add any other connector the studio names. A connector the studio uses but cannot export yet is `exists_inaccessible`, not dropped.

### Tools tab and keys

The Tools tab of the staff sheet lists every tool in measure-data's master list plus the connectors below, grouped by category, with: Tool | Category | We used it? (Yes / No / Not sure) | Years used | Where the data is (an export file or folder on this machine, an admin console, an API) | Access method (export file ready / API key in local secrets file / OAuth login / admin login needed / not available) | Notes. `studio.py sheet` writes it to `<out>/tools.json`, with a status and label per tool, the list of tools marked "Not sure" and the used tools with no access method. Paths on the studio's machine stay in `<out>/.state/tools-local.json`, which is never bundled.

Before measuring anything:

1. **Read the Tools tab** (`tools.json`; the local paths from `.state/tools-local.json`). Every tool marked Yes is in scope: plan which sibling skill covers it (measure-data for exports and connectors, measure-disk for files on machines, measure-code for repos) and use the access method the studio gave. Tools marked No are `confirmed_not_used`. Carry each tool's status into `categories.json` and `connectors.json`.
2. **Ask about every tool marked "Not sure"**, and every used tool with no access method, before you finish. Do not drop a tool because nobody answered: leave it `unknown`.
3. **Keys come only from `secrets.local.env`.** The studio copies `<skill-dir>/templates/secrets.local.env.example` to `secrets.local.env` on the machine running the assessment, outside anything that is sent, and fills in only the tools it uses. Load keys from that file. Never ask the user to paste a key, password or token into the chat while the file is an option, never write one into any output, a sheet, a log or a research note, and never echo one back. If a key turns up in the sheet or a chat, stop, tell the user to remove it and rotate it.
4. **Read-only calls only**: listing, counting and metadata endpoints with read-only keys or scopes. Never create, change or delete anything in a tool, and never bulk-export content.

`studio.py bundle` never includes `secrets.local.env` (or any `.env` file) and refuses to write the zip if any file in it looks like it holds a key, token, password or private key; `--allow-leaks` does not override that.

### Staff by year

The studio fills `templates/staff-by-year.xlsx` (sheets: Instructions, Staff by year, Studio facts, Projects, Systems, Tools). Per year it gives unique people, full-time US and non-US, contractor/part-time US and non-US, outsourced people where known, average headcount (person-days / 365), the same average split into full-time and contractor/part-time (block B's columns), and a label. Studio facts add the studio's name for the buyer's form and its history (acquisitions, closures, office or server moves). Sheets made before the two average columns existed still parse; those averages are then unknown. `studio.py sheet` turns it into `staff.json`. The sheet is authoritative for headcount; measure-code's per-year unique authors (hashed, merged across repos) corroborate it. Block B of the manifest shows the two together.

### The manifest

`studio.py manifest` writes `studio-data-assessment.md` for this one studio, structured exactly as section 6, then section 7's closing parts:

- **A. Studio summary**: one paragraph from the Studio facts and Projects sheets and the measured date range: operating dates, former names, history, studio model and split, peak and current headcount, projects by type and ownership, engines.
- **B. Staff by year**: Year | Unique people | Avg full-time | Avg contractor/part-time | US / non-US | Combined avg | Label, from the staff sheet, with the commit history's people per year below it as corroboration.
- **C. Projects**: Project | Type | Engine + version | Platforms | Status | Dates | Ownership | Label, every project with its ownership flag.
- **D. Systems manifest**: one row per platform instance (each code repo, each measured export, art library and drive, each `systems.json` row, then every tool or connector in use that nothing measured, as a row marked unknown): System | Data types | Volume (count + unit) | Size (GB) | Date range | Pre-Nov-2022 share | Version history | Restrictions (section 3) | Label. Below it, the status of every category of section 2, the connectors check and the Tools tab.
- **E. Code**: the block-E table of section 8, one row per repo, a **Total** row and the "what was excluded and why" list. Commits in the Total row are **distinct**: a commit present in several repos (fork, copy, mirror, Perforce stream) counts once, matched on the hashed ids; the per-repo sum is shown next to it. Own lines of code in the Total row count a file whose content appears in two repos once. Contributors are people merged across repos on hashed identities (a repo without them makes the total a labelled lower bound).
- **F. Traceable work**: the seven workflows of section 6 with one number each and its method, or unknown with what would establish it. Bug to fix is computed from measure-code's ticket keys and measure-data's resolved bug keys when both used the studio link salt; the others come from `traceable.json`.
- **G. Totals**: systems, total size, overall date range, own lines of code, Blueprints and nodes, distinct commits, contributors, and one total per unit (never across units).
- **H. Buyer intake summary**: one row per field of section 6's table (company, staff by year with one column per year, productivity suite, chat, work management, knowledge, CRM, IT service desk, ERP, HR, databases and telemetry, codebase per repo, studio extras, notes), `unknown` where not established.
- **Counting definitions**, then **the smallest set of next inputs that would improve the numbers** (unknown staff years, repos without id lists, unsettled flags, unknown traceable workflows, categories without a status, tools marked "Not sure", systems in use but unmeasured, intake fields still unknown).
- **Appendix: totals only, by repo and by system**: headline totals (repos, distinct commits, pre-2025 and pre-ChatGPT commits, own lines of code, Blueprints, contributors, years of operation as one number from the first dataset's start to the last dataset's end, installs and users), communications, files and one row per repo, with no per-project split.

Every figure keeps its label; unknown stays `unknown`, never 0. Counts only: no names of people, no raw content, no credentials and no money figures.

### Systems by hand and traceable work

`systems.json` holds the platform instances you counted by hand or know exist but could not size. One row each: `system`, `category` (a key above), `intake` (which block-H section it feeds: productivity, chat, work_management, knowledge, crm, it_service_desk, erp_finance, hr, databases_telemetry, studio_extras, stores, other), `data_types`, `volume` `{value, unit, label, method}`, `size_gb` `{value, label}`, `first`, `last`, `pre_nov_2022_share` `{value 0-1, label}`, `version_history`, `restrictions` (flags), `metrics` (labelled numbers for block H such as `peak_users`, `current_users`, `spaces`, `pages`, `contacts`, `deals`, `transactions`, `employee_records`, `events`, `installs`, `builds`, `crash_reports`, `changelists`) and `label`. Systems that a sibling skill measured are added by `manifest` on their own; do not repeat them here.

`traceable.json` holds one entry per workflow of block F: `{"value": <one number or null>, "label": ..., "method": "how you counted it"}`. Count from the systems where you can (JQL, CI history, page links) and say how; a producer's count is `self_reported`; a sample is `estimated`. Leave the rest null and unknown.

### Code metrics

Code is counted as section 8 says: own code only, from a clean copy, with the exclusions listed there, people rather than accounts, and every flag settled with the studio. measure-code is the helper that does this per repo and writes the block-E code table (Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits | Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded), plus a Total row and the "what was excluded and why" list. If the installed measure-code predates section 8, `git pull` it; if it still lacks a field, fill that field by hand from section 8's commands and label it.

**Two LOC figures, always.** Each repo has `own_code.loc_total_tree` (every code file, engine, SDK and vendored code included) and `own_code.own_loc` (the rules above), with the removed lines by reason in `own_code.excluded`. Show own lines of code in the headline and the whole-tree total next to it, so a buyer sees both.

**Engine modifications count as own code.** Untouched engine source is never own code, but the studio's changes to an engine in the repo are. measure-code finds engine sources (Unreal `Engine/` folders, embedded `Packages/com.unity.*` packages, Cocos engine copies, Godot source), reads the upstream version (`Build.version`, `package.json`, version files, the Cocos project file) and counts changed and added lines against a pristine copy: one passed with `--engine-baseline`, Unity's package cache or an upstream release tag in the history (`verified`). Without one it estimates from the commits after the engine import (`estimated`) and lists the engine folders and their size. The counted lines are `own_code.own_engine_modifications` and are part of `own_loc`. Inside Cocos projects, the lowercase `library/`, `temp/`, `local/`, `build/` and `profiles/` folders and bundled engine copies (`native/`, `engine/`, `cocos2d-x/`, `creator.d.ts`) are excluded from own code.

**AI check.** For every repo measure-code writes `ai_check`: commits with explicit AI marks (AI co-author and AI trailers, agent author or committer accounts, whole "Generated with <tool>" lines: `verified`), commits in person-days above 25 commits (pace only: `estimated`), the median and 90th percentile of commits per person-day overall and per month, AI tool config files (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `GEMINI.md` and others) by the date they were first added, the first date any AI signal appears, and a verdict per month and year. Only trailers, identities and marker lines are read, never commit subjects, so an in-game word such as "codex" does not count. `commit_buckets` holds the three buckets above and, with `--ai-from`, the `self_reported` count of commits after the owner's date. `studio.py manifest` does not total these yet: report each repo's buckets and AI-check counts from its `measure.json` (or `summary_row.csv`) beside the code table, with their labels, and add them by hand for the studio total.

For Unreal projects the Blueprint counter runs on each project folder: `python3 <skill-dir>/scripts/count_blueprints.py "<project folder>"` (the appendix script, copied verbatim; measure-code vendors the same counter). Its Blueprints and Blueprint nodes go into the code table as labelled numbers, per own `Content/` folder, with plugins and bought or template folders excluded. If it reports `lfs pointer`, `cooked` or `unreadable` files, the counts are incomplete: pull the real assets and re-run, or label the figures `estimated` with that method. For projects with no Unreal content, Blueprints and Blueprint nodes are `not_applicable`. Never write a Blueprint project as 0 lines of code without its Blueprint figures.

### What to send back

Two files: `<out>/studio-bundle-<date>.zip` from step 10 (it holds `studio-data-assessment.md`), and the filled staff sheet. Nothing else is needed. Never send raw exports, `.state/` folders (they hold the salts), `secrets.local.env`, credentials or anything with names in it.
