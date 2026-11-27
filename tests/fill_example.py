#!/usr/bin/env python3
"""Fill a studio.py workspace with synthetic results for the made-up studio "Lanternfish Interactive".

Used by tests/selftest.sh and to rebuild examples/lanternfish/out. Every value here is invented.
Usage: python3 tests/fill_example.py <out>
"""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
staff = json.loads((out / "staff.json").read_text())

cats = json.loads((out / "categories.json").read_text())
for key, row in cats["categories"].items():
    s = staff["systems"].get(key, {})
    row["status"] = s.get("status") or "unknown"
    row["tools"] = [t.strip() for t in (s.get("tools") or "").split(",") if t.strip()]
    row["years"] = s.get("years")
cats["categories"]["source_control"]["restriction_flags"] = ["client_owned", "third_party_middleware"]
cats["categories"]["telemetry"]["restriction_flags"] = ["player_personal_data"]
cats["categories"]["business_systems"]["restriction_flags"] = ["staff_personal_data"]
cats["categories"]["builds_ci"]["build_logs"] = {"value": None, "label": "unknown",
                                                 "notes": "server powered off"}
(out / "categories.json").write_text(json.dumps(cats, indent=2) + "\n")

conns = json.loads((out / "connectors.json").read_text())
used = {"GameAnalytics": "self_reported", "Firebase": "self_reported", "PlayFab": "self_reported",
        "Google Play Console": "exists_inaccessible", "App Store Connect": "exists_inaccessible",
        "Steam": "self_reported", "AdMob": "self_reported", "Unity Ads": "unknown"}
for name, row in conns["connectors"].items():
    row["status"] = used.get(name, "confirmed_not_used")
(out / "connectors.json").write_text(json.dumps(conns, indent=2) + "\n")

# A synthetic per-repo code result in the labelled-number shape: one block-E code table row (SKILL.md section 8)
# for an Unreal project, with Blueprint figures as the Blueprint counter (scripts/count_blueprints.py) reports them.
code = {
    "schema": "october.measure/v1", "kind": "code", "repo_label": "repo-a",
    "project": "Prototype E", "type": "prototype", "engine": "Unreal 5.3", "vcs": "Git (GitHub)",
    "own_loc": {"value": 41200, "label": "verified", "scope": "default branch, own code only (section 8 exclusions)"},
    "primary_language": "C++",
    "blueprints": {"value": 312, "label": "verified", "method": "scripts/count_blueprints.py",
                   "scope": "own Content folders only; plugins and bought or template folders excluded"},
    "blueprint_nodes": {"value": 18940, "label": "verified", "method": "scripts/count_blueprints.py",
                        "scope": "own Content folders only, includes 9 level blueprints (1,210 nodes)"},
    "commits": {"value": 2140, "label": "verified", "scope": "all branches"},
    "contributors": {"value": 6, "label": "verified", "scope": "people, identities merged, bots excluded"},
    "prs": {"value": 318, "label": "verified"},
    "pct_merged": {"value": 91.5, "label": "verified", "unit": "% of PRs"},
    "source_files": {"value": 412, "label": "verified"},
    "test_files": {"value": 37, "label": "verified"},
    "first_commit": "2023-04", "last_commit": "2024-02",
    "assets_own": {"value": 4, "label": "verified", "unit": "top-level Content folders", "notes": "settled with the studio"},
    "assets_excluded": {"value": 2, "label": "verified", "unit": "top-level Content folders",
                        "notes": "StarterContent and one bought marketplace pack"},
    "pre_2025_commits": {"value": 2140, "label": "verified"},
    "pre_chatgpt_commits": {"value": 0, "label": "verified", "notes": "project started 2023-04"},
    "blueprint_counter": {"lfs_pointers": {"value": 0, "label": "verified"},
                          "cooked": {"value": 0, "label": "verified"},
                          "unreadable": {"value": 0, "label": "verified"}},
    "excluded": ["Engine source (not in repo)", "Plugins/ (third-party, CreatedBy not the studio)",
                 "*.Build.cs and *.Target.cs", "Content/StarterContent", "one bought marketplace pack"],
}
p = out / "code" / "repo-a"
p.mkdir(parents=True, exist_ok=True)
(p / "measure.json").write_text(json.dumps(code, indent=2) + "\n")
(p / "report.md").write_text(
    "# repo-a: code table (block E)\n\nSynthetic. Every figure is labelled verified.\n\n"
    "| Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits "
    "| Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
    "| Prototype E | prototype | Unreal 5.3 | Git (GitHub) | 41,200 | C++ | 312 | 18,940 | 2,140 "
    "| 6 | 318 | 91.5% | 412 | 37 | 2023-04 / 2024-02 | 4 / 2 Content folders |\n"
    "| **Total** | | | | **41,200** | | **312** | **18,940** | **2,140** | **6** | **318** | | **412** | **37** "
    "| 2023-04 / 2024-02 | 4 / 2 |\n\n"
    "Blueprint counter: 0 LFS pointers, 0 cooked, 0 unreadable files, so the Blueprint counts are complete.\n\n"
    "Excluded and why: engine source (not the studio's), `Plugins/` (third-party), `*.Build.cs` / `*.Target.cs` "
    "(Epic build rules), `Content/StarterContent` (template), one bought marketplace pack.\n")
