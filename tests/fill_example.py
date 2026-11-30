#!/usr/bin/env python3
"""Fill a studio.py workspace with synthetic results for the made-up studio "Mossbell Studios".

Used by tests/selftest.sh and to rebuild examples/mossbell/out. Every value here is invented: the studio, its projects,
people (only as hashed keys), commits (only as hashed ids), tickets, systems and counts. The results take the shapes the
sibling skills write (measure-code 0.6, measure-data, measure-art, measure-disk), plus the hand-filled systems.json and
traceable.json. The output is the same on every run (fixed seed, fixed salts).
Usage: python3 tests/fill_example.py <out>
"""
import datetime as dt
import hashlib
import json
import random
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
R = random.Random(20261127)
COMMIT_SALT = "example-commit-salt"  # invented; a real run keeps a random salt in <out>/.state/commit-salt
LINK_SALT = "example-link-salt"  # invented; a real run keeps a random salt in <out>/.state/link-salt
FP = hashlib.sha256(f"fingerprint|{COMMIT_SALT}".encode()).hexdigest()[:12]
V = {"label": "verified"}


def idh(kind, value):
    return hashlib.sha256(f"{COMMIT_SALT}|{kind}|{value}".encode()).hexdigest()[:16]


def link(kind, value):
    return hashlib.sha256(f"{LINK_SALT}|{kind}|{value}".encode()).hexdigest()[:16]


def day(s):
    return dt.date.fromisoformat(s)


def days_between(first, last, n):
    a, b = day(first), day(last)
    span = (b - a).days
    ds = sorted(a + dt.timedelta(days=R.randint(0, span)) for _ in range(n - 2))
    return [a] + ds + [b]


def write(rel, doc, compact_lists=False):
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    if compact_lists:  # keep long hash lists on one line
        text = re.sub(r'\[\n(\s*"[0-9a-f]{16}",?\n)+\s*\]',
                      lambda m: "[" + ", ".join(re.findall(r'"[0-9a-f]{16}"', m.group(0))) + "]", text)
    p.write_text(text + "\n", encoding="utf-8")


