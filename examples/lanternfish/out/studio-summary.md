# Studio summary

Written by `studio.py summary` from the measure.json files, `staff.json`, `tools.json`, `categories.json` and `connectors.json` in this folder. One studio, counts only: no names, no money figures. Every number carries a label: plain = verified, (est.) = estimated, (self) = self-reported; `unknown` and `n/a` are written out, never as 0. Repos appear under their folder labels only.

Measured here: 1 code result, 0 data results, 0 art results, 0 disk results.

## 1. Headline totals

| Item | Value | Notes |
|---|---|---|
| Repos | 1 | code results in this folder |
| Commits | 2,140 | summed across repos; repos that share history are not de-duplicated here |
| Commits before 2025-01-01 | 2,140 | |
| Commits before 2022-11-30 (pre-ChatGPT) | 0 | |
| Own lines of code | 41,200 | SKILL.md section 8 rules |
| Blueprints / Blueprint nodes | 312 / 18,940 | Unreal projects only |
| Contributors (people) | 6 | one repo |
| Years of operation | 0.8 | 2023-04-01 (code) to 2024-02-01 (code): first dataset start to last dataset end; disk file dates are left out |
| Founded (staff sheet) | 2014 | year, from the Studio facts sheet |
| Installs / users | unknown / unknown | separate units; not measured by these skills (store consoles and telemetry, if exported) |

## 2. Communications

No email or chat export measured (measure-data). Status: see section 9.

## 3. Files

No drive export or disk scan measured (measure-data `files`, measure-disk).

## 4. Code repos (block E)

| Repo | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits | Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Pre-2025 share | Assets own / excluded |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| repo-a | prototype | Unreal 5.3 | Git (GitHub) | 41,200 | C++ | 312 | 18,940 | 2,140 | 6 | 318 | 91.5% | 412 | 37 | 2023-04 / 2024-02 | 100.0% | 4 / 2 |
| **Total** | | | | **41,200** | | **312** | **18,940** | **2,140** | **6** | **318** | | **412** | **37** | 2023-04 / 2024-02 | 100.0% | 4 / 2 |

Contributors total: one repo. PRs: the total where known, otherwise the merged PRs seen in git history. Repo labels are the folder names under `code/`.

## 5. Telemetry, databases and backends

No database or warehouse export measured (measure-data `sql`, `bigquery`).

Connectors check (`connectors.json`):

| Group | Used or exists | Confirmed not used | Unknown or no status |
|---|---|---|---|
| ads | AdMob (self reported) | 3 | Unity Ads |
| backend | Firebase (self reported), PlayFab (self reported) | 7 | - |
| store | Google Play Console (exists inaccessible), App Store Connect (exists inaccessible), Steam (self reported) | 0 | - |
| telemetry | GameAnalytics (self reported) | 5 | - |

## 6. Art, audio and engine content

No art, audio or engine content measured (measure-art).

Unreal Blueprints (from the code results): 312 Blueprints, 18,940 nodes.

## 7. Work tracking, design docs, QA and pipeline

No ticket, wiki or disk result measured yet; see the category statuses in section 9.

## 8. Staff by year (sheet plus git)

| Year | Unique people | Full-time US | Full-time non-US | Contractor US | Contractor non-US | Outsourced | Average headcount | Label | Git authors (people) |
|---|---|---|---|---|---|---|---|---|---|
| 2014 | 3 | 3 | 0 | 0 | 0 | 0 | 2.1 | verified | - |
| 2015 | 6 | 4 | 0 | 1 | 1 | 0 | 4.8 | verified | - |
| 2016 | 11 | 6 | 1 | 2 | 2 | 0 | 8.9 | verified | - |
| 2017 | 18 | 8 | 3 | 2 | 3 | 2 | 14.2 | verified | - |
| 2018 | 24 | 9 | 5 | 3 | 4 | 3 | 19.5 | verified | - |
| 2019 | 27 (est.) | 10 (est.) | 6 (est.) | 3 (est.) | 4 (est.) | 4 (est.) | 22 (est.) | estimated | - |
| 2020 | 22 (est.) | 9 (est.) | 6 (est.) | 2 (est.) | 3 (est.) | unknown | 18.4 (est.) | estimated | - |
| 2021 | 20 (self) | 9 (self) | 5 (self) | 2 (self) | 4 (self) | unknown | 17.1 (self) | self_reported | - |
| 2022 | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown | - |
| 2023 | 17 | 8 | 4 | 2 | 3 | 0 | 14.6 | verified | - |
| 2024 | 15 | 7 | 4 | 1 | 3 | 0 | 13 | verified | - |
| 2025 | 14 | 7 | 3 | 1 | 3 | 0 | 12.2 | verified | - |
| 2026 | 12 | 6 | 3 | 1 | 2 | 0 | 10.4 | verified | - |

The staff sheet is authoritative for headcount; git authors corroborate it (one repo).
Peak unique people (sheet): 27 (est.) in 2019.

## 9. Category statuses, restrictions and labels

| Category | Status | Tools | Restriction flags |
|---|---|---|---|
| Source control | inspected | Perforce (2014-2019), GitHub + LFS (2019-) | client_owned, third_party_middleware |
| Work tracking | self_reported | Jira, Trello (early) | - |
| Design & knowledge | self_reported | Confluence, Google Docs | - |
| Builds & CI | exists_inaccessible | Jenkins, GitHub Actions | - |
| Crash & error reports | self_reported | Sentry, Crashlytics | - |
| Performance & profiling | self_reported | Unreal Insights, Unity Profiler | - |
| Telemetry & player analytics | self_reported | GameAnalytics, Firebase | player_personal_data |
| QA & playtesting | self_reported | Spreadsheets, certification reports | - |
| Art & animation source | inspected | Photoshop, Blender, Substance | - |
| Engine content | inspected | Unity scenes, Unreal assets | - |
| Audio | self_reported | FMOD, WAV source | - |
| Narrative & localisation | self_reported | Ink, spreadsheets | - |
| Production & client management | self_reported | Excel milestone schedules, contracts | - |
| Communication | self_reported | Google Workspace, Slack, Discord (internal) | - |
| Player support & community | self_reported | Discord community, store reviews | - |
| Live ops & backend | self_reported | Firebase, PlayFab | - |
| Business systems | self_reported | Xero | staff_personal_data |
| Servers & local storage | inspected | NAS, two backup drives | - |

Statuses: inspected 4, exists inaccessible 1, self reported 13, confirmed not used 0, unknown 0.
Projects (staff sheet): 8; ownership own 5, client-owned 2, unclear 1.
Tools tab: 240 tools listed; used 15, not used 4, not sure 2, blank 219. Still to ask about: Trello, Unity Ads.

Labels on the numbers in this summary: verified 97, estimated 14, self reported 6, unknown 11, not applicable 0.

