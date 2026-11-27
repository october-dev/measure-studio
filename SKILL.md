---
name: assess-studio-data
description: Use when a games studio (developer, co-development or work-for-hire studio, porting or outsourcing house, publisher, live-ops team) wants to know what data it holds that an AI lab or data buyer such as Mercor could license - "how much data do we have", "fill in a buyer's data intake form", "size our Perforce / Jira / Confluence", "what can we sell from our games", "data manifest for our studio". Covers source control, tracking, design docs, builds, crashes, telemetry, profiling, QA, art and audio pipelines, client work, staff history by year. Produces a studio data manifest, not a valuation or legal opinion.
---

# Studio Data Assessment (games)

Buyers price a studio on four things:
1. **Systems and volumes**: which platforms the data sits in and how much each holds.
2. **Code**: own lines of code, commits and contributors per repo; for Unreal, also Blueprints and Blueprint nodes (a Blueprint-only game has 0 lines of code but can hold thousands of nodes). Use the `repo-code-metadata` skill for this part.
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
| Code | own LOC, Blueprints and Blueprint nodes per repo | **`repo-code-metadata` skill** |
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

**E. Code**: the summary table from the finished `repo-code-metadata` report, not the script's first pass (own LOC, Blueprints and nodes, language/engine, commits, people, first/last commit, assets own/excluded).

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
| Codebase | per repo: platform, name, engine, contributors (people), own LOC, Blueprints and Blueprint nodes (from `repo-code-metadata`) |
| Studio extras | Perforce size and changelists, builds, crash reports, profiling captures, art/audio source counts, traceable-work counts (block F) |
| Notes | caveats, migrations, restrictions (section 3), which figures are estimates |

Rules: aggregate only, with no raw messages, code, names or credentials. Keep inaccessible or unsized systems as rows marked unknown. Don't state a buyer's pricing or estimate sale value.

## 7. Full mode: workstreams

Spawn real agents (two or more at once) if the runtime allows; otherwise run the workstreams in sequence and say so. One file each, one owner per system:

| Workstream | File | Owns |
|---|---|---|
| Workforce (top priority) | `research/01-workforce.md` | Staff by year, operating history, identity merging |
| Source control & code | `research/02-code.md` | Perforce/Git/Plastic servers incl. old ones; runs `repo-code-metadata` |
| Tracking, design & production | `research/03-production.md` | Jira, Confluence, schedules, milestones, client deliveries, traceable-work counts |
| Builds, crashes, telemetry, QA | `research/04-pipeline.md` | CI, crash reports, profiling, telemetry, QA and cert |
| Art, audio & content | `research/05-content.md` | Source art, engine content, audio, narrative, localisation |
| Communication & business | `research/06-comms-business.md` | Email, chat, SharePoint/Drive, HR/finance (counted, flagged) |

Each file: title, owner, status, last updated (with timezone), scope, append-only log, findings with labels and methods, inaccessible sources, handoffs. The lead keeps `assessment-runbook.md` with a newest-first version table and resumes from it on later runs. Final report: `studio-data-assessment.md` with the manifest from section 6, counting definitions, and the smallest set of next inputs that would improve the numbers.

## Before finishing

- Unknowns are not zeros; estimates are not shown as counts; a partial export is not a studio total.
- Every category in section 2 has a status, and every project has an ownership flag.
- Client-owned, platform-NDA, middleware and personal data are flagged, not silently counted or dropped.
- Code figures are own code only (`repo-code-metadata`), with Perforce streams counted once, every script flag settled, and bought or template Content folders excluded.
- Blueprint-heavy projects show Blueprints and nodes, never a bare 0 lines of code.
- Contributors are people, not accounts (the same email under two names is one person).
- Traceable-work counts state their method.
- The manifest contains no names, raw content or credentials.

---

<!-- Everything above this line is the original assess-studio-data skill, unchanged and used with its author's permission. Everything below was added by October (MIT). -->

