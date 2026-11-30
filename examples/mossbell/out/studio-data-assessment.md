# Studio data assessment: Mossbell Studios

Written by `studio.py manifest` on 2026-11-27 from this folder's measure.json files, `staff.json`, `tools.json`, `categories.json`, `connectors.json`, `systems.json` and `traceable.json`. It is the manifest of SKILL.md section 6 (blocks A to H), then the counting definitions, the smallest set of next inputs, and a totals-only appendix. Counts only: no names of people, no raw content, no credentials and no money figures.

**Labels.** Every figure carries one: a plain figure is **verified**, `(est.)` is **estimated** (its method is stated), `(self)` is **self-reported**, and `unknown` / `n/a` are written out. Unknown is never 0. Tables with a Label column give the label of the row's main figure.

## A. Studio summary

Founded in 2011; its datasets run from 2011-03-01 to 2026-11-04. Former names: 1 (self). History: porting team acquired in 2016; on-premise Perforce server retired for GitHub in 2019; HR system migrated in 2022 (self). Studio model: own IP 50% (est.), work-for-hire / co-development 25% (est.), porting 15% (est.), art/QA outsourcing 5% (est.), publishing 0%, live ops 5% (est.). Peak headcount 41 in 2019; current headcount 23. Projects: 10 (own game 3, client game 3, engine 1, prototype 1, game jam 1, tool 1; ownership: own 7, client-owned 2, unclear 1). Engines used: Unreal 4.27 and 5.3, Unity 2019.4 to 2021.3, in-house C++ engine (2011-2018), Godot 4.2 (one jam) (self).

## B. Staff by year

| Year | Unique people | Avg full-time | Avg contractor/part-time | US / non-US | Combined avg | Label |
|---|---|---|---|---|---|---|
| 2011 | 4 | 2.4 | 0.5 | 4 / 0 | 2.9 | verified |
| 2012 | 7 | 4.6 | 1 | 6 / 1 | 5.6 | verified |
| 2013 | 11 | 6.9 | 1.9 | 9 / 2 | 8.8 | verified |
| 2014 | 15 | 9.4 | 2.7 | 11 / 4 | 12.1 | verified |
| 2015 | 19 | 11.8 | 3.9 | 13 / 6 | 15.7 | verified |
| 2016 | 27 | 16.1 | 6.3 | 15 / 10 | 22.4 | verified |
| 2017 | 33 | 19.6 | 7.4 | 18 / 12 | 27 | verified |
| 2018 | 38 | 21.9 | 9.3 | 19 / 14 | 31.2 | verified |
| 2019 | 41 (est.) | 23.5 (est.) | 10.3 (est.) | 20 (est.) / 15 (est.) | 33.8 (est.) | estimated |
| 2020 | 36 (est.) | 22 (est.) | 8.1 (est.) | 18 (est.) / 14 (est.) | 30.1 (est.) | estimated |
| 2021 | 31 (self) | 19.8 (self) | 6.6 (self) | 17 (self) / 12 (self) | 26.4 (self) | self reported |
| 2022 | unknown | unknown | unknown | unknown / unknown | unknown | unknown |
| 2023 | 27 | 17.2 | 6.3 | 15 / 12 | 23.5 | verified |
| 2024 | 25 | 16.4 | 5.4 | 13 / 12 | 21.8 | verified |
| 2025 | 24 | 15.6 | 5.3 | 13 / 11 | 20.9 | verified |
| 2026 (year to date) | 23 | 14.3 | 4.8 | 12 / 11 | 19.1 | verified |

