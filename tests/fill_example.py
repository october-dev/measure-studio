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

# A synthetic per-repo code result in the labelled-number shape, with the repo-code-metadata stubs.
code = {
    "schema": "october.measure/v1", "kind": "code", "repo_label": "repo-a",
    "own_loc": {"value": 182400, "label": "verified", "scope": "default branch, own code only"},
    "commits": {"value": 9310, "label": "verified"},
    "contributors": {"value": 21, "label": "verified", "scope": "people, identities merged"},
    "pre_2025_commits": {"value": 8120, "label": "verified"},
    "pre_chatgpt_commits": {"value": 6045, "label": "verified"},
    "blueprints": {"value": None, "label": "unknown", "notes": "TODO: repo-code-metadata"},
    "blueprint_nodes": {"value": None, "label": "unknown", "notes": "TODO: repo-code-metadata"},
    "first_commit": "2014-07", "last_commit": "2026-10",
}
p = out / "code" / "repo-a"
p.mkdir(parents=True, exist_ok=True)
(p / "measure.json").write_text(json.dumps(code, indent=2) + "\n")
(p / "report.md").write_text("# repo-a\n\n| Metric | Value | Label |\n|---|---|---|\n| Own LOC | 182,400 | verified |\n"
                             "| Blueprints | unknown (TODO: repo-code-metadata) | unknown |\n")
