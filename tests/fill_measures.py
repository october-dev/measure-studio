#!/usr/bin/env python3
"""Write synthetic sibling results in the shapes measure-code, measure-data, measure-art and measure-disk produce.

Used by tests/selftest.sh to check `studio.py manifest` on real output shapes (two repos that share one person,
a data run with email, chat, tickets, a wiki, a database and a drive, one art library and one disk scan).
Every value here is invented. Usage: python3 tests/fill_measures.py <out>
"""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
V = {"label": "verified", "scope": "synthetic"}


def put(rel, doc):
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=2) + "\n")


def code(label, commits, pre25, pregpt, own, first, last, persons, unreal=False):
    by_year = {}
    for pr in persons:
        for y in sorted({m[:4] for m in pr["months"]}):
            by_year.setdefault(y, {"unique_people": 0, "active_person_months": 0})["unique_people"] += 1
    return {
        "schema": "october.measure/v1", "kind": "code", "tool": "measure-code", "tool_version": "0.8.3", "mode": "full", "estimate": False,
        "sync": {"status": "fetched"},
        "label": label, "span": {"first": first, "last": last},
        "git": {"commits": commits, "first_commit": first, "last_commit": last, "pre_cutoff_commits": pre25,
                "pre_chatgpt_commits": pregpt},
        "tree": {"source_files": 300},
        "tests": {"test_files": 20},
        "cutoffs": {"pre_2025": {"date": "2025-01-01", "count": pre25, "label": "verified"},
                    "pre_chatgpt": {"date": "2022-11-30", "count": pregpt, "label": "verified"}},
        "people": {"merged_people": len(persons), "by_year": by_year, "persons": persons, "label": "estimated",
                   "method": "synthetic"},
        "restrictions": {"ownership": "own", "flags": {
            "third_party_middleware": {"value": True, "label": "verified", "method": "synthetic"},
            "secrets": {"value": False, "label": "estimated", "method": "synthetic"}}},
        "own_code": {"own_loc": own, "assets_own": 10, "assets_excluded": 2, "label": "verified"},
        "engine_content": {"blueprints": 40 if unreal else None, "blueprint_nodes": 2500 if unreal else None},
        "code_table": {"project": label, "type": "own_game", "engine": "unreal 5.2" if unreal else "unity 2021.3",
                       "vcs": "git", "own_loc": own, "primary_language": "C++" if unreal else "C#",
                       "blueprints": 40 if unreal else None, "blueprint_nodes": 2500 if unreal else None,
                       "commits": commits, "contributors_people": len(persons), "prs_merged": 50, "prs_total": None,
                       "pct_merged": None, "source_files": 300, "test_files": 20, "first_commit": first,
                       "last_commit": last, "assets_own": 10, "assets_excluded": 2},
        "labels": {"git.commits": V, "own_code.own_loc": V, "people.merged_people": {"label": "estimated", "method": "s"},
                   "engine_content.blueprints": V if unreal else {"label": "not_applicable", "method": "no Unreal"},
                   "engine_content.blueprint_nodes": V if unreal else {"label": "not_applicable", "method": "no Unreal"},
                   "code_table.prs_total": {"label": "unknown", "method": "s"},
                   "code_table.pct_merged": {"label": "unknown", "method": "s"},
                   "own_code.assets_own": {"label": "estimated", "method": "s"}},
    }


shared = {"key": "aaaa000000000001", "tokens": ["aaaa000000000001", "bbbb000000000001"],
          "months": ["2018-02", "2019-05"], "commits": 40}
put("code/repo-b/measure.json", code("repo-b", 1000, 1000, 800, 50000, "2018-01-10", "2021-06-30", [
    shared,
    {"key": "aaaa000000000002", "tokens": ["aaaa000000000002"], "months": ["2018-03"], "commits": 10},
    {"key": "aaaa000000000003", "tokens": ["aaaa000000000003"], "months": ["2020-01", "2021-01"], "commits": 5}]))