Unique people count everyone who worked that year (employees, contractors, freelancers and outsourcing-partner people who worked in the studio's tools); US / non-US splits unique people; averages are person-days / 365. Source: the studio's staff sheet, which is authoritative for headcount.
Outsourced headcount not known for 2020, 2021: an outsourcing company is an organisation, so its people stay unknown rather than guessed.

Corroboration from commit history (people merged across repos with hashed identities; people, estimated): 2019 13, 2020 12, 2021 13, 2022 8, 2023 11, 2024 14, 2025 11, 2026 5.

## C. Projects

| Project | Type | Engine + version | Platforms | Status | Dates | Ownership | Label |
|---|---|---|---|---|---|---|---|
| Game A | own game | Unreal 5.3 | PC, PS5, Xbox Series | shipped | 2019-03 to 2023-10 | own IP | verified |
| Game C | client game | Unity 2019.4 | iOS, Android | shipped | 2016-06 to 2019-02 | client-owned (contract to check) | verified |
| Game D | own game | In-house C++ engine | PC | shipped | 2011-05 to 2016-11 | own IP | verified |
| Engine E | engine | In-house C++ engine | PC, mobile | shipped | 2011-03 to 2018-12 | own IP | verified |
| Game F | own game | Unity 2021.3 | iOS, Android, Switch | live | 2021-04 to now | own IP | verified |
| Prototype G | prototype | Unreal 5.3 | PC | cancelled | 2024-03 to 2025-01 | own IP | verified |
| Jam H | game jam | Godot 4.2 | PC | prototype | 2024-08 to 2024-08 | own IP | self reported |
| Tool J | tool | Python, Qt | Windows | live | 2014-02 to now | own IP | verified |
| Port K | client game | Unity 2020.3 | Switch | shipped | 2020-02 to 2020-11 | client-owned (contract to check) | verified |
| Co-dev M | client game | Unreal 4.27 | PC, PS5 | shipped | 2020-06 to 2022-09 | unclear | self reported |

Project labels are neutral (no real titles); a client is never named. Ownership is recorded, not ruled on.

## D. Systems manifest

One row per platform instance: measured code repos and exports, art libraries and drives, systems measured by hand (`systems.json`), then tools and connectors the studio uses that nothing has measured yet (kept as rows marked unknown).

| System | Data types | Volume (count + unit) | Size (GB) | Date range | Pre-Nov-2022 share | Version history | Restrictions (section 3) | Label |
|---|---|---|---|---|---|---|---|---|
| Code: repo-a (git) | source code and history, Unreal Blueprints | 1,480 commits | unknown | 2019-03-04 to 2023-10-20 | 81.8% | every revision (full history) | platform nda, third party middleware | verified |
| Code: repo-b (git) | source code and history, Unreal Blueprints | 342 commits | unknown | 2024-03-11 to 2025-01-24 | 0.0% | every revision (full history) | third party middleware | verified |
| Code: repo-c (git) | source code and history | 1,960 commits | unknown | 2021-04-06 to 2026-10-28 | 29.4% | every revision (full history) | third party middleware | verified |
| Code: repo-d (git) | source code and history | 1,337 commits | unknown | 2021-04-06 to 2025-09-30 | 43.2% | every revision (full history) | platform nda, third party middleware | verified |
| Code: repo-e (perforce) | source code and history | 2,940 changelists | unknown | 2011-05-02 to 2018-12-14 | 100.0% | every revision (full history) | third party middleware | verified |
| Code: repo-f (git) | source code and history | 210 commits | unknown | 2019-06-03 to 2026-09-30 | 51.0% | every revision (full history) | third party middleware | verified |
| Email (mailbox export): mail-a | email messages and attachments | 1,184,000 messages | 386.0 | 2011-04-02 to 2026-10-30 | 74.0% | n/a (not a document source) | staff personal data | verified |
| Slack: chat-a | chat messages, threads, files shared | 2,412,000 messages | unknown | 2015-01-12 to 2026-11-02 | 69.0% | n/a (not a document source) | staff personal data | verified |
| Discord: community-a | chat messages | 318,400 messages | unknown | 2021-05-20 to 2026-11-01 | 18.0% | n/a (not a document source) | player personal data | verified |
| Jira: tickets-a | tickets (bugs, tasks, stories) with comments and history | 9,640 tickets | unknown | 2014-02-03 to 2026-11-03 | 71.0% | n/a (not a document source) | - | verified |
| BigQuery: analytics-a | telemetry and analytics tables | 3,920,000,000 rows | 1,420.0 | 2021-05-20 to 2026-11-04 | 12.0% | n/a (not a document source) | player personal data | verified |
| SQL database: players-db | database tables and rows | 41,300,000 rows | 8.1 | 2021-05-20 to 2026-10-31 | 15.0% | n/a (not a document source) | player personal data | verified |
| Shared drive or folder export: drive-a | documents, images and other files | 184,000 files | 2,310.0 | 2011-03-14 to 2026-11-04 | 78.0% | retained, not exported yet | platform nda | verified |
| Art and audio library: art-nas | art and audio source, exports, engine content, localisation | 412,000 creative files | 5,840.0 | 2011-03-20 to 2026-11-02 | 71.0% (est.) | unknown (a file listing shows the current version only) | third party middleware | verified |
| Machine or drive: build-server | files of every kind, build logs, crash dumps, profiling captures | 1,920,000 files | 7,200.0 | 2017-02-01 to 2026-11-04 | unknown | unknown (a file listing shows the current version only) | - | verified |
| Perforce server, content depots (retired 2019) | art and engine content revisions | 18,600 changelists | 2,900.0 | 2011-03 to 2019-06 | 100.0% | every revision kept and exportable (Perforce) | third party middleware | verified |
| Confluence (cloud) | design documents, specs, post-mortems with page history | 12,800 pages | 38.0 | 2013-09 to 2026-11 | 66.0% | retained and exportable (61,000 page versions) | - | verified |
| Google Workspace (admin console) | user accounts (mail and drive counted separately) | 58 accounts, former staff included | unknown | 2011-03 to 2026-11 | unknown | drive versions retained (30 days) | staff personal data | verified |
| Jenkins (build history, retired 2023) | build jobs, results and logs | 61,400 builds | 240.0 | 2017-02 to 2023-08 | 83.0% | n/a | - | verified |
| Sentry | crash and error events with call stacks | 1,284,000 events | unknown | 2019-08 to 2026-11 | 41.0% (est.) | n/a | player personal data | verified |
| GameAnalytics (dashboard) | player events and installs (raw events are in BigQuery) | 2,950,000 installs | unknown | 2021-05 to 2026-11 | 22.0% | n/a | player personal data | verified |
| Steam (partner site) | units, reviews | 1,240,000 units (self) | unknown | 2013-10 to 2026-11 | unknown | n/a | - | self reported |
| HubSpot (CRM) | contacts, companies, deals | 2,860 contacts | unknown | 2018-01 to 2026-11 | unknown | n/a | staff personal data | verified |
| Xero (finance) | transactions | 148,000 transactions | unknown | 2012-01 to 2026-11 | unknown | n/a | staff personal data | verified |
| HR system (cloud) | employee records (excluded from licensing by default) | 168 employee records (self) | unknown | 2022-03 to 2026-11 | unknown | n/a | staff personal data | self reported |
| IT service desk (Jira Service Management) | IT tickets | 3,420 tickets | unknown | 2018-04 to 2026-11 | 62.0% | n/a | staff personal data | verified |
| App Store Connect (not measured yet) | Analytics (Tools tab) | unknown | unknown | 2021 to 2026 | unknown | unknown | - | self reported |
| Google Play Console (not measured yet) | Analytics (Tools tab) | unknown | unknown | 2021 to 2026 | unknown | unknown | - | self reported |
| Firebase (not measured yet) | Infra & databases (Tools tab) | unknown | unknown | 2021 to 2026 | unknown | unknown | - | self reported |

Category status (every category of SKILL.md section 2):

| Category | Status | Tools | Restriction flags |
|---|---|---|---|
| Source control | inspected | Perforce (2011-2019), GitHub + LFS (2019-) | client owned, platform nda, third party middleware |
| Work tracking | inspected | Jira, Trello (early) | - |
| Design & knowledge | inspected | Confluence, Google Docs | - |
| Builds & CI | inspected | Jenkins (to 2023), GitHub Actions | - |
| Crash & error reports | inspected | Sentry, Unreal Crash Reporter | - |
| Performance & profiling | inspected | Unreal Insights, Unity Profiler, PIX | - |
| Telemetry & player analytics | inspected | GameAnalytics, BigQuery | player personal data |
| QA & playtesting | self reported | Spreadsheets, certification reports | - |
| Art & animation source | inspected | Photoshop, Maya, Blender, Substance, ZBrush | - |
| Engine content | inspected | Unreal assets, Unity scenes | - |
| Audio | inspected | FMOD, WAV source | third party middleware |
| Narrative & localisation | inspected | Ink, spreadsheets | - |
| Production & client management | self reported | Excel milestone schedules, contracts | - |
| Communication | inspected | Google Workspace, Slack, Discord | staff personal data |
| Player support & community | inspected | Discord community, store reviews | player personal data |
| Live ops & backend | inspected | PlayFab, Firebase | player personal data |
| Business systems | inspected | Xero, HubSpot, HR system, IT service desk | staff personal data |
| Servers & local storage | inspected | NAS, build server, two backup drives | platform nda |

Statuses: inspected 16, exists inaccessible 0, self reported 2, confirmed not used 0, unknown 0.
Connectors check: ads: none used (4 confirmed not used, unknown: Unity Ads); backend: Firebase (self reported), PlayFab (inspected) (7 confirmed not used); store: Google Play Console (exists inaccessible), App Store Connect (exists inaccessible), Steam (self reported) (0 confirmed not used); telemetry: GA4 / BigQuery (inspected), GameAnalytics (inspected) (4 confirmed not used).
Tools tab: 252 tools listed; used 18, not used 5, not sure 2, blank 227. Still to ask about: Trello, Unity Ads.

## E. Code

| Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits | Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| repo-a: Game A | own_game | unreal 5.3 | git | 230,269 | C++ | 1,240 | 71,800 | 1,480 | 21 (est.) | 612 | unknown | 640 | 46 | 2019-03-04 / 2023-10-20 | 18,400 (est.) / 5,260 |
| repo-b: Prototype G | prototype | unreal 5.3 | git | 2,421 | C++ | 410 | 28,600 | 342 | 6 (est.) | 120 | unknown | 52 | 3 | 2024-03-11 / 2025-01-24 | 2,310 (est.) / 880 |
| repo-c: Game F | own_game | unity 2021.3 | git | 281,481 | C# | n/a | n/a | 1,960 | 14 (est.) | 805 | unknown | 720 | 88 | 2021-04-06 / 2026-10-28 | 9,120 (est.) / 4,410 |
| repo-d: Game F (Switch branch) | own_game | unity 2021.3 | git | 265,958 | C# | n/a | n/a | 1,337 | 12 (est.) | 260 | unknown | 742 | 90 | 2021-04-06 / 2025-09-30 | 9,480 (est.) / 4,560 |
| repo-e: Game D | own_game | in-house C++ engine | perforce | 405,374 | C++ | n/a | n/a | 2,940 | 13 (est.) | unknown | unknown | 1,180 | 61 | 2011-05-02 / 2018-12-14 | 0 (est.) / 0 |
| repo-f: Tool J | tool | none (Python, Qt) | git | 31,326 | Python | n/a | n/a | 210 | 7 (est.) | 64 | unknown | 71 | 22 | 2019-06-03 / 2026-09-30 | 0 (est.) / 0 |
| **Total** | | | | **967,526** | | **1,650** | **100,400** | **7,162** | **29 (est.) (lower bound; at most 42 if nobody worked in both)** | **1,861 (est.) (lower bound: 1 of 6 unknown)** | | **3,405** | **310** | 2011-05-02 / 2026-10-28 | 39,310 (est.) / 15,110 |

- **Commits (Total row): 7,162 distinct**, the headline; the per-repo sum is 8,269. How: distinct hashed commit ids across 6 repos.
  - repo-c and repo-d share 1,107 commits (a fork, copy or mirror): counted once.
- **Own lines of code (Total row): 967,526**; the per-repo sum is 1,216,829. How: distinct own-code file contents across 6 repos; 249,303 lines in files that appear in more than one repo are counted once.
- **Contributors (Total row):** people merged across 5 repos on hashed identities; repo-e cannot be merged (no hashed identities), so the larger figure is shown as a lower bound. Bots are not people.
- **Perforce (repo-e):** 2,940 submitted changelists across 2 streams or paths, each changelist once (every stream's history added); code counted once, from the latest working stream.
- PRs: the total where the hosting service gave it, otherwise merged PRs seen in git history; % merged needs the service's PR list.

What was excluded and why:

- Unity Asset Store packages: 692 files, 124,300 lines (repo-c, repo-d).
- vendored libraries (ThirdParty/, External/, vendor/): 276 files, 89,800 lines (repo-a, repo-c, repo-d, repo-e, repo-f).
- third-party plugins (CreatedBy not the studio): 252 files, 45,700 lines (repo-a, repo-b).
- generated code (*.generated.h, *.gen.cpp, *.Designer.cs, minified files): 64 files, 10,600 lines (repo-c, repo-d, repo-e).
- bought content (Fab/Marketplace packs, Megascans): 31 files, 5,200 lines (repo-a).
- files whose copyright header names another company (listed privately for the studio to confirm): 7 files, 2,540 lines (repo-a, repo-e).
- a file whose content appears twice in the repo (counted once): 15 files, 1,650 lines (repo-a, repo-c).
- template content (StarterContent, ThirdPerson, FirstPerson, Mannequins, LevelPrototyping): 17 files, 1,390 lines (repo-a, repo-b).
- Epic template code (copyright header names Epic Games): 12 files, 960 lines (repo-a).
- UE build rules (*.Build.cs, *.Target.cs): Epic template code: 18 files, 650 lines (repo-a, repo-b).
- repo-a: 1 template and 2 bought top-level Content folders, with their Blueprints (settled with the studio).
- repo-b: 1 template and 0 bought top-level Content folders, with their Blueprints (settled with the studio).
- Shared files across repos (forks and copies): 249,303 lines counted once.

## F. Traceable work

| Workflow | Output | Inputs it links to | How to count | Approx. cases |
|---|---|---|---|---|
| Bug → code fix | Submitted changelist/commit | Bug ticket + code before fix | Resolved bugs whose fix changelist names the ticket key | 997 |
| Design doc → implementation | Changelists | Design page version before work | Design pages linked to tickets/changelists | 1,180 (est.) |
| Perf capture → optimisation | Write-up + changelist | Capture + budget missed | Resolved perf-labelled issues with a capture | 214 |
| Broken build → fix | Changelist that made it pass | Failing build log + job config | Failed→fixed build pairs in CI history | 4,820 |
| Milestone → delivery notes | Delivery notes / milestone report | Scope + tickets closed + changelists | Milestones delivered (client work) | 46 (self) |
| Change request → estimate | Estimate / updated schedule | Client request + schedule before | Producer's count | 38 (self) |
| Art brief → asset | Final asset | Brief, references, feedback rounds | Art tasks with brief + final file | 2,630 (est.) |

Method used for each number (one number per workflow, no ranges):

- Bug → code fix: 997, verified: resolved bug keys from 1 ticket export that a commit message names in 5 repos, matched on hashed keys; each bug once.
- Design doc → implementation: 1,180, estimated: Confluence design pages whose page history predates the Jira ticket that links them (REST counts; 1 in 10 checked by hand).
- Perf capture → optimisation: 214, verified: JQL: resolved issues labelled perf with an attached Insights or PIX capture.
- Broken build → fix: 4,820, verified: Jenkins build history: a failed build followed by the next passing build of the same job.
- Milestone → delivery notes: 46, self reported: producer's count of client milestones delivered with notes.
- Change request → estimate: 38, self reported: producer's count of client change requests with an estimate.
- Art brief → asset: 2,630, estimated: Jira art tasks with a brief attached and a final file linked in the art depot; 200 sampled by hand.

## G. Totals

Totals within each unit only: tickets are never added to files, nor messages to rows.

| Total | Value | Notes |
|---|---|---|
| Systems (rows in block D) | 29 | 26 measured, 3 in use but not measured yet |
| Total size (GB) | 20,342.1 (est.) | lower bound: 20 of 29 systems unsized; drives and disks can hold copies of other systems |
| Overall date range | 2011-2026 (15.7 years) | 2011-03-01 to 2026-11-04; first dataset start to last dataset end; file dates (disks, drive exports, art) left out |
| Own lines of code | 967,526 | distinct own-code file contents across 6 repos |
| Blueprints / Blueprint nodes | 1,650 / 100,400 | own Content folders of Unreal projects |
| Commits (distinct) | 7,162 | per-repo sum 8,269 |
| Contributors (people) | 29 (est.) (lower bound; at most 42 if nobody worked in both) | people merged across 5 repos on hashed identities; repo-e cannot be merged (no hashed identities), so the larger figure is shown as a lower bound |
| Email messages | 1,184,000 | one unit |
| Chat messages | 2,730,400 | one unit |
| Tickets | 9,640 | one unit |
| Wiki and design pages | 12,800 | one unit |
| Database and telemetry records | 3,961,300,000 | one unit |
| Files on shared drives | 184,000 | one unit |
| Peak unique people in a year | 41 (est.) | 2019, staff sheet |

## H. Buyer intake summary

One row per item, so any buyer's intake form can be filled from it. `unknown` where not established.

| Section | Field | Value | Label |
|---|---|---|---|
| Company | Name | Mossbell Studios | verified |
| Company | Date founded | 2011 | verified |
| Company | Contact name and title | filled in by the studio on the buyer's form (no names in this manifest) | not applicable |
| Company | Date completed | 2026-11-27 | verified |
| Staff by year | Full-time and contractor or part-time, US / non-US | see the table below and block B | verified |
| Productivity suite (M365, Google Workspace) | Peak active users | 52 | verified |
| Productivity suite (M365, Google Workspace) | Current active users | 29 | verified |
| Productivity suite (M365, Google Workspace) | Mailboxes | 58 | verified |
| Productivity suite (M365, Google Workspace) | Mailbox storage (GB) | 386 | verified |
| Productivity suite (M365, Google Workspace) | Drive storage (GB) | 2,310 | verified |
| Productivity suite (M365, Google Workspace) | Years of use | 2011-2026 (15.7 years) | verified |
| Chat (Slack, Teams, Discord) | Peak members | unknown | unknown |
| Chat (Slack, Teams, Discord) | Current members | unknown | unknown |
| Chat (Slack, Teams, Discord) | Channels | 430 | verified |
| Chat (Slack, Teams, Discord) | Messages | 2,730,400 | verified |
| Chat (Slack, Teams, Discord) | Years | 2015-2026 (11.8 years) | verified |
| Work management (Jira and similar) | Projects | 5 | verified |
| Work management (Jira and similar) | Tickets | 9,640 | verified |
| Work management (Jira and similar) | Years | 2014-2026 (12.7 years) | verified |
| Knowledge (Confluence, Notion) | Peak users | 44 | verified |
| Knowledge (Confluence, Notion) | Current users | 26 | verified |
| Knowledge (Confluence, Notion) | Spaces | 42 | verified |
| Knowledge (Confluence, Notion) | Pages | 12,800 | verified |
| CRM | Users | 4 | verified |
| CRM | Contacts | 2,860 | verified |
| CRM | Companies | 410 | verified |
| CRM | Deals | 133 | verified |
| IT service desk | Tickets | 3,420 | verified |
| IT service desk | Years | 2018-2026 (8.6 years) | verified |
| ERP / finance | Users | 6 | verified |
| ERP / finance | Transactions | 148,000 | verified |
| HR system | Historical employee records | 168 | self reported |
| Databases & telemetry | Databases | 3 | verified |
| Databases & telemetry | Records | 3,961,300,000 | verified |
| Databases & telemetry | Queries or events | 3,920,000,000 | verified |
| Codebase | repo-a | platform git; engine unreal 5.3; contributors 21 (est.); own LOC 230,269; Blueprints 1,240, nodes 71,800 | estimated |
| Codebase | repo-b | platform git; engine unreal 5.3; contributors 6 (est.); own LOC 2,421; Blueprints 410, nodes 28,600 | estimated |
| Codebase | repo-c | platform git; engine unity 2021.3; contributors 14 (est.); own LOC 281,481; Blueprints n/a, nodes n/a | estimated |
| Codebase | repo-d | platform git; engine unity 2021.3; contributors 12 (est.); own LOC 265,958; Blueprints n/a, nodes n/a | estimated |
| Codebase | repo-e | platform perforce; engine in-house C++ engine; contributors 13 (est.); own LOC 405,374; Blueprints n/a, nodes n/a | estimated |
| Codebase | repo-f | platform git; engine none (Python, Qt); contributors 7 (est.); own LOC 31,326; Blueprints n/a, nodes n/a | estimated |
| Studio extras | Perforce changelists | 21,540 | verified |
| Studio extras | Perforce size (GB) | 2,900 (lower bound: 1 of 2 unknown) | estimated |
| Studio extras | Builds (CI history or build logs) | 61,400 | verified |
| Studio extras | Crash reports | 1,284,000 | verified |
| Studio extras | Profiling captures | 412 | estimated |
| Studio extras | Art source files | 96,400 | verified |
| Studio extras | Audio source files | 58,200 | verified |
| Studio extras | Traceable-work counts (block F) | Bug → code fix 997; Design doc → implementation 1,180 (est.); Perf capture → optimisation 214; Broken build → fix 4,820; Milestone → delivery notes 46 (self); Change request → estimate 38 (self); Art brief → asset 2,630 (est.) | estimated |
| Notes | Caveats, migrations, restrictions, estimates | history: porting team acquired in 2016; on-premise Perforce server retired for GitHub in 2019; HR system migrated in 2022; restrictions recorded: client owned, platform nda, player personal data, staff personal data, third party middleware; staff unknown for 2022; estimated figures are marked (est.) and their methods stated (44 so far in this manifest) | not applicable |

Staff by year for the intake form (unique people in each group):

| Group | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Full-time US | 3 | 5 | 7 | 9 | 10 | 12 | 14 | 15 | 16 (est.) | 15 (est.) | 14 (self) | unknown | 12 | 11 | 11 | 10 |
| Full-time non-US | 0 | 0 | 1 | 2 | 3 | 6 | 8 | 9 | 10 (est.) | 9 (est.) | 8 (self) | unknown | 7 | 7 | 6 | 6 |
| Contractor or part-time US | 1 | 1 | 2 | 2 | 3 | 3 | 4 | 4 | 4 (est.) | 3 (est.) | 3 (self) | unknown | 3 | 2 | 2 | 2 |
| Contractor or part-time non-US | 0 | 1 | 1 | 2 | 3 | 4 | 4 | 5 | 5 (est.) | 5 (est.) | 4 (self) | unknown | 5 | 5 | 5 | 5 |

## Counting definitions

- **Unique people (year):** everyone who worked that year, employees, contractors, freelancers and outsourcing-partner people working in the studio's tools; one person with several accounts counts once; bots, client observers and publisher accounts are not staff.
- **Average headcount:** person-days worked in the year / 365 (one person for six months = 1 unique person, about 0.5 average). The current year is year to date.
- **Own lines of code:** non-blank lines (comments included) in code files, after the section 8 exclusions (engine source, third-party plugins, bought or template content, build rules, vendored and generated code, files with another company's copyright header); a file whose content appears twice, in one repo or across repos, counts once.
- **Blueprints and Blueprint nodes:** own Blueprint assets and their graph nodes from the Blueprint counter (identical Blueprints once), the stand-in for lines of code in Unreal projects; plugins and bought or template Content folders excluded.
- **Commits (distinct):** commits and Perforce changelists in the measured history; a commit present in several repos (a fork, copy, mirror or stream) counts once, matched on salted hashed ids (`commits.sha256.txt`). The per-repo sum is shown next to it. Pre-2025 = before 2025-01-01; pre-Nov-2022 (pre-ChatGPT) = before 2022-11-30.
- **Contributors (people):** commit authors without bots or agents, merged on email, GitHub login and normalised name, and across repos on hashed identities; people, not accounts.
- **Volumes:** each system reports its own unit (messages, tickets, pages, rows, files, changelists); units are never added together. GB = 10^9 bytes.
- **Pre-Nov-2022 share:** the share of a system's dated items before 2022-11-30, which buyers treat as proof of human work.
- **Years of operation / date range:** from the first dataset's start to the last dataset's end; file dates (disks, drive and folder exports, art libraries) are left out: copied or stock files say nothing about when the studio worked.
- **Traceable work:** finished cases whose output and inputs can be linked (block F); bug to fix = resolved bug tickets whose key a commit message names, matched on hashed keys.
- **Labels:** verified = measured within the stated scope; estimated = calculated from a sample or assumption (method stated); self-reported = told, not measured; unknown = not established (never 0); n/a = not applicable.

## The smallest set of next inputs that would improve the numbers

1. Staff records for 2022 (payroll or HR export): those years are unknown in block B.
2. Payroll or HR exports for 2019, 2020, 2021, to turn estimated or self-reported headcounts into verified ones.
3. Hashed people lists for repo-e (for Perforce, the studio's mapping of accounts to people), so contributors can be merged across all repos instead of shown as a lower bound.
4. Answers for the tools marked 'Not sure': Trello, Unity Ads.
5. Counts for systems in use but not measured yet: App Store Connect, Google Play Console, Firebase.
6. Whether prior versions are kept and exportable for: Art and audio library: art-nas, Machine or drive: build-server.
7. A status for the connectors Unity Ads.
8. Buyer intake fields still unknown (admin reports or the tool's analytics page): Chat: peak members; Chat: current members.

## Appendix: totals only, by repo and by system

The same studio's figures with no per-project split: headline totals, communications, files and one row per repo (neutral labels).

| Item | Value | Notes |
|---|---|---|
| Repos | 6 | code results in this folder |
| Commits (distinct) | 7,162 | per-repo sum 8,269 |
| Commits before 2025-01-01 | 6,321 | distinct |
| Commits before 2022-11-30 (pre-ChatGPT) | 4,835 | distinct |
| Own lines of code | 967,526 | SKILL.md section 8 rules; shared files once |
| Blueprints / Blueprint nodes | 1,650 / 100,400 | Unreal projects only |
| Contributors (people) | 29 (est.) (lower bound; at most 42 if nobody worked in both) | people merged across 5 repos on hashed identities; repo-e cannot be merged (no hashed identities), so the larger figure is shown as a lower bound |
| Years of operation | 15.7 | 2011-03-01 to 2026-11-04: first dataset start to last dataset end |
| Installs / users | 4,190,000 (self) / 2,610,000 | separate units; installs summed across stores and analytics, users from analytics |

Communications (totals per system type):

| System type | Systems | Containers | Messages |
|---|---|---|---|
| Email | 1 | 58 mailboxes | 1,184,000 |
| Chat | 2 | 430 channels | 2,730,400 |
| Meetings | none measured | unknown | unknown |

Files (shared drives, NAS, disks):

| Where | Files | Size (GB) |
|---|---|---|
| Shared drive or folder export: drive-a | 184,000 | 2,310.0 |
| Art and audio library: art-nas | 412,000 | 5,840.0 |
| Machine or drive: build-server | 1,920,000 | 7,200.0 |

Code repos:

| Repo | Engine / language | Own LOC | Commits | Contributors (people) | First / last commit | Pre-2025 share | Blueprints / nodes |
|---|---|---|---|---|---|---|---|
| repo-a | unreal 5.3 / C++ | 230,269 | 1,480 | 21 (est.) | 2019-03-04 / 2023-10-20 | 100.0% | 1,240 / 71,800 |
| repo-b | unreal 5.3 / C++ | 2,421 | 342 | 6 (est.) | 2024-03-11 / 2025-01-24 | 93.6% | 410 / 28,600 |
| repo-c | unity 2021.3 / C# | 281,481 | 1,960 | 14 (est.) | 2021-04-06 / 2026-10-28 | 66.9% | n/a / n/a |
| repo-d | unity 2021.3 / C# | 265,958 | 1,337 | 12 (est.) | 2021-04-06 / 2025-09-30 | 91.1% | n/a / n/a |
| repo-e | in-house C++ engine / C++ | 405,374 | 2,940 | 13 (est.) | 2011-05-02 / 2018-12-14 | 100.0% | n/a / n/a |
| repo-f | none (Python, Qt) / Python | 31,326 | 210 | 7 (est.) | 2019-06-03 / 2026-09-30 | 75.2% | n/a / n/a |
| **Total** | | **967,526** | **7,162** (distinct) | **29 (est.) (lower bound; at most 42 if nobody worked in both)** | | 88.3% | **1,650** / **100,400** |

Labels on the figures in this manifest: verified 319, estimated 60, self reported 18, unknown 56, not applicable 24.


<!-- manifest inputs: e958407853f75a173203520b8fcbc1727d3e345a9004e09eea5965dd2443ee12 -->