## October orchestration (added)

This section makes this skill the **one skill a studio runs**. It keeps every rule above and adds the tooling that measures each part. `<skill-dir>` means the folder holding this SKILL.md. The helper `<skill-dir>/scripts/studio.py` needs only Python 3.9+ and its standard library. Nothing here uploads data, calls a network service or changes a system: every step is read-only and writes counts only.

### Sibling skills it calls

Install each one next to this skill (same skills folder for your agent: `~/.claude/skills/`, `~/.codex/skills/`, or any folder you point Grok, Hermes or another agent at):

| Order | Skill | What it measures here | Install |
|---|---|---|---|
| 1 | [measure-disk](https://github.com/october-dev/measure-disk) | Every machine and drive: kinds of data, tools that left traces, build logs, crash dumps, profiling captures, Perforce/Plastic/SVN metadata | `git clone https://github.com/october-dev/measure-disk <skills>/measure-disk` |
| 2 | [measure-code](https://github.com/october-dev/measure-code) | Each repo: own lines of code, commits, contributors (hashed, merged), per-year people, ticket keys in commits | `git clone https://github.com/october-dev/measure-code <skills>/measure-code` |
| 3 | [measure-data](https://github.com/october-dev/measure-data) | Exports and connectors: chat, mail, tickets, wikis, databases, telemetry, Drive and the 226-tool list | `git clone https://github.com/october-dev/measure-data <skills>/measure-data` |
| 4 | [measure-art](https://github.com/october-dev/measure-art) | Art and animation source, audio middleware projects, engine content, localisation tables | `git clone https://github.com/october-dev/measure-art <skills>/measure-art` |
| 5 | [master-valuate](https://github.com/october-dev/master-valuate) | Combines every output into one report in the buyer's format (below) | `git clone https://github.com/october-dev/master-valuate <skills>/master-valuate` |

If a sibling is missing, say so, mark the categories it would have measured `unknown`, and carry on. Never invent its numbers. Follow each sibling's own SKILL.md for its flags and privacy rules.

### Run order

Every sibling skill runs in **full mode** by default. Use a sibling's simple (sampled) mode only when the user explicitly asks for a quick look, for example "run in simple mode first".

1. **Set up the workspace.** `python3 <skill-dir>/scripts/studio.py init <out>` creates the six workstream files of section 7 (`research/01-workforce.md` to `research/06-comms-business.md`), `assessment-runbook.md`, `categories.json` (one row per category, status empty) and `connectors.json` (the connectors check, status empty). Use one `<out>` folder per studio, outside the data.
2. **Staff sheet.** Send the studio `<skill-dir>/templates/staff-by-year.xlsx` (or the CSVs beside it for people without Excel). When it comes back: `python3 <skill-dir>/scripts/studio.py sheet <filled.xlsx|staff-by-year.csv> --out <out>`. It writes `<out>/staff.json` with labels and refuses names, emails and inconsistent totals. Fix what it names with the studio; never edit a figure to get past a check.
3. **measure-disk** on every machine and drive the studio uses (laptops, build machines, NAS, backup drives). Its "tools detected" list is the starting point for the categories and connectors below. Output: `<out>/disk/<machine-label>/`.
4. **measure-code** on each repo, one output folder per repo: `<out>/code/<repo-label>/`. Perforce streams count once. Use neutral repo labels (`repo-a`, `repo-b`), never real names, in anything you send.
5. **measure-data** on each export and connector: `<out>/data/`. Walk its tool list with the user.
6. **measure-art** on art, audio and engine content folders: `<out>/art/<label>/`.
7. **Connectors check** (below), then fill `categories.json` (status, tools, restriction flags) from steps 2 to 6.
8. **Check.** `python3 <skill-dir>/scripts/studio.py check <out>`. It fails if a category or connector has no status, a number has no label, an estimate has no method, or a zero sits where the label says unknown. Fix and re-run until it passes.
9. **master-valuate** over `<out>` (and over several studios' bundles, if you are combining them) to write `combined-report.md` and `combined.json` in the buyer's format.
10. **Bundle.** `python3 <skill-dir>/scripts/studio.py bundle <out>` zips only what is safe to send (manifests, reports, `measure.json` files, `staff.json`, `categories.json`, `connectors.json`, the research notes) into `<out>/studio-bundle-<date>.zip` and prints every file in it. It never includes `.state/` folders or raw data, and refuses files that contain an email address or an absolute path.

**Quick mode** (section "Pick a mode" above) is for when the information comes from a conversation or questionnaire, not from systems: steps 1, 2, 7, 8 and 10, with most categories `self_reported` or `unknown` (fine if labelled). Whenever a sibling skill does run, it runs in full mode unless the user explicitly asked for simple mode. **Full mode**: all ten steps, with the workstreams of section 7 run by parallel agents where the runtime allows.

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

Pass the same two dates to every sibling. If an installed sibling does not yet accept `--cutoff-early`, update it (`git pull`); if it still does not, report `pre_chatgpt` as `unknown` for that source rather than guessing.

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

Before writing any output, walk measure-data's 226-tool list with the user, then ask explicitly about each of these. Each gets a status (same five values as categories) in `connectors.json`:

- **Telemetry:** Mixpanel, Amplitude, GA4 / BigQuery, GameAnalytics, Unity Analytics, PostHog.
- **Backends:** Supabase, Firebase, PlayFab, Nakama, AWS, GCP, Cloudflare (R2, D1, Workers).
- **Stores:** Google Play Console, App Store Connect, Steam.
- **Ads:** AdMob, Google Ads, Meta, AppLovin, Unity Ads.

Add any other connector the studio names. A connector the studio uses but cannot export yet is `exists_inaccessible`, not dropped.

### Staff by year

The studio fills `templates/staff-by-year.xlsx` (sheets: Instructions, Staff by year, Studio facts, Projects, Systems). Per year it gives unique people, full-time US and non-US, contractor/part-time US and non-US, outsourced people where known, average headcount (person-days / 365) and a label. `studio.py sheet` turns it into `staff.json`. The sheet is authoritative for headcount; measure-code's per-year unique authors (hashed, merged across repos) corroborate it. master-valuate merges the two.

### Combined output

The combined report follows the buyer's format: **organised by repo and by system, totals only, never split by studio.** master-valuate writes `combined-report.md` and `combined.json` with these sections, in order:

1. Headline totals: repos, distinct commits, pre-2025 and pre-ChatGPT commits, own lines of code, contributors (people, merged), years of operation (one number, from the first dataset's start to the last dataset's end, plus the date range), installs and users (separate units).
2. Communications: email, chat and meetings, as totals per system type.
3. Files: Google Drive, NAS, disks, cloud storage.
4. Code repos: one table, one row per repo under a neutral label, then totals.
5. Telemetry, databases and backends.
6. Art, audio and engine content.
7. Work tracking, design docs, QA and pipeline (builds, crashes, profiling).
8. Traceable work (block F above).
9. Staff by year (sheet plus git).
10. Restrictions and labels summary.
11. Buyer intake block (block H above).

### Code metrics

The code-specific figures above (own LOC after settling every flag, Blueprints and Blueprint nodes, own vs bought Content folders) come from the `repo-code-metadata` skill, which is **coming**. Until it is available, use measure-code for lines of code, commits and contributors, and write Blueprints, Blueprint nodes and the own-vs-bought Content split as `null` with label `unknown` and a note `TODO: repo-code-metadata`. Never write a Blueprint-heavy project as 0 lines of code without that note.

### What to send back

Two files: `<out>/studio-bundle-<date>.zip` from step 10, and the filled staff sheet. Nothing else is needed. Never send raw exports, `.state/` folders, credentials or anything with names in it.