put("code/repo-c/measure.json", code("repo-c", 500, 400, 100, 20000, "2021-01-05", "2025-03-01", [
    {"key": "cccc000000000001", "tokens": ["cccc000000000001", "bbbb000000000001"], "months": ["2021-02"],
     "commits": 300},
    {"key": "cccc000000000002", "tokens": ["cccc000000000002"], "months": ["2024-05"], "commits": 200}],
    unreal=True))


def src(kind, label, unit, count, counts, first, last, people=0, extra=None):
    d = {"schema": "october.measure/v1", "kind": "data", "tool": "measure-data", "source": kind, "label": label,
         "mode": "full", "estimate": False, "primary_unit": unit, "primary_count": count, "counts": counts,
         "span": {"first": first, "last": last}, "people": {"distinct": people},
         "labels": {"primary_count": V, "span": V},
         "restrictions": {"ownership": "own", "flags": {}}}
    d.update(extra or {})
    return d


put("data/measure.json", {
    "schema": "october.measure/v1", "kind": "data", "tool": "measure-data",
    "sources": [
        src("mbox", "mail-a", "messages", 9000, {"mailboxes": 2, "messages": 9000}, "2016-03-01", "2024-01-01", 300),
        src("slack", "chat-a", "messages", 40000, {"conversations": 30, "messages": 40000}, "2017-01-01",
            "2024-06-01", 25, {"restrictions": {"ownership": "own", "flags": {
                "staff_personal_data": {"value": True, "label": "verified", "method": "synthetic"}}}}),
        src("jira", "tickets-a", "tickets", 7000, {"tickets": 7000, "type_bug": 3000, "type_task": 4000},
            "2018-01-01", "2024-01-01", 12),
        src("notion", "wiki-a", "pages", 1200, {"pages": 1200}, "2019-01-01", "2023-01-01"),
        src("sql", "db-a", "rows", 5000000, {"tables": 30, "rows": 5000000, "dump_bytes": 2000000000},
            "2020-01-01", "2023-12-31"),
        src("files", "drive-a", "files", 8000, {"files": 8000, "bytes": 90000000000}, "2015-06-01", "2024-02-01",
            extra={"by_family": {"image": {"files": 5000, "bytes": 60000000000},
                                 "document": {"files": 3000, "bytes": 30000000000}}}),
    ]})

put("art/nas/measure.json", {
    "schema": "october.measure/v1", "kind": "art", "tool": "measure-art", "mode": "full", "label": "nas",
    "span": {"first": "2017-01-01", "last": "2024-01-01"},
    "totals": {"creative_files": 6000, "native_files": 2000, "export_files": 3000, "engine_asset_files": 1000,
               "creative_bytes": 400000000000},
    "by_application": {"Photoshop": {"files": 1500}, "Blender": {"files": 500}},
    "studio_content": {"audio_middleware": {"wwise_projects": 1, "fmod_projects": 0},
                       "localisation": {"files": 12}, "label": "verified",
                       "engine_content": {"uasset": 900, "umap": 20, "unity": 0, "prefab": 0, "tscn": 0}},
    "labels": {"totals.creative_files": V, "totals.native_files": V, "totals.export_files": V,
               "totals.engine_asset_files": V, "totals.creative_bytes": V},
})

put("disk/build-pc/measure.json", {
    "schema": "october.measure/v1", "kind": "disk", "tool": "measure-disk", "label": "build-pc",
    "span": {"first": "2019-01-01", "last": "2026-11-01"},
    "totals": {"files_scanned": 120000, "bytes_scanned": 800000000000},
    "categories": {"documents": {"label": "Documents", "files": 900, "bytes": 5000000000},
                   "archives": {"label": "Archives", "files": 0, "bytes": 0}},
    "studio": {"build_ci": {"build_logs": 340}, "crash_dumps": {"dumps": 12}, "profiling": {"captures": 3},
               "qa_cert_docs": 4},
    "labels": {"totals.files_scanned": V, "totals.bytes_scanned": V,
               "studio": {"label": "estimated", "method": "file names"}},
})