def id_file(path, kind, rows, note):
    head = [f"# measure-code {kind} v1", f"# salt-fingerprint: {FP}", f"# line: {note}",
            "# safe to send: hashes only; the salt stays on the studio's machine, so a line cannot be turned back into "
            "a commit or file, or matched to another studio's list"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(head + [f"{a} {b}" for a, b in sorted(set(rows))]) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- staff sheet statuses -> categories, connectors
staff = json.loads((out / "staff.json").read_text())
cats = json.loads((out / "categories.json").read_text())
for key, row in cats["categories"].items():
    s = staff["systems"].get(key, {})
    row["status"] = s.get("status") or "unknown"
    row["tools"] = [t.strip() for t in (s.get("tools") or "").split(",") if t.strip()]
    row["years"] = s.get("years")
flags = {"source_control": ["client_owned", "platform_nda", "third_party_middleware"],
         "communication": ["staff_personal_data"], "player_support_community": ["player_personal_data"],
         "liveops_backend": ["player_personal_data"], "telemetry": ["player_personal_data"],
         "business_systems": ["staff_personal_data"], "servers_storage": ["platform_nda"],
         "audio": ["third_party_middleware"]}
for k, v in flags.items():
    cats["categories"][k]["restriction_flags"] = v
cats["categories"]["source_control"]["notes"] = ("Game C and Port K code was delivered to the clients and is not held; "
                                                 "Co-dev M ownership unclear (contract to check)")
cats["categories"]["qa_playtest"]["cert_reports"] = {"value": None, "label": "unknown", "notes": "count not taken yet"}
(out / "categories.json").write_text(json.dumps(cats, indent=2) + "\n")

conns = json.loads((out / "connectors.json").read_text())
used = {"GameAnalytics": "inspected", "GA4 / BigQuery": "inspected", "PlayFab": "inspected", "Firebase": "self_reported",
        "Steam": "self_reported", "Google Play Console": "exists_inaccessible", "App Store Connect": "exists_inaccessible",
        "Unity Ads": "unknown"}
for name, row in conns["connectors"].items():
    row["status"] = used.get(name, "confirmed_not_used")
(out / "connectors.json").write_text(json.dumps(conns, indent=2) + "\n")

# ---------------------------------------------------------------- people (hashed only)
POOL = []
for i in range(64):
    start = R.choice([2011, 2011, 2012, 2013, 2014, 2015, 2016, 2016, 2017, 2018, 2019, 2019, 2020, 2021, 2023, 2024])
    end = min(2026, start + R.randint(1, 8))
    toks = sorted([link("email", f"person{i}@studio.example"), link("name", f"person {i}")])
    POOL.append({"toks": toks, "start": start, "end": end})


def people_for(first, last, n, extra=()):
    a, b = day(first).year, day(last).year
    fit = [p for p in POOL if p["start"] <= b and p["end"] >= a]
    R.shuffle(fit)
    chosen = list(extra) + [p for p in fit if p not in extra][:max(0, n - len(extra))]
    persons = []
    for p in chosen:
        lo, hi = max(a, p["start"]), min(b, p["end"])
        months = sorted({f"{R.randint(lo, hi)}-{R.randint(1, 12):02d}" for _ in range(R.randint(2, 14))})
        months = [m for m in months if f"{first[:7]}" <= m <= f"{last[:7]}"] or [first[:7]]
        persons.append({"key": p["toks"][0], "tokens": p["toks"], "months": months, "commits": R.randint(5, 220)})
    persons.sort(key=lambda x: (x["months"][0], x["key"]))
    by_year = {}
    for pr in persons:
        ys = {}
        for m in pr["months"]:
            ys[m[:4]] = ys.get(m[:4], 0) + 1
        for y, n_ in ys.items():
            e = by_year.setdefault(y, {"unique_people": 0, "active_person_months": 0})
            e["unique_people"] += 1
            e["active_person_months"] += n_
    return persons, dict(sorted(by_year.items())), chosen


# ---------------------------------------------------------------- tickets (hashed keys only)
TICKETS = {}  # key -> (type, resolved)
for proj, n in (("GC", 540), ("GA", 4200), ("GF", 3900), ("PG", 600), ("TJ", 400)):
    for i in range(1, n + 1):
        t = R.choices(["bug", "task", "story", "other"], [43, 36, 18, 3])[0]
        TICKETS[f"{proj}-{i}"] = (t, R.random() < (0.94 if t == "bug" else 0.88))


def commit_keys(proj, n):
    keys = [k for k in TICKETS if k.startswith(proj + "-")]
    return set(R.sample(keys, n))


# ---------------------------------------------------------------- code repos
EXCL = {
    "repo-a": {"build_output_or_cache": (0, 0), "build_rules": (14, 520), "vendored": (88, 22100),
               "third_party_plugin": (212, 38400), "template_content": (6, 410), "bought_content": (31, 5200),
               "engine_template_code": (12, 960), "foreign_copyright": (3, 640), "duplicate_content": (9, 1240)},
    "repo-b": {"build_rules": (4, 130), "template_content": (11, 980), "third_party_plugin": (40, 7300)},
    "repo-c": {"asset_store_package": (340, 61200), "generated": (22, 3900), "vendored": (31, 8800),
               "duplicate_content": (6, 410)},
    "repo-d": {"asset_store_package": (352, 63100), "generated": (24, 4100), "vendored": (31, 8800)},
    "repo-e": {"vendored": (120, 48000), "foreign_copyright": (4, 1900), "generated": (18, 2600)},
    "repo-f": {"vendored": (6, 2100)},
}
REPOS = [
    # label, project, type, engine, vcs, language, first, last, commits, own files, people, source, tests, prs, tags
    ("repo-a", "Game A", "own_game", "unreal 5.3", "git", "C++", "2019-03-04", "2023-10-20", 1480, 520, 21, 640, 46, 612,
     ["project:game-a", "connector:GitHub"]),
    ("repo-b", "Prototype G", "prototype", "unreal 5.3", "git", "C++", "2024-03-11", "2025-01-24", 342, 38, 6, 52, 3, 120,
     ["project:prototype-g", "connector:GitHub"]),
    ("repo-c", "Game F", "own_game", "unity 2021.3", "git", "C#", "2021-04-06", "2026-10-28", 1960, 610, 14, 720, 88, 805,
     ["project:game-f", "connector:GitHub"]),
    ("repo-d", "Game F", "own_game", "unity 2021.3", "git", "C#", "2021-04-06", "2025-09-30", None, None, None, 742, 90, 260,
     ["project:game-f", "connector:GitHub"]),
    ("repo-e", "Game D", "own_game", "in-house C++ engine", "perforce", "C++", "2011-05-02", "2018-12-14", 2940, 900, None,
     1180, 61, None, ["project:game-d", "project:engine-e", "connector:Perforce"]),
    ("repo-f", "Tool J", "tool", "none (Python, Qt)", "git", "Python", "2019-06-03", "2026-09-30", 210, 64, 7, 71, 22, 64,
     ["project:tool-j", "connector:GitHub"]),
]
FORK_DATE = "2024-05-14"
commits_of, files_of, keys_of, people_of = {}, {}, {}, {}
for (label, project, typ, engine, vcs, lang, first, last, n_commits, n_files, n_people, src, tests, prs, tags) in REPOS:
    if label == "repo-d":  # a fork of repo-c, made for the Switch version: shares repo-c's history up to the fork
        parent = commits_of["repo-c"]
        shared = [(i, d) for i, d in parent if d < day(FORK_DATE)]
        own_days = days_between("2024-05-15", last, 230)
        commits = shared + [(idh("commit", f"repo-d-{j}"), d) for j, d in enumerate(own_days)]
        pf = files_of["repo-c"]
        files = pf[:540] + [(idh("file", f"repo-d-file-{j}"), R.randint(20, 420)) for j in range(70)]
        keys = set(R.sample(sorted(keys_of["repo-c"]), 800)) | commit_keys("GF", 90)
        persons, by_year, chosen = people_for(first, last, 12, extra=people_of["repo-c"][:9])
    else:
        kind = "p4" if vcs == "perforce" else "commit"
        commits = [(idh(kind, f"{label}-{j}"), d) for j, d in enumerate(days_between(first, last, n_commits))]
        files = [(idh("file", f"{label}-file-{j}"), R.randint(15, 900)) for j in range(n_files)]
        if label == "repo-b":
            files = [(idh("file", f"{label}-file-{j}"), R.randint(10, 110)) for j in range(n_files)]
        proj_key = {"repo-a": ("GA", 1020), "repo-b": ("PG", 150), "repo-c": ("GF", 1100), "repo-f": ("TJ", 40)}.get(label)
        keys = commit_keys(*proj_key) if proj_key else set()
        if vcs == "perforce":
            persons, by_year, chosen = [], {}, []
        else:
            persons, by_year, chosen = people_for(first, last, n_people)
    commits_of[label], files_of[label], keys_of[label], people_of[label] = commits, files, keys, chosen
    n = len(commits)
    pre25 = sum(1 for _, d in commits if d < day("2025-01-01"))
    pre22 = sum(1 for _, d in commits if d < day("2022-11-30"))
    own_loc = sum(loc for _, loc in files)
    first_d, last_d = min(d for _, d in commits).isoformat(), max(d for _, d in commits).isoformat()
    unreal = "unreal" in str(engine)
    bp = {"repo-a": (1240, 71800, 38, 5120, 150, 8600), "repo-b": (410, 28600, 6, 1480, 22, 1300)}.get(label)
    git = vcs == "git"
    doc = {
        "schema": "october.measure/v1", "kind": "code", "tool": "measure-code", "tool_version": "0.8.3", "mode": "full",
        "sync": {"status": "fetched" if git else "no_remote"},
        "status": "measured", "estimate": False, "status_reasons": [], "label": label, "tags": tags,
        "cutoff": "2025-01-01", "cutoff_early": "2022-11-30", "span": {"first": first_d, "last": last_d},
        "git": ({"commits": n, "first_commit": first_d, "last_commit": last_d, "pre_cutoff_commits": pre25,
                 "pre_cutoff_share": round(pre25 / n, 3), "pre_chatgpt_commits": pre22,
                 "pre_chatgpt_share": round(pre22 / n, 3), "authors_human": len(persons) + 3,
                 "pr_merged_count": prs, "fresh_upload": False} if git else
                {"commits": None, "first_commit": None, "last_commit": None, "history_note": "not_a_git_repository"}),
        "tree": {"source_files": src}, "tests": {"test_files": tests},
        "cutoffs": {"pre_2025": {"date": "2025-01-01", "count": pre25, "share": round(pre25 / n, 3), "label": "verified",
                                 "unit": "commits" if git else "changelists"},
                    "pre_chatgpt": {"date": "2022-11-30", "count": pre22, "share": round(pre22 / n, 3), "label": "verified",
                                    "unit": "commits" if git else "changelists"}},
        "people": ({"merged_people": len(persons), "identities": len(persons) + 3, "by_year": by_year, "persons": persons,
                    "label": "estimated", "link_salt_used": True,
                    "method": "commit authors without bots or agents, merged on email, GitHub noreply login and normalised name"}
                   if git else {"merged_people": None, "identities": None, "by_year": {}, "persons": [], "label": "unknown",
                                "method": "Perforce history: submitting accounts only", "link_salt_used": True}),
        "ticket_refs": {"commits_with_ref": len(keys) + len(keys) // 4, "key_hashes": sorted(link("ticket", k) for k in keys),
                        "key_hashes_capped": False, "label": "verified", "link_salt_used": True,
                        "method": "non-merge commit messages naming a project key (ABC-123) or #123; keys are hashed"},
        "restrictions": {"ownership": "own", "ownership_basis": "self_reported", "flags": {
            "client_owned": {"value": False, "label": "self_reported"},
            "platform_nda": ({"value": True, "label": "estimated", "method": "console platform folders in tracked paths", "count": 3}
                             if label in ("repo-a", "repo-d") else {"value": None, "label": "unknown"}),
            "third_party_middleware": ({"value": True, "label": "estimated", "method": "vendored or plugin paths"}
                                       if EXCL[label].get("vendored") or EXCL[label].get("third_party_plugin")
                                       or EXCL[label].get("asset_store_package") else {"value": None, "label": "unknown"}),
            "secrets": {"value": False, "label": "estimated", "method": "no credential-like file names"}}},
        "own_code": {"own_loc": own_loc, "own_files": len(files), "by_language": {lang: own_loc},
                     "excluded": {k: {"files": f, "loc": l_} for k, (f, l_) in EXCL[label].items() if f},
                     "excluded_loc": sum(l_ for _, l_ in EXCL[label].values()),
                     "unreal_projects": 1 if unreal else 0, "engine_fork": False, "studio_names_given": True,
                     "settled": True,
                     "content_folders": ({"total": 12, "own": 9, "template": 1, "bought": 2, "unsettled": 0} if label == "repo-a"
                                         else {"total": 5, "own": 4, "template": 1, "bought": 0, "unsettled": 0} if label == "repo-b"
                                         else {"total": 0, "own": 0, "template": 0, "bought": 0, "unsettled": 0}),
                     "assets_own": {"repo-a": 18400, "repo-b": 2310, "repo-c": 9120, "repo-d": 9480}.get(label, 0),
                     "assets_excluded": {"repo-a": 5260, "repo-b": 880, "repo-c": 4410, "repo-d": 4560}.get(label, 0),
                     "lfs_pointer_assets": 0,
                     "unsettled": {"content_folders": 0, "plugins": 0, "copyright_holders_presumed": False,
                                   "foreign_copyright_files": 0, "non_cpp_code_in_unreal_loc": 0},
                     "label": "verified",
                     "method": "non-blank lines including comments in code files, each distinct file content once, after "
                               "the section 8 exclusions"},
        "engine_content": ({"files_by_type": {"uasset": 21400 if label == "repo-a" else 2900, "umap": 64 if label == "repo-a" else 9,
                                              "unity": 0, "prefab": 0, "tscn": 0}, "files_label": "verified",
                            "counter": "count_blueprints.py (studio data assessment skill)", "status": "counted",
                            "blueprints": bp[0] + bp[2] + bp[4], "blueprint_nodes": bp[1] + bp[3] + bp[5],
                            "own": {"blueprints": bp[0], "blueprint_nodes": bp[1], "level_blueprints": bp[2],
                                    "level_blueprint_nodes": bp[3]},
                            "excluded": {"blueprints": bp[4], "blueprint_nodes": bp[5], "level_blueprints": 0,
                                         "level_blueprint_nodes": 0},
                            "lfs_pointer": 0, "cooked": 0, "unreadable": 0, "label": "verified", "partial": False,
                            "method": "Blueprint graph nodes counted from package headers; identical Blueprints counted once"}
                           if bp else
                           {"files_by_type": {"uasset": 0, "umap": 0, "unity": 410 if "unity" in str(engine) else 0,
                                              "prefab": 2900 if "unity" in str(engine) else 0, "tscn": 0},
                            "files_label": "verified", "status": "not_unreal", "blueprints": None, "blueprint_nodes": None,
                            "label": "not_applicable", "method": "no Unreal project in this repository"}),
        "perforce": ({"status": "counted", "paths": 2, "submitted_changes": n, "first_change": first_d, "last_change": last_d,
                      "submitting_accounts": 14, "server_users": 19, "label": "verified",
                      "method": "p4 changes -s submitted per path (each changelist once) and p4 users; accounts, not people; "
                                "code is counted once from the working copy"} if not git else {"status": "not_requested"}),
        "code_table": {"project": project, "type": typ, "type_label": "self_reported",
                       "engine": engine, "vcs": vcs, "own_loc": own_loc, "primary_language": lang,
                       "blueprints": (bp[0] + bp[2] + bp[4]) if bp else None,
                       "blueprint_nodes": (bp[1] + bp[3] + bp[5]) if bp else None,
                       "commits": n, "contributors_people": len(persons) if git else None,
                       "prs_merged": prs, "prs_total": None, "pct_merged": None, "source_files": src, "test_files": tests,
                       "first_commit": first_d, "last_commit": last_d,
                       "assets_own": {"repo-a": 18400, "repo-b": 2310, "repo-c": 9120, "repo-d": 9480}.get(label, 0),
                       "assets_excluded": {"repo-a": 5260, "repo-b": 880, "repo-c": 4410, "repo-d": 4560}.get(label, 0)},
        "labels": {"git.commits": V if git else {"label": "not_applicable", "method": "Perforce, not git"},
                   "own_code.own_loc": V, "tests.test_files": V,
                   "people.merged_people": {"label": "estimated", "method": "identities merged on email, login and name"}
                   if git else {"label": "unknown", "method": "Perforce accounts only"},
                   "code_table.prs_total": {"label": "unknown", "method": "only merged PRs are visible in git history"},
                   "code_table.pct_merged": {"label": "unknown", "method": "needs the hosting service's PR list"},
                   "own_code.assets_own": {"label": "estimated", "method": "asset files outside excluded folders"},
                   "perforce.submitted_changes": V if not git else {"label": "not_applicable", "method": "not requested"}},
        "commit_ids": {"status": "written", "reason": None, "file": "commits.sha256.txt", "count": n,
                       "p4_changes": 0 if git else n, "own_files_file": "own_files.sha256.txt", "own_files": len(files),
                       "salt_fingerprint": FP, "salt_source": "studio salt file",
                       "hash": "first 16 hex characters of sha256(salt|kind|id); the salt never leaves this machine",
                       "label": "verified",
                       "method": "one line per commit in the measured history and per submitted Perforce changelist"},
    }
    if not git:  # the studio merged the Perforce accounts into people by hand (two accounts were one person)
        doc["contributors"] = {"value": 13, "label": "estimated",
                               "method": "14 submitting accounts on the old server merged into 13 people with the studio"}
    if label == "repo-d":
        doc["code_table"]["project"] = "Game F (Switch branch)"
    write(f"code/{label}/measure.json", doc, compact_lists=True)
    id_file(out / "code" / label / "commits.sha256.txt", "commit ids", [(i, d.isoformat()) for i, d in commits],
            "<id> <author day, UTC>; id = first 16 hex of sha256(salt|commit|<commit sha>) or "
            "sha256(salt|p4|<server>|<changelist>)")
    id_file(out / "code" / label / "own_files.sha256.txt", "own-code file ids", files,
            "<id> <own lines of code in that file>; id = first 16 hex of sha256(salt|file|<content id>)")

# ---------------------------------------------------------------- measure-data: email, chat, tickets, analytics, DB, drive
bug_keys = sorted(link("ticket", k) for k, (t, res) in TICKETS.items() if t == "bug" and res)
by_type = {t: {"total": sum(1 for v in TICKETS.values() if v[0] == t),
               "resolved": sum(1 for v in TICKETS.values() if v[0] == t and v[1])} for t in ("bug", "task", "story", "other")}


def no_flags(**over):
    f = {k: {"value": None, "label": "unknown"} for k in ("client_owned", "platform_nda", "third_party_middleware",
                                                          "player_personal_data", "staff_personal_data", "secrets")}
    f.update(over)
    return {"ownership": "own", "ownership_basis": "default (the seller owns its data)", "flags": f}


def src(kind, label, unit, count, counts, first, last, pre22, people, tags, vh="not_applicable", flags=None, extra=None):
    d = {"schema": "october.measure/v1", "kind": "data", "tool": "measure-data", "tool_version": "0.4.0",
         "source": kind, "label": label, "tags": tags, "mode": "full", "estimate": False, "cutoff": "2025-01-01",
         "cutoff_early": "2022-11-30", "primary_unit": unit, "primary_count": count, "counts": counts,
         "span": {"first": first, "last": last}, "people": {"distinct": people},
         "cutoffs": {"pre_chatgpt": {"date": "2022-11-30", "count": int(count * pre22), "share": pre22,
                                     "label": "verified"}},
         "version_history": ({"status": vh, "label": "self_reported"} if vh not in ("not_applicable", "unknown")
                             else {"status": vh, "label": vh}),
         "labels": {"primary_count": {"label": "verified", "scope": f"this {kind} export only"},
                    "people.distinct": {"label": "verified", "scope": f"this {kind} export only"},
                    "span": {"label": "verified", "scope": f"this {kind} export only"}},
         "restrictions": flags or no_flags()}
    d.update(extra or {})
    return d


PD = {"value": True, "label": "estimated", "method": "items holding email or phone patterns"}
write("data/measure.json", {
    "schema": "october.measure/v1", "kind": "data", "tool": "measure-data", "tool_version": "0.4.0",
    "cutoff": "2025-01-01", "cutoff_early": "2022-11-30",
    "sources": [
        src("mbox", "mail-a", "messages", 1184000, {"mailboxes": 58, "mailbox_bytes": 386000000000, "messages": 1184000},
            "2011-04-02", "2026-10-30", 0.74, 212, ["connector:Google Workspace"],
            flags=no_flags(staff_personal_data=PD)),
        src("slack", "chat-a", "messages", 2412000, {"conversations": 384, "messages": 2412000}, "2015-01-12", "2026-11-02",
            0.69, 118, ["connector:Slack"], flags=no_flags(staff_personal_data=PD)),
        src("discord", "community-a", "messages", 318400, {"channels": 46, "messages": 318400}, "2021-05-20", "2026-11-01",
            0.18, 9400, ["connector:Discord"], flags=no_flags(player_personal_data=PD)),
        src("jira", "tickets-a", "tickets", len(TICKETS),
            {"tickets": len(TICKETS), "projects": 5, **{f"type_{t}": v["total"] for t, v in by_type.items()},
             "tickets_closed": sum(v["resolved"] for v in by_type.values())},
            "2014-02-03", "2026-11-03", 0.71, 96, ["connector:Jira"],
            extra={"traceable": {"label": "verified", "key_salt_used": True, "by_type": by_type,
                                 "method": "ticket type and resolution from the export; keys of resolved tickets hashed "
                                           "one-way so they can be matched to commit messages",
                                 "resolved_key_hashes": {"bug": bug_keys, "task": [], "story": [], "other": []},
                                 "resolved_without_linkable_key": 0, "capped": False}}),
        src("bigquery", "analytics-a", "rows", 3920000000, {"datasets": 2, "tables": 410, "rows": 3920000000,
                                                            "bytes": 1420000000000},
            "2021-05-20", "2026-11-04", 0.12, 0, ["connector:GameAnalytics", "connector:BigQuery"],
            flags=no_flags(player_personal_data={"value": True, "label": "estimated",
                                                 "method": "player ids in event tables"})),
        src("sql", "players-db", "rows", 41300000, {"databases": 1, "tables": 52, "rows": 41300000,
                                                    "dump_bytes": 8100000000},
            "2021-05-20", "2026-10-31", 0.15, 0, ["connector:PlayFab"],
            flags=no_flags(player_personal_data={"value": True, "label": "estimated", "method": "user-like tables"})),
        src("files", "drive-a", "files", 184000, {"files": 184000, "folders": 9200, "bytes": 2310000000000},
            "2011-03-14", "2026-11-04", 0.78, 0, ["connector:Google Drive"], vh="retained_not_exported",
            flags=no_flags(platform_nda={"value": True, "label": "estimated",
                                         "method": "platform certification documents by file name", "count": 86})),
    ]}, compact_lists=True)

# ---------------------------------------------------------------- measure-art and measure-disk
write("art/art-nas/measure.json", {
    "schema": "october.measure/v1", "kind": "art", "tool": "measure-art", "mode": "full", "label": "art-nas",
    "span": {"first": "2011-03-20", "last": "2026-11-02"},
    "cutoffs": {"pre_chatgpt": {"date": "2022-11-30", "share": 0.71, "label": "estimated"}},
    "totals": {"creative_files": 412000, "native_files": 96400, "export_files": 241000, "engine_asset_files": 74600,
               "creative_bytes": 5840000000000, "audio_files": 58200},
    "by_application": {"Photoshop": {"files": 38200}, "Maya": {"files": 21400}, "Blender": {"files": 9800},
                       "Substance": {"files": 12100}, "ZBrush": {"files": 6300}, "FMOD": {"files": 6}},
    "studio_content": {"audio_middleware": {"wwise_projects": 0, "fmod_projects": 6}, "localisation": {"files": 340},
                       "label": "verified",
                       "engine_content": {"uasset": 21400, "umap": 64, "unity": 410, "prefab": 2900, "tscn": 0}},
    "restrictions": {"ownership": "own", "flags": {"third_party_middleware": {
        "value": True, "label": "estimated", "method": "bought sound and texture libraries by folder name"}}},
    "labels": {"totals.creative_files": V, "totals.native_files": V, "totals.export_files": V,
               "totals.engine_asset_files": V, "totals.creative_bytes": V, "totals.audio_files": V},
})
write("disk/build-server/measure.json", {
    "schema": "october.measure/v1", "kind": "disk", "tool": "measure-disk", "label": "build-server",
    "span": {"first": "2017-02-01", "last": "2026-11-04"},
    "totals": {"files_scanned": 1920000, "bytes_scanned": 7200000000000},
    "categories": {"documents": {"label": "Documents", "files": 18200, "bytes": 21000000000}},
    "studio": {"build_ci": {"build_logs": 48200}, "crash_dumps": {"dumps": 3140}, "profiling": {"captures": 412},
               "qa_cert_docs": 86},
    "labels": {"totals.files_scanned": V, "totals.bytes_scanned": V,
               "studio": {"label": "estimated", "method": "file names and extensions"}},
})

# ---------------------------------------------------------------- systems measured by hand, traceable work
sysdoc = json.loads((out / "systems.json").read_text())


def lv(v, label="verified", **kw):
    return dict({"value": v, "label": label}, **kw)


sysdoc["systems"] = [
    {"system": "Perforce server, content depots (retired 2019)", "category": "source_control", "intake": "studio_extras",
     "data_types": "art and engine content revisions", "volume": lv(18600, unit="changelists", scope="//art and //content"),
     "size_gb": lv(2900, method="p4 sizes -s"), "first": "2011-03", "last": "2019-06",
     "pre_nov_2022_share": lv(1.0), "version_history": "every revision kept and exportable (Perforce)",
     "restrictions": ["third_party_middleware"], "metrics": {"changelists": lv(18600)}, "label": "verified",
     "notes": "code streams are counted under repo-e"},
    {"system": "Confluence (cloud)", "category": "design_knowledge", "intake": "knowledge", "tools": ["Confluence"],
     "data_types": "design documents, specs, post-mortems with page history", "volume": lv(12800, unit="pages"),
     "size_gb": lv(38), "first": "2013-09", "last": "2026-11", "pre_nov_2022_share": lv(0.66),
     "version_history": "retained and exportable (61,000 page versions)", "restrictions": [],
     "metrics": {"spaces": lv(42), "pages": lv(12800), "peak_users": lv(44), "current_users": lv(26)}, "label": "verified"},
    {"system": "Google Workspace (admin console)", "category": "communication", "intake": "productivity",
     "tools": ["Google Workspace", "Google Drive"], "data_types": "user accounts (mail and drive counted separately)",
     "volume": lv(58, unit="accounts, former staff included"), "first": "2011-03", "last": "2026-11",
     "version_history": "drive versions retained (30 days)", "restrictions": ["staff_personal_data"],
     "metrics": {"peak_users": lv(52), "current_users": lv(29)}, "label": "verified"},
    {"system": "Jenkins (build history, retired 2023)", "category": "builds_ci", "intake": "studio_extras",
     "tools": ["Jenkins"], "data_types": "build jobs, results and logs", "volume": lv(61400, unit="builds"),
     "size_gb": lv(240), "first": "2017-02", "last": "2023-08", "pre_nov_2022_share": lv(0.83),
     "version_history": "n/a", "restrictions": [], "metrics": {"builds": lv(61400)}, "label": "verified"},
    {"system": "Sentry", "category": "crash_reports", "intake": "studio_extras", "tools": ["Sentry"],
     "data_types": "crash and error events with call stacks", "volume": lv(1284000, unit="events"),
     "first": "2019-08", "last": "2026-11", "pre_nov_2022_share": lv(0.41, "estimated", method="events per month"),
     "version_history": "n/a", "restrictions": ["player_personal_data"], "metrics": {"crash_reports": lv(1284000)},
     "label": "verified"},
    {"system": "GameAnalytics (dashboard)", "category": "telemetry", "intake": "databases_telemetry",
     "tools": ["GameAnalytics"], "data_types": "player events and installs (raw events are in BigQuery)",
     "volume": lv(2950000, unit="installs"), "first": "2021-05", "last": "2026-11", "pre_nov_2022_share": lv(0.22),
     "version_history": "n/a", "restrictions": ["player_personal_data"],
     "metrics": {"installs": lv(2950000), "users": lv(2610000), "events": lv(3920000000)}, "label": "verified"},
    {"system": "Steam (partner site)", "category": "player_support_community", "intake": "stores",
     "tools": ["Steam", "Steam (Steamworks)"], "data_types": "units, reviews", "volume": lv(1240000, "self_reported", unit="units"),
     "first": "2013-10", "last": "2026-11", "version_history": "n/a", "restrictions": [],
     "metrics": {"installs": lv(1240000, "self_reported")}, "label": "self_reported"},
    {"system": "HubSpot (CRM)", "category": "business_systems", "intake": "crm", "tools": ["HubSpot"],
     "data_types": "contacts, companies, deals", "volume": lv(2860, unit="contacts"), "first": "2018-01", "last": "2026-11",
     "version_history": "n/a", "restrictions": ["staff_personal_data"],
     "metrics": {"users": lv(4), "contacts": lv(2860), "companies": lv(410), "deals": lv(133)}, "label": "verified"},
    {"system": "Xero (finance)", "category": "business_systems", "intake": "erp_finance", "tools": ["Xero"],
     "data_types": "transactions", "volume": lv(148000, unit="transactions"), "first": "2012-01", "last": "2026-11",
     "version_history": "n/a", "restrictions": ["staff_personal_data"],
     "metrics": {"users": lv(6), "transactions": lv(148000)}, "label": "verified"},
    {"system": "HR system (cloud)", "category": "business_systems", "intake": "hr",
     "data_types": "employee records (excluded from licensing by default)", "volume": lv(168, "self_reported", unit="employee records"),
     "first": "2022-03", "last": "2026-11", "version_history": "n/a", "restrictions": ["staff_personal_data"],
     "metrics": {"employee_records": lv(168, "self_reported")}, "label": "self_reported",
     "notes": "records before the 2022 migration are being recovered"},
    {"system": "IT service desk (Jira Service Management)", "category": "business_systems", "intake": "it_service_desk",
     "data_types": "IT tickets", "volume": lv(3420, unit="tickets"), "first": "2018-04", "last": "2026-11",
     "pre_nov_2022_share": lv(0.62), "version_history": "n/a", "restrictions": ["staff_personal_data"],
     "metrics": {"tickets": lv(3420)}, "label": "verified"},
]
(out / "systems.json").write_text(json.dumps(sysdoc, indent=2) + "\n")

tr = json.loads((out / "traceable.json").read_text())
tr["workflows"].update({
    "design_implementation": lv(1180, "estimated", method="Confluence design pages whose page history predates the Jira "
                                                         "ticket that links them (REST counts; 1 in 10 checked by hand)"),
    "perf_optimisation": lv(214, method="JQL: resolved issues labelled perf with an attached Insights or PIX capture"),
    "build_fix": lv(4820, method="Jenkins build history: a failed build followed by the next passing build of the same job"),
    "milestone_delivery": lv(46, "self_reported", method="producer's count of client milestones delivered with notes"),
    "change_request_estimate": lv(38, "self_reported", method="producer's count of client change requests with an estimate"),
    "art_brief_asset": lv(2630, "estimated", method="Jira art tasks with a brief attached and a final file linked in the "
                                                    "art depot; 200 sampled by hand"),
})
(out / "traceable.json").write_text(json.dumps(tr, indent=2) + "\n")
print(f"filled {out}: 6 repos, 7 data sources, 1 art library, 1 disk, {len(sysdoc['systems'])} systems by hand")
