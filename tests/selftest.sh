#!/usr/bin/env bash
# Checks studio.py end to end on synthetic data: init, sheet parsing (the filled example sheet as xlsx and as CSV,
# the blank template, and broken sheets that must be refused), check (passes when complete, fails on missing
# statuses, unlabelled numbers and zeros that should be unknown) and bundle (only safe files; refuses leaks).
# Also the Tools tab (tools.json; secrets anywhere in the sheet are refused) and that bundle never takes secrets.local.env.
# Also manifest (studio-data-assessment.md, blocks A-H of SKILL.md section 6, from the example workspace and from
# synthetic results in every sibling's shape), distinct commits and own lines across repos that share history (synthetic
# id lists, and a real fork run through measure-code when a sibling clone sits next to this repository), the
# "Before finishing" checks in `check`,
# that no link to a skill outside the run and no money wording is left in the orchestration, docs or summary,
# and that SKILL.md starts with the broker's text and has valid frontmatter, and that
# scripts/count_blueprints.py is the SKILL.md appendix verbatim, compiles and runs (empty folder, LFS pointer).
# Usage: bash tests/selftest.sh   (PY=/path/to/python3 to pick an interpreter)
set -euo pipefail
PY="${PY:-python3}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
# never touch the real home folder: every run (and any init without a folder) uses a temporary one
export HOME="$WORK/fakehome" USERPROFILE="$WORK/fakehome"; mkdir -p "$HOME"
S="$HERE/scripts/studio.py"
EX="$HERE/examples/mossbell/sheet"
pass() { echo "ok - $1"; }
fails() {  # expect a non-zero exit; $1 = description, rest = command
  local d="$1"; shift
  if "$@" >"$WORK/last.log" 2>&1; then echo "FAIL - $d (should have failed)"; cat "$WORK/last.log"; exit 1; fi
  pass "$d"
}

# --- SKILL.md
"$PY" - "$HERE/SKILL.md" <<'EOF'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
assert t.startswith("---\nname: assess-studio-data\ndescription: "), "frontmatter"
fm = t.split("\n---\n", 1)[0].split("\n")[1:]
assert [l.split(":", 1)[0] for l in fm] == ["name", "description"], fm
assert "## October orchestration (added)" in t
head, tail = t.split("## October orchestration (added)")
assert "<!-- Everything above this line is the original" in head
assert "## 8. Counting code (own code only)" in head and "## Appendix: Blueprint counter" in head
import hashlib
raw = open(sys.argv[1], "rb").read()
assert hashlib.sha256(raw[:28193]).hexdigest() == "14489c898bb546a5f133bf818c62eb5a21d86e15fc3ca3930fb1f96057f07305", \
    "the broker's text (the first 28,193 bytes of SKILL.md) changed"
assert raw[28193:].startswith(b"\n---\n\n<!-- Everything above this line is the original"), "separator moved"
for k in ["source_control", "servers_storage", "pre_chatgpt", "2022-11-30", "client_owned", "Mixpanel", "Cloudflare",
          "count_blueprints.py", "section 8", "block-E", "staff-by-year.xlsx", "measure-disk", "studio.py manifest",
          "studio-data-assessment.md", "commit-salt", "Before finishing", "systems.json", "traceable.json", "full mode", "Tools tab", "secrets.local.env", "Not sure",
          "If you were told to install master-valuate: it isn't needed for a studio run. Skip it; the bundle is the deliverable."]:
    assert k in tail, k
for bad in ["repo-code-metadata", "TODO: repo-code", "coming", "github.com/october-dev/master-valuate", "combined-report",
            "combined.json"]:
    assert bad not in tail, bad
# the skipped skill is named only in the note that tells an agent to skip it; no money wording in October's section
import re
rest = "\n".join(l for l in tail.split("\n") if "If you were told to install master-valuate" not in l)
assert "valuate" not in rest, "master-valuate is still part of the run"
m = re.search(r"(?i)pric|valuation|\$ ?\d|\brates?\b|per hour|worth", rest)
assert not m, "money wording in the orchestration section: " + m.group(0)
EOF
"$PY" - "$HERE" <<'EOF'
import os, sys
root = sys.argv[1]
for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if d != ".git"]
    for f in fn:
        p = os.path.join(dp, f)
        if f.endswith((".xlsx", ".pyc", ".zip")) or f == "selftest.sh":
            continue
        t = open(p, encoding="utf-8", errors="replace").read()
        assert "github.com/october-dev/master-valuate" not in t, p
        assert "pricing_worksheet" not in t, p
EOF
pass "SKILL.md frontmatter and orchestration section"

# --- Blueprint counter: verbatim from the appendix, compiles, runs
B="$HERE/scripts/count_blueprints.py"
"$PY" - "$HERE/SKILL.md" "$B" <<'EOF'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
s = t.index("```python\n", t.index("## Appendix: Blueprint counter")) + len("```python\n")
app = t[s:t.index("\n```", s) + 1].split("\n")
mine = open(sys.argv[2], encoding="utf-8").read().split("\n")
assert mine[0] == app[0] == "#!/usr/bin/env python3"
assert mine[1].startswith("# Source:") and "permission" in "".join(mine[1:4]), "header"
assert mine[4:] == app[1:], "count_blueprints.py differs from the SKILL.md appendix"
EOF
"$PY" -c "import sys, py_compile; py_compile.compile(sys.argv[1], cfile='$WORK/bp.pyc', doraise=True)" "$B"
mkdir -p "$WORK/bp-empty"
"$PY" "$B" "$WORK/bp-empty" > "$WORK/bp.log"
grep -q "^TOTAL:" "$WORK/bp.log"
mkdir -p "$WORK/bp-lfs/Content/Maps"
printf 'version https://git-lfs.github.com/spec/v1\noid sha256:%064d\nsize 123456\n' 0 > "$WORK/bp-lfs/Content/Maps/BP_Door.uasset"
"$PY" "$B" "$WORK/bp-lfs" > "$WORK/bp.log"
grep -q "^TOTAL: .*lfs pointer 1" "$WORK/bp.log" || { cat "$WORK/bp.log"; echo "FAIL - lfs pointer not reported"; exit 1; }
pass "count_blueprints.py matches the appendix, compiles, prints TOTAL on an empty folder, reports an LFS pointer"

# --- init
OUT="$WORK/out"
"$PY" "$S" init "$OUT" >/dev/null
"$PY" "$S" dashboard "$OUT" >/dev/null
"$PY" - "$OUT/dashboard.html" <<'EOF'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
assert "What we need from you" in t and "Progress" in t and "What we found" in t
assert "Send these 2 files" not in t, "no send box before check passes"
assert "Connect every drive and machine that holds studio data (0 measured so far)" in t
assert not re.search(r"(?i)hard disk \d|drive \d", t), "drives are never numbered"
for bad in ("http://", "https://", "<script", "@import", "<link", "src="):
    assert bad not in t, bad
EOF
pass "dashboard renders on a fresh workspace: no send box, abstract drive to-do, no external resources or scripts"
"$PY" "$S" progress "$OUT" --step 0 --status done --confirm drives >/dev/null
"$PY" "$S" dashboard "$OUT" >/dev/null
"$PY" - "$OUT/progress.json" "$OUT/dashboard.html" <<'EOF'
import json, sys
p = json.load(open(sys.argv[1]))
assert p["steps"]["0"] == "done" and "drives" in p["confirmed"], p
t = open(sys.argv[2], encoding="utf-8").read()
assert '<li class="done"><span>&#10003;</span> <b>Connect every drive' in t and '<li class="done"><span>&#10003;</span> 0.' in t
EOF
pass "progress records steps and confirmed to-dos, and the dashboard shows them"
for f in research/01-workforce.md research/02-code.md research/03-production.md research/04-pipeline.md \
         research/05-content.md research/06-comms-business.md assessment-runbook.md categories.json connectors.json \
         systems.json traceable.json .state/commit-salt .state/link-salt; do
  test -s "$OUT/$f" || { echo "FAIL - init did not create $f"; exit 1; }
done
echo "edited" >> "$OUT/research/01-workforce.md"
SALT_BEFORE="$(cat "$OUT/.state/commit-salt")"
"$PY" "$S" init "$OUT" | grep -q "kept     research/01-workforce.md"
grep -q edited "$OUT/research/01-workforce.md"
test "$(cat "$OUT/.state/commit-salt")" = "$SALT_BEFORE"
"$PY" - "$OUT/traceable.json" <<'EOF'
import json, sys
t = json.load(open(sys.argv[1]))
assert list(t["workflows"]) == ["bug_fix", "design_implementation", "perf_optimisation", "build_fix", "milestone_delivery",
                                "change_request_estimate", "art_brief_asset"]
assert all(w == {"value": None, "label": "unknown", "method": None} for w in t["workflows"].values())
EOF
pass "init creates the workstreams, runbook, categories, connectors, systems.json, traceable.json and the local salts; keeps existing files"

# --- check before anything is filled
fails "check fails on an empty workspace (no statuses)" "$PY" "$S" check "$OUT"
grep -q "category source_control: no status" "$WORK/last.log"
grep -q "FAIL  2. Every category in section 2 has a status" "$WORK/last.log"

# --- sheet: xlsx and csv give the same result
"$PY" "$S" sheet "$EX/staff-by-year-filled.xlsx" --out "$OUT" >"$WORK/sheet.log"
grep -q "sheet OK" "$WORK/sheet.log"
"$PY" "$S" sheet "$EX/staff-by-year.csv" --out "$WORK/csvout" >/dev/null
"$PY" - "$OUT/staff.json" "$WORK/csvout/staff.json" <<'EOF'
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:])
assert a["source_format"] == "xlsx" and b["source_format"] == "csv"
a.pop("source_format"); b.pop("source_format")
assert a == b, "xlsx and csv parse differently"
y = {r["year"]: r for r in a["years"]}
assert len(y) == 16 and min(y) == 2011 and max(y) == 2026
assert y[2017]["unique_people"] == {"value": 33, "label": "verified"}
assert y[2017]["average_full_time"] == {"value": 19.6, "label": "verified"}
assert y[2017]["average_contractor"] == {"value": 7.4, "label": "verified"}
assert y[2019]["label"] == "estimated" and y[2019]["average_headcount"]["method"]
assert y[2020]["outsourced_people"] == {"value": None, "label": "unknown"}
assert y[2022]["label"] == "unknown" and all(y[2022][k]["value"] is None for k in ("unique_people", "average_headcount",
                                                                                  "average_full_time"))
assert y[2021]["label"] == "self_reported"
assert a["totals"]["peak_unique_people"]["value"] == 41 and a["totals"]["peak_unique_people"]["year"] == 2019
assert a["studio_facts"]["founded"] == {"value": 2011, "label": "verified"}
assert a["studio_facts"]["studio_name"] == {"value": "Mossbell Studios", "label": "verified"}
assert a["studio_facts"]["model_publishing_pct"]["value"] == 0
assert "Perforce" in a["studio_facts"]["history_events"]["value"]
assert len(a["projects"]) == 10
own = {p["project"]: p["ownership"] for p in a["projects"]}
assert own["Game C"] == "client_owned" and own["Co-dev M"] == "unclear" and own["Game A"] == "own"
assert [p for p in a["projects"] if p["project"] == "Game C"][0]["restriction_flags"] == ["client_owned"]
assert len(a["systems"]) == 18 and a["systems"]["builds_ci"]["status"] == "inspected"
assert a["validation"]["ok"] is True
txt = json.dumps(a)
assert "@" not in txt
EOF
pass "sheet parses the filled example (xlsx and CSV identical; labels, averages by group, unknowns, ownership, systems)"

"$PY" - "$OUT/tools.json" "$WORK/csvout/tools.json" "$OUT/.state/tools-local.json" "$HERE/templates/tools.csv" <<'EOF'
import csv, json, sys
a, b, loc = (json.load(open(p)) for p in sys.argv[1:4])
for d in (a, b):
    d.pop("source_format"); d.pop("generated")
assert a == b, "Tools tab: xlsx and csv parse differently"
rows = list(csv.reader(open(sys.argv[4], newline="")))
assert rows[0][0].startswith("Do NOT put API keys, passwords or tokens in this sheet") and "secrets.local.env" in rows[0][0]
assert rows[1] == ["Tool", "Category", "We used it?", "Years used",
                   "Where the data is (export file or folder path on this machine / admin console / API)",
                   "Access method", "Notes"], rows[1]
cats = [r[1] for r in rows[2:]]
assert len(rows) - 2 == a["summary"]["rows"] >= 226 + 14
assert all(cats[i] == cats[i - 1] or cats[i] not in cats[:i] for i in range(1, len(cats))), "not grouped by category"
t = {x["tool"]: x for x in a["tools"]}
for c in ["Mixpanel", "Amplitude", "GameAnalytics", "Unity Analytics", "PostHog", "Supabase", "Firebase", "PlayFab",
          "Nakama", "AWS", "GCP", "Cloudflare R2", "Cloudflare D1", "Cloudflare Workers", "Google Play Console",
          "App Store Connect", "Steam", "AdMob", "Google Ads", "Meta Ads", "AppLovin", "Unity Ads", "BigQuery",
          "Google Analytics"]:
    assert c in t, c
assert t["Slack"]["used"] == "yes" and t["Slack"]["status"] == "self_reported" and t["Slack"]["access"] == "export file ready"
assert t["Slack"]["where_kind"] == "export file or folder"
assert t["Mixpanel"]["status"] == "confirmed_not_used" and t["Mixpanel"]["label"] == "self_reported"
assert t["Trello"]["used"] == "not_sure" and t["Trello"]["status"] == "unknown" and t["Trello"]["label"] == "unknown"
assert sorted(a["not_sure"]) == ["Trello", "Unity Ads"]
assert a["summary"]["used"] == 18 and a["summary"]["not_used"] == 5, a["summary"]
assert any(x["tool"] == "Slack" for x in loc["tools"])
EOF
pass "Tools tab parses into tools.json (banner, columns, every tool and connector grouped by category, statuses, Not sure list)"

# a local path stays out of tools.json; a secret anywhere in the sheet refuses it and writes nothing
mk_tools() {  # $1 = name, $2 = python that edits rows of tools.csv (S = a fake secret built at run time)
  local d="$WORK/tools-$1"; mkdir -p "$d"
  cp "$EX"/*.csv "$d/"
  "$PY" - "$d/tools.csv" "$2" <<'EOF'
import csv, sys
p, code = sys.argv[1], sys.argv[2]
rows = list(csv.reader(open(p, newline="")))
idx = {r[0]: i for i, r in enumerate(rows)}
exec(code)
csv.writer(open(p, "w", newline="")).writerows(rows)
EOF
  echo "$d/staff-by-year.csv"
}
"$PY" "$S" sheet "$(mk_tools path 'rows[idx["Slack"]][4] = "/home/someone/exports/slack.zip"')" --out "$WORK/tp" >/dev/null
"$PY" - "$WORK/tp/tools.json" "$WORK/tp/.state/tools-local.json" <<'EOF'
import json, sys
a, loc = (json.load(open(p)) for p in sys.argv[1:])
s = [x for x in a["tools"] if x["tool"] == "Slack"][0]
assert s["where_kind"] == "local path" and "where" not in s and "/home/" not in json.dumps(a)
assert any("/home/someone" in x["where"] for x in loc["tools"])
EOF
pass "a local path from the Tools tab stays in .state/tools-local.json, not tools.json"
for case in \
  'gh:rows[idx["GitHub"]][6] = "gh" + "p_" + "A1b2" * 9' \
  'sk:rows[idx["Sentry"]][6] = "s" + "k-" + "proj-" + "x9Y8" * 6' \
  'xox:rows[idx["Slack"]][6] = "xo" + "xb-" + "1234-5678-" + "abcd" * 4' \
  'aiza:rows[idx["Firebase"]][4] = "AI" + "za" + "Sy" + "Q7w" * 12' \
  'pem:rows[idx["Firebase"]][6] = "-----BEGIN " + "PRIVATE KEY-----"' \
  'hex:rows[idx["Jira"]][6] = "a3f9" * 10' \
  'b64:rows[idx["Jira"]][4] = "Zm9vYmFy" + "QmF6UXV4" * 3 + "Ab12Cd34Ef"' \
  'assign:rows[idx["Steam"]][6] = "password" + "=" + "hunter2hunter2"' \
  'staff:rows[0][0] = rows[0][0]; import os; p2 = os.path.join(os.path.dirname(p), "staff-by-year.csv"); r2 = list(csv.reader(open(p2, newline=""))); r2[3][11] = "tok" + "en: " + "q" * 6 + "Z9" * 6; csv.writer(open(p2, "w", newline="")).writerows(r2)'; do
  name="${case%%:*}"; code="${case#*:}"
  rm -rf "$WORK/ts"
  fails "sheet refuses a secret in the sheet ($name)" "$PY" "$S" sheet "$(mk_tools "s-$name" "$code")" --out "$WORK/ts"
  grep -q "REFUSED: " "$WORK/last.log"
  grep -q "Nothing was written" "$WORK/last.log"
  test ! -e "$WORK/ts/staff.json" && test ! -e "$WORK/ts/tools.json"
done

"$PY" "$S" sheet "$HERE/templates/staff-by-year.xlsx" --out "$WORK/blank" >/dev/null
"$PY" - "$WORK/blank/staff.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert [y["year"] for y in d["years"]] == list(range(2010, 2027))
assert all(y["label"] == "unknown" and y["unique_people"]["value"] is None for y in d["years"])
assert len(d["systems"]) == 18 and all(s["status"] is None for s in d["systems"].values())
t = json.load(open(sys.argv[1].replace("staff.json", "tools.json")))
assert t["summary"]["rows"] >= 240 and t["summary"]["blank"] == t["summary"]["rows"]
EOF
pass "blank template parses: 2010-2026 all unknown, 18 systems, every tool blank"

# a sheet made before the two average columns existed still parses
d="$WORK/old-sheet"; mkdir -p "$d"; cp "$EX"/*.csv "$d/"
"$PY" - "$d/staff-by-year.csv" <<'EOF'
import csv, sys
rows = list(csv.reader(open(sys.argv[1], newline="")))
rows = [r[:8] + r[10:] for r in rows]
csv.writer(open(sys.argv[1], "w", newline="")).writerows(rows)
EOF
"$PY" "$S" sheet "$d/staff-by-year.csv" --out "$WORK/old-out" | grep -q "sheet OK"
"$PY" -c 'import json,sys; y={r["year"]: r for r in json.load(open(sys.argv[1]))["years"]}; assert y[2017]["average_full_time"]["value"] is None and y[2017]["unique_people"]["value"] == 33' "$WORK/old-out/staff.json"
pass "a sheet without the average full-time / contractor columns still parses (those averages unknown)"

# --- broken sheets must be refused
mk_bad() {  # $1 = name, $2 = python that edits rows (list of lists) of the staff CSV
  local d="$WORK/bad-$1"; mkdir -p "$d"
  cp "$EX"/*.csv "$d/"
  "$PY" - "$d/staff-by-year.csv" "$2" <<'EOF'
import csv, sys
p, code = sys.argv[1], sys.argv[2]
rows = list(csv.reader(open(p, newline="")))
exec(code)
csv.writer(open(p, "w", newline="")).writerows(rows)
EOF
  echo "$d/staff-by-year.csv"
}
# staff CSV columns: 0 Year, 1 Unique, 2-5 splits, 6 Outsourced, 7 Average, 8 Avg full-time, 9 Avg contractor, 10 Label,
# 11 Evidence. Rows: 1 = 2011 ... 9 = 2019 (estimated), 12 = 2022 (unknown).
fails "sheet refuses an email address" "$PY" "$S" sheet "$(mk_bad email 'rows[3][11] = "ask jane.doe@example.com"')" --out "$WORK/bad"
grep -q "email" "$WORK/last.log"
fails "sheet refuses splits that exceed unique people" "$PY" "$S" sheet "$(mk_bad sum 'rows[3][2] = "40"')" --out "$WORK/bad"
grep -q "more than Unique people" "$WORK/last.log"
fails "sheet refuses 0 under label Unknown" "$PY" "$S" sheet "$(mk_bad zero 'rows[12][1] = "0"')" --out "$WORK/bad"
grep -q "unknown is blank, never 0" "$WORK/last.log"
fails "sheet refuses numbers with no label" "$PY" "$S" sheet "$(mk_bad nolabel 'rows[2][10] = ""')" --out "$WORK/bad"
grep -q "without a label" "$WORK/last.log"
fails "sheet refuses Estimated with no method" "$PY" "$S" sheet "$(mk_bad nomethod 'rows[9][11] = ""')" --out "$WORK/bad"
grep -q "needs a method" "$WORK/last.log"
fails "sheet refuses average headcount above unique people" "$PY" "$S" sheet "$(mk_bad avg 'rows[2][7] = "9"')" --out "$WORK/bad"
fails "sheet refuses group averages that do not add up" "$PY" "$S" sheet "$(mk_bad split 'rows[2][8] = "5"')" --out "$WORK/bad"
grep -q "they should add up" "$WORK/last.log"
fails "sheet refuses text in a count" "$PY" "$S" sheet "$(mk_bad text 'rows[2][1] = "lots"')" --out "$WORK/bad"
d="$WORK/bad-names"; mkdir -p "$d"; cp "$EX"/*.csv "$d/"
"$PY" - "$d/staff-by-year.csv" <<'EOF'
import csv, sys
rows = list(csv.reader(open(sys.argv[1], newline="")))
rows[2][11] = "Payroll, checked by Priya Raman"
csv.writer(open(sys.argv[1], "w", newline="")).writerows(rows)
EOF
"$PY" "$S" sheet "$d/staff-by-year.csv" --out "$WORK/bad" | grep -q "may be a person's name"
pass "sheet warns about a possible person's name"

# --- check passes once everything is filled (the Mossbell example)
"$PY" "$HERE/tests/fill_example.py" "$OUT" >/dev/null
rc=0; "$PY" "$S" check "$OUT" >"$WORK/check.log" || rc=$?
[ $rc -eq 1 ] && grep -q "check NOT FINISHED" "$WORK/check.log" || { cat "$WORK/check.log"; echo "FAIL - check before the manifest must not say OK"; exit 1; }
for n in 1 2 3 4 5 6 7; do grep -q "PASS  $n\. " "$WORK/check.log" || { cat "$WORK/check.log"; exit 1; }; done
grep -q "PENDING 8\. " "$WORK/check.log"
"$PY" - "$OUT" <<'EOF'
import json, sys
from pathlib import Path
o = Path(sys.argv[1])
for r in ("repo-a", "repo-b", "repo-c", "repo-d", "repo-e", "repo-f"):
    m = json.loads((o / "code" / r / "measure.json").read_text())
    for k in ["project", "type", "engine", "vcs", "own_loc", "primary_language", "blueprints", "blueprint_nodes", "commits",
              "contributors_people", "prs_merged", "pct_merged", "source_files", "test_files", "first_commit",
              "last_commit", "assets_own", "assets_excluded"]:
        assert k in m["code_table"], (r, k)
    assert m["commit_ids"]["status"] == "written" and (o / "code" / r / "commits.sha256.txt").exists()
a = json.loads((o / "code/repo-a/measure.json").read_text())
assert a["engine_content"]["own"]["blueprints"] == 1240 and a["engine_content"]["label"] == "verified"
EOF
pass "check passes on the filled example, with every 'Before finishing' check passing (8 pending until the manifest)"

# --- manifest: the example workspace, then synthetic results in each sibling's shape
money_free() {  # $1 = file; no prices, rates or valuations in a manifest
  "$PY" - "$1" <<'EOF'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"(?i)pric|valuat|\$ ?\d|\brates?\b|per hour|worth|\busd\b|\beur\b|\bgbp\b|£|€", t)
assert not m, "money wording in the manifest: " + m.group(0)
EOF
}
"$PY" "$S" manifest "$OUT" --date 2026-11-27 >"$WORK/manifest.log"
grep -q "wrote .*studio-data-assessment.md: 6 repos, 7 data sources, 1 art, 1 disk" "$WORK/manifest.log"
grep -q "PASS  8\. " "$WORK/manifest.log"
money_free "$OUT/studio-data-assessment.md"
"$PY" - "$OUT/studio-data-assessment.md" <<'EOF'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
heads = ["## A. Studio summary", "## B. Staff by year", "## C. Projects", "## D. Systems manifest", "## E. Code",
         "## F. Traceable work", "## G. Totals", "## H. Buyer intake summary", "## Counting definitions",
         "## The smallest set of next inputs that would improve the numbers", "## Appendix: totals only, by repo and by system"]
pos = [t.index(h) for h in heads]
assert pos == sorted(pos), "blocks out of order"
# the broker's columns, exactly
for cols in ["| Year | Unique people | Avg full-time | Avg contractor/part-time | US / non-US | Combined avg | Label |",
             "| Project | Type | Engine + version | Platforms | Status | Dates | Ownership | Label |",
             "| System | Data types | Volume (count + unit) | Size (GB) | Date range | Pre-Nov-2022 share | Version history | Restrictions (section 3) | Label |",
             "| Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits | Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded |",
             "| Workflow | Output | Inputs it links to | How to count | Approx. cases |",
             "| Section | Field | Value | Label |"]:
    assert cols in t, cols
block = lambda a, b: t[t.index(a):t.index(b)]
A, B, C, D = block("## A.", "## B."), block("## B.", "## C."), block("## C.", "## D."), block("## D.", "## E.")
E, F, G, H = block("## E.", "## F."), block("## F.", "## G."), block("## G.", "## H."), block("## H.", "## Counting")
assert "Founded in 2011" in A and "Peak headcount 41 in 2019" in A and "own IP 50% (est.)" in A and "Projects: 10" in A
assert "| 2017 | 33 | 19.6 | 7.4 | 18 / 12 | 27 | verified |" in B
assert "| 2022 | unknown | unknown | unknown | unknown / unknown | unknown | unknown |" in B
assert "| 2026 (year to date) |" in B and "Outsourced headcount not known for 2020, 2021" in B
assert "| Game C | client game |" in C and "client-owned (contract to check)" in C and "| Co-dev M |" in C and "| unclear |" in C
for k in ["| Code: repo-a (git) |", "| Code: repo-e (perforce) | source code and history | 2,940 changelists |",
          "| Email (mailbox export): mail-a |", "| Slack: chat-a |", "| Discord: community-a |", "| Jira: tickets-a |",
          "| BigQuery: analytics-a |", "| SQL database: players-db |", "| Shared drive or folder export: drive-a |",
          "| Art and audio library: art-nas |", "| Machine or drive: build-server |",
          "| Perforce server, content depots (retired 2019) |", "| Confluence (cloud) |", "retained, not exported yet",
          "| Firebase (not measured yet) |", "| Communication | inspected |", "Still to ask about: Trello, Unity Ads."]:
    assert k in D, k
assert D.count("| Code: ") == 6 and "GA4 / BigQuery (not measured yet)" not in D
assert "| repo-a: Game A | own_game | unreal 5.3 | git | 230,269 | C++ | 1,240 | 71,800 | 1,480 |" in E
assert "| repo-b: Prototype G | prototype | unreal 5.3 | git | 2,421 | C++ | 410 | 28,600 |" in E
assert "| **Total** | | | | **967,526** | | **1,650** | **100,400** | **7,162** |" in E
assert "**Commits (Total row): 7,162 distinct**, the headline; the per-repo sum is 8,269" in E
assert "repo-c and repo-d share 1,107 commits (a fork, copy or mirror): counted once." in E
assert "the per-repo sum is 1,216,829" in E and "249,303 lines in files that appear in more than one repo are counted once" in E
assert "What was excluded and why:" in E and "Unity Asset Store packages: 692 files, 124,300 lines (repo-c, repo-d)." in E
assert "2,940 submitted changelists across 2 streams" in E
assert "| Bug → code fix | Submitted changelist/commit | Bug ticket + code before fix | Resolved bugs whose fix changelist names the ticket key | 997 |" in F
assert "| Broken build → fix | Changelist that made it pass | Failing build log + job config | Failed→fixed build pairs in CI history | 4,820 |" in F
assert "| Milestone → delivery notes |" in F and "46 (self) |" in F and "1,180 (est.) |" in F
assert F.count("\n- ") == 7 and "matched on hashed keys" in F
for k in ["| Systems (rows in block D) | 29 |", "| Own lines of code | 967,526 |", "| Blueprints / Blueprint nodes | 1,650 / 100,400 |",
          "| Commits (distinct) | 7,162 | per-repo sum 8,269 |", "| Overall date range | 2011-2026 (15.7 years) |",
          "| Tickets | 9,640 | one unit |", "| Chat messages | 2,730,400 | one unit |"]:
    assert k in G, k
for k in ["| Company | Name | Mossbell Studios | verified |", "| Company | Date founded | 2011 | verified |",
          "| Productivity suite (M365, Google Workspace) | Peak active users | 52 | verified |",
          "| Productivity suite (M365, Google Workspace) | Mailbox storage (GB) | 386 | verified |",
          "| Chat (Slack, Teams, Discord) | Peak members | unknown | unknown |",
          "| Work management (Jira and similar) | Tickets | 9,640 | verified |", "| Knowledge (Confluence, Notion) | Spaces | 42 | verified |",
          "| CRM | Deals | 133 | verified |", "| IT service desk | Tickets | 3,420 | verified |", "| ERP / finance | Transactions | 148,000 | verified |",
          "| HR system | Historical employee records | 168 | self reported |", "| Databases & telemetry | Queries or events | 3,920,000,000 | verified |",
          "| Codebase | repo-a | platform git; engine unreal 5.3;", "| Studio extras | Perforce changelists | 21,540 | verified |",
          "| Studio extras | Builds (CI history or build logs) | 61,400 | verified |", "| Studio extras | Traceable-work counts (block F) | Bug → code fix 997;",
          "| Notes | Caveats, migrations, restrictions, estimates |", "| Full-time US | 3 | 5 | 7 |"]:
    assert k in H, k
nxt = block("## The smallest", "## Appendix")
assert "Staff records for 2022" in nxt and "Hashed people lists for repo-e" in nxt and "Chat: peak members" in nxt
app = t[t.index("## Appendix"):]
assert "| Commits (distinct) | 7,162 | per-repo sum 8,269 |" in app and "| Years of operation | 15.7 |" in app
assert "| Email | 1 | 58 mailboxes | 1,184,000 |" in app and "| Installs / users | 4,190,000 (self) / 2,610,000 |" in app
assert "Prototype G" not in app, "the appendix has no per-project split"
assert not re.search(r"\| 0 \|[^\n]*\bunknown\b", G), "a 0 next to unknown in the totals"
EOF
cmp -s "$OUT/studio-data-assessment.md" "$HERE/examples/mossbell/out/studio-data-assessment.md" || { echo "FAIL - examples/mossbell/out/studio-data-assessment.md is stale: rebuild the example (examples/README.md)"; diff "$OUT/studio-data-assessment.md" "$HERE/examples/mossbell/out/studio-data-assessment.md" | head; exit 1; }
"$PY" "$S" summary "$OUT" --date 2026-11-27 >/dev/null
cmp -s "$OUT/studio-data-assessment.md" "$HERE/examples/mossbell/out/studio-data-assessment.md"
test ! -e "$OUT/studio-summary.md"
pass "manifest writes blocks A-H with the broker's columns, distinct commits and own lines, definitions, next inputs, appendix (summary is an alias)"

SUM="$WORK/sum"; cp -r "$OUT" "$SUM"; rm -f "$SUM/studio-data-assessment.md"; rm -rf "$SUM/code" "$SUM/data" "$SUM/art" "$SUM/disk" "$SUM/systems.json" "$SUM/traceable.json"
"$PY" "$HERE/tests/fill_measures.py" "$SUM"
"$PY" "$S" check "$SUM" >"$WORK/sumcheck.log" || grep -q "check NOT FINISHED" "$WORK/sumcheck.log" || { cat "$WORK/sumcheck.log"; exit 1; }
"$PY" "$S" manifest "$SUM" --date 2026-11-27 >"$WORK/summary2.log"
grep -q "2 repos, 6 data sources, 1 art, 1 disk" "$WORK/summary2.log"
money_free "$SUM/studio-data-assessment.md"
"$PY" - "$SUM/studio-data-assessment.md" <<'EOF'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
for k in ["| Repos | 2 |", "| Commits (distinct) | 1,500 (est.) (upper bound: no commit id lists) | per-repo sum 1,500 |",
          "| Commits before 2025-01-01 | 1,400 (est.) (upper bound: no commit id lists) |",
          "| Commits before 2022-11-30 (pre-ChatGPT) | 900 (est.) (upper bound: no commit id lists) |",
          "| Own lines of code | 70,000 |", "| Blueprints / Blueprint nodes | 40 / 2,500 |",
          "| Contributors (people) | 4 (est.) | people merged across repos on hashed identities |",
          "| Years of operation | 9 |", "2016-03-01 to 2025-03-01",
          "| Email | 1 | 2 mailboxes | 9,000 |", "| Chat | 1 | 30 channels | 40,000 |", "| Meetings | none measured | unknown |",
          "| Shared drive or folder export: drive-a | 8,000 | 90.0 |", "| Machine or drive: build-pc | 120,000 | 800.0 |",
          "| repo-b | own_game | unity 2021.3 | git | 50,000 | C# | n/a | n/a | 1,000 | 3 (est.) |",
          "| repo-c | own_game | unreal 5.2 | git | 20,000 | C++ | 40 | 2,500 | 500 | 2 (est.) |",
          "| SQL database: db-a | database tables and rows | 5,000,000 rows | 2.0 |",
          "| Art and audio library: nas | art and audio source, exports, engine content, localisation | 6,000 creative files | 400.0 |",
          "| Jira: tickets-a |", "| Notion: wiki-a |", "| Studio extras | Builds (CI history or build logs) | 340 | estimated |",
          "| Bug → code fix |", "Commit id lists for repo-b, repo-c"]:
    assert k in t, k
c = t.split("Corroboration from commit history")[1].split("\n")[0]
assert "2018 2" in c and "2021 2" in c, c        # one shared person + one more, merged across repos
EOF
cp -r "$OUT/code/repo-e" "$SUM/code/repo-e"
"$PY" "$S" manifest "$SUM" --date 2026-11-27 >/dev/null
grep -q "| Contributors (people) | 13 (est.) (lower bound; at most 17 if nobody worked in both) |" "$SUM/studio-data-assessment.md"
pass "manifest reads every sibling's shape: merges people across repos (4), a repo without identities makes a labelled lower bound"

# --- distinct commits and own lines across two synthetic repos that share history (a fork), then other salts
DC="$WORK/dc"; cp -r "$SUM" "$DC"; rm -rf "$DC/code/repo-e"
"$PY" - "$DC" <<'EOF'
import hashlib, sys
from pathlib import Path
o = Path(sys.argv[1])
def ids(path, fp, rows):
    path.write_text("\n".join(["# measure-code ids v1", f"# salt-fingerprint: {fp}"] + [f"{a} {b}" for a, b in rows]) + "\n")
h = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
shared = [(h(f"c{i}"), "2019-06-01" if i < 300 else "2023-06-01") for i in range(400)]          # repo-b: 1,000 commits
b = shared + [(h(f"b{i}"), "2020-01-01") for i in range(600)]
c = shared[:400] + [(h(f"x{i}"), "2024-02-01") for i in range(100)]                             # repo-c: 500, 400 shared
ids(o / "code/repo-b/commits.sha256.txt", "aaaaaaaaaaaa", b)
ids(o / "code/repo-c/commits.sha256.txt", "aaaaaaaaaaaa", c)
fb = [(h(f"f{i}"), 100) for i in range(500)]                                                      # 50,000 own lines
fc = fb[:150] + [(h(f"g{i}"), 100) for i in range(50)]                                            # 20,000, 15,000 shared
ids(o / "code/repo-b/own_files.sha256.txt", "aaaaaaaaaaaa", fb)
ids(o / "code/repo-c/own_files.sha256.txt", "aaaaaaaaaaaa", fc)
EOF
"$PY" "$S" manifest "$DC" --date 2026-11-27 >/dev/null
"$PY" - "$DC/studio-data-assessment.md" <<'EOF'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
for k in ["**Commits (Total row): 1,100 distinct**, the headline; the per-repo sum is 1,500",
          "repo-b and repo-c share 400 commits (a fork, copy or mirror): counted once.",
          "| Commits (distinct) | 1,100 | per-repo sum 1,500 |", "| Commits before 2022-11-30 (pre-ChatGPT) | 900 | distinct |",
          "| Commits before 2025-01-01 | 1,100 | distinct |",
          "**Own lines of code (Total row): 55,000**; the per-repo sum is 70,000", "15,000 lines in files that appear in more than one repo"]:
    assert k in t, k
EOF
sed -i.bak 's/salt-fingerprint: aaaaaaaaaaaa/salt-fingerprint: bbbbbbbbbbbb/' "$DC/code/repo-c/commits.sha256.txt" && rm -f "$DC/code/repo-c/commits.sha256.txt.bak"
"$PY" "$S" manifest "$DC" --date 2026-11-27 >/dev/null
grep -q "| Commits (distinct) | 1,500 (est.) (2 different salts: shared history matched only within each) |" "$DC/studio-data-assessment.md"
grep -q "One salt for every repo" "$DC/studio-data-assessment.md"
pass "distinct commits and own lines across two synthetic repos sharing history; different salts are labelled, not matched"

MC="$HERE/../measure-code/scripts/measure_code.py"
if [ -f "$MC" ] && command -v git >/dev/null 2>&1; then
  export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
  FA="$WORK/fork-a"; FB="$WORK/fork-b"; mkdir -p "$FA/src"
  ( cd "$FA" && git init -q -b main
    for i in 1 2 3 4; do
      printf 'int f%s(int a) { return a + %s; }\n' "$i" "$i" > "src/f$i.c"
      git add -A && GIT_AUTHOR_DATE="202$i-03-01T10:00:00Z" GIT_COMMITTER_DATE="202$i-03-01T10:00:00Z" \
        git -c user.name="Dev $i" -c user.email="dev$i@example.com" commit -qm "add f$i"
    done
    git clone -q "$FA" "$FB" && cd "$FB" && printf 'int g(int a) { return -a; }\n' > src/g.c && git add -A && \
      GIT_AUTHOR_DATE="2025-05-01T10:00:00Z" GIT_COMMITTER_DATE="2025-05-01T10:00:00Z" \
      git -c user.name="Dev 5" -c user.email="dev5@example.com" commit -qm "add g" )
  RF="$WORK/realfork"; "$PY" "$S" init "$RF" >/dev/null
  for r in fork-a fork-b; do
    "$PY" "$MC" "$WORK/$r" --out "$RF/code/$r" --label "$r" --no-dream --commit-salt-file "$RF/.state/commit-salt" \
      --link-salt "$(cat "$RF/.state/link-salt")" >/dev/null 2>&1
  done
  "$PY" "$S" manifest "$RF" --date 2026-11-27 >/dev/null
  grep -q "| Commits (distinct) | 5 | per-repo sum 9 |" "$RF/studio-data-assessment.md" || { grep -n "Commits" "$RF/studio-data-assessment.md"; exit 1; }
  grep -q "fork-a and fork-b share 4 commits" "$RF/studio-data-assessment.md"
  grep -q "Own lines of code (Total row): 5\*\*; the per-repo sum is 9" "$RF/studio-data-assessment.md" || { grep -n "Own lines" "$RF/studio-data-assessment.md"; exit 1; }
  pass "a real fork through measure-code with the studio salt: 5 distinct commits, not 9; shared files counted once"
else
  echo "skip - measure-code is not next to this repository: real-fork check skipped"
fi

# --- check reports problems, including the "Before finishing" list
cp -r "$OUT" "$WORK/c1"
"$PY" - "$WORK/c1" <<'EOF'
import json, sys, pathlib
o = pathlib.Path(sys.argv[1])
m = json.loads((o / "code/repo-a/measure.json").read_text())
m["commits"] = {"value": 9310}                                     # no label
m["blueprints"] = {"value": 0, "label": "unknown"}                 # zero that should be null
m["own_loc"] = {"value": 1000, "label": "estimated"}               # estimate without a method
m["own_code"]["unsettled"]["plugins"] = 2                          # a script flag not settled
(o / "code/repo-a/measure.json").write_text(json.dumps(m))
b = json.loads((o / "code/repo-b/measure.json").read_text())
b["engine_content"] = {"status": "not_run", "label": "unknown", "blueprints": None, "blueprint_nodes": None}
b["code_table"]["blueprints"] = b["code_table"]["blueprint_nodes"] = None
(o / "code/repo-b/measure.json").write_text(json.dumps(b))         # an Unreal project without Blueprint figures
c = json.loads((o / "categories.json").read_text())
c["categories"]["audio"]["status"] = None
c["categories"]["profiling"]["status"] = "maybe"
c["categories"]["builds_ci"]["status"] = "exists_inaccessible"
c["categories"]["builds_ci"]["build_logs"] = {"value": 0, "label": "unknown"}
c["categories"]["telemetry"]["restriction_flags"] = ["gdpr"]
c["categories"]["communication"]["restriction_flags"] = []          # personal data not flagged
del c["categories"]["narrative_localisation"]
(o / "categories.json").write_text(json.dumps(c))
n = json.loads((o / "connectors.json").read_text())
n["connectors"]["Mixpanel"]["status"] = None
(o / "connectors.json").write_text(json.dumps(n))
st = json.loads((o / "staff.json").read_text())
st["systems"]["audio"]["status"] = None   # no fallback status from the staff sheet either
(o / "staff.json").write_text(json.dumps(st))
t = json.loads((o / "traceable.json").read_text())
t["workflows"]["build_fix"]["method"] = None                       # a count without its method
(o / "traceable.json").write_text(json.dumps(t))
s = json.loads((o / "systems.json").read_text())
s["systems"][0]["category"] = "perforce"
s["systems"][1]["volume"] = 12800
(o / "systems.json").write_text(json.dumps(s))
EOF
fails "check fails on the broken workspace" "$PY" "$S" check "$WORK/c1"
for pat in "commits: number 9310 has no label" "blueprints: 0 with label unknown" "estimated without a method" \
           "category audio: no status" "status 'maybe'" "status exists_inaccessible but it holds a 0" \
           "restriction flag 'gdpr'" "'narrative_localisation' was removed" "connector Mixpanel: no status" \
           "category 'perforce' is not a categories.json key" "volume is a bare number" \
           "FAIL  1. Unknowns are not zeros" "FAIL  2. Every category" "FAIL  3. Client-owned" \
           "category communication is used but has no staff_personal_data flag" \
           "FAIL  4. Code figures are own code only" "repo-a: script flags not settled with the studio: plugins" \
           "FAIL  5. Blueprint-heavy projects" "repo-b: an Unreal project without Blueprint figures" \
           "FAIL  7. Traceable-work counts state their method" "traceable.json build_fix: a count without its method"; do
  grep -q "$pat" "$WORK/last.log" || { echo "FAIL - check did not report: $pat"; cat "$WORK/last.log"; exit 1; }
done
grep -q "PASS  6\. " "$WORK/last.log"
pass "check reports missing statuses, unlabelled numbers, estimates without method, zeros that should be unknown, and each failing 'Before finishing' check"

# --- bundle
mkdir -p "$OUT/code/repo-a/.state" "$OUT/raw" "$OUT/data"
echo '{"secret": "checkpoint"}' > "$OUT/code/repo-a/.state/progress.json"
echo 'name,email' > "$OUT/raw/export.csv"
echo 'id,message' > "$OUT/data/messages.csv"
printf 'PK' > "$OUT/data/slack-export.zip"
cp "$HERE/templates/secrets.local.env.example" "$OUT/secrets.local.env"
"$PY" -c 'import sys; open(sys.argv[1], "a").write("GITHUB_TOKEN=gh" + "p_" + "Zx81" * 9 + "\n")' "$OUT/secrets.local.env"
rm -f "$OUT/studio-data-assessment.md"; fails "bundle refuses without a current manifest" "$PY" "$S" bundle "$OUT" --date 2026-01-02
"$PY" "$S" manifest "$OUT" --date 2026-11-27 >/dev/null
"$PY" "$S" check "$OUT" >"$WORK/check-after.log" || { cat "$WORK/check-after.log"; exit 1; }
grep -q "check OK" "$WORK/check-after.log"
"$PY" "$S" bundle "$OUT" --date 2026-01-02 >"$WORK/bundle.log"
Z="$OUT/studio-bundle-2026-01-02.zip"
test -s "$Z"
"$PY" - "$Z" <<'EOF'
import sys, zipfile
names = set(zipfile.ZipFile(sys.argv[1]).namelist())
for must in ["studio-data-assessment.md", "staff.json", "tools.json", "categories.json", "connectors.json", "systems.json",
             "traceable.json", "assessment-runbook.md", "research/01-workforce.md", "research/06-comms-business.md",
             "code/repo-a/measure.json", "code/repo-a/commits.sha256.txt", "code/repo-a/own_files.sha256.txt",
             "data/measure.json"]:
    assert must in names, must
for n in names:
    assert ".state" not in n and not n.startswith("raw/") and not n.endswith((".zip",)) and n != "data/messages.csv", n
    assert "secrets" not in n and not n.endswith(".env") and "salt" not in n, n
assert "studio-summary.md" not in names
EOF
grep -q "code/repo-a/measure.json" "$WORK/bundle.log"
grep -q "secrets.local.env  (secrets file: never sent)" "$WORK/bundle.log"
pass "bundle includes the manifest, measure.json and commit id lists; excludes .state (salts), raw data, exports and secrets.local.env"
"$PY" "$S" progress "$OUT" --sheet "$EX/staff-by-year-filled.xlsx" >/dev/null
"$PY" "$S" dashboard "$OUT" >/dev/null
"$PY" - "$OUT/dashboard.html" "$HERE/tests/fill_example.py" <<'EOF'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
assert "Send these 2 files" in t and "studio-bundle-2026-01-02.zip" in t and "staff-by-year-filled.xlsx" in t, "send box once check passes"
assert "Export " in t or "measured" in t
assert not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", t), "no email addresses"
assert "http://" not in t and "https://" not in t and "<script" not in t
EOF
"$PY" "$S" bundle "$OUT" --date 2026-01-02 >"$WORK/bundle2.log"
grep -q "dashboard.html  (local dashboard file: never sent)" "$WORK/bundle2.log"
grep -q "progress.json  (local dashboard file: never sent)" "$WORK/bundle2.log"
pass "dashboard shows the send box with both files once check passes; dashboard and progress are never bundled"
# a result that changes after the bundle hides the send box; dotfiles in an export folder do not count as measured
sleep 1; printf "\n" >> "$OUT/code/repo-a/measure.json"; touch "$OUT"/studio-bundle-*.zip   # newer file time, older content
mkdir -p "$OUT/exports/hubspot" && printf 'x' > "$OUT/exports/hubspot/.DS_Store"
"$PY" "$S" dashboard "$OUT" >/dev/null
"$PY" - "$OUT/dashboard.html" <<'EOF'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
assert "Send these 2 files" not in t, "a bundle older than the results is not offered"
assert "Export GitHub" not in t, "code hosts are covered by the measured repos"
EOF
"$PY" - "$S" "$OUT" <<'EOF'
import importlib.util, sys, pathlib
spec = importlib.util.spec_from_file_location("s", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
out = pathlib.Path(sys.argv[2])
assert not m._nonempty_dir(out / "exports" / "hubspot"), "a .DS_Store is not an export"
import json
pp = out / "progress.json"; keep = pp.read_text(); pj = json.loads(keep)
pj["confirmed"] = [c for c in pj["confirmed"] if c != "drives"]; pj["steps"]["3"] = "done"; pp.write_text(json.dumps(pj))
steps = {n: s_ for n, _, s_ in m.dashboard_state(out)["steps"]}
assert steps[3] != "done", ("drives are done only when the user confirms there are no more", steps[3])
pp.write_text(keep)
for t in ("Adobe After Effects", "Customer Support"):
    w = []; m.text_problems("x", t, [], w); assert not w, (t, w)
w = []; m.text_problems("x", "Jane Roe", [], w); assert w
EOF
fails "bundle refuses when the manifest is older than a changed result" "$PY" "$S" bundle "$OUT" --date 2026-01-03
"$PY" "$S" manifest "$OUT" --date 2026-11-27 >/dev/null
"$PY" "$S" bundle "$OUT" --date 2026-01-03 >/dev/null
pass "a stale bundle hides the send box; dotfiles are not exports; drives need confirming; product and role phrases are not names"

# Why each source matters: priority tags, one plain "Why" line, High first, category fallback, chat-app note.
WHY="$WORK/why-out"
"$PY" "$S" init "$WHY" >/dev/null
"$PY" - "$WHY/tools.json" <<'EOF'
import json, sys
tools = [("Zoom", "Other"), ("Instagram", "Other"), ("WhatsApp", "Messaging"), ("Figma", "Design"), ("Jira", "Project management"),
         ("Discord", "Messaging"), ("Slack", "Messaging"), ("Odd Ticket Desk", "Support"), ("Mystery Tool", "Nonsense")]
json.dump({"tools": [{"tool": t, "category": c, "used": "yes"} for t, c in tools], "not_sure": []}, open(sys.argv[1], "w"))
EOF
"$PY" "$S" dashboard "$WHY" >/dev/null
"$PY" - "$WHY/dashboard.html" <<'EOF'
import re, sys
t = open(sys.argv[1], encoding="utf-8").read()
items = re.findall(r'<li><span class="tag (high|medium|low)">\w+</span> <b>([^<]+)</b>(?:<br><span class="why">Why: ([^<]+)</span>)?', t)
order = [p for p, _, _ in items]
assert order == sorted(order, key=["high", "medium", "low"].index), ("High first, then Medium, then Low", order)
by = {title: (p, why) for p, title, why in items}
assert by["Export Slack"][0] == "high" and "how the game was really made" in by["Export Slack"][1]
assert by["Export WhatsApp"][0] == "high" and "Only company groups and channels" in by["Export WhatsApp"][1], by["Export WhatsApp"]
assert "Only company groups and channels" in by["Export Instagram"][1] and by["Export Instagram"][0] == "medium"
assert "Only company groups and channels" not in by["Export Slack"][1]
assert by["Export Jira"][0] == "high" and "code changes" in by["Export Jira"][1]
assert by["Export Figma"][0] == "medium" and by["Export Zoom"][0] == "low"
assert "Player support tickets" in by["Export Odd Ticket Desk"][1], "category fallback"
assert by["Export Mystery Tool"][0] == "low" and by["Export Mystery Tool"][1], "generic fallback"
assert all(len(w.split(".")[0].split()) <= 18 for _, w in by.values() if w)
assert by["Connect every drive and machine that holds studio data (0 measured so far)"][0] == "high"
assert "http://" not in t and "https://" not in t and "<script" not in t and "@import" not in t and "url(" not in t
EOF
pass "dashboard: priority tags and a Why line per to-do, High first, category and generic fallbacks, chat-app note"

cp "$OUT/research/04-pipeline.md" "$WORK/04.bak"
"$PY" -c 'import sys; open(sys.argv[1], "a").write("key for later: xo" + "xp-" + "9876-5432-" + "wxyz" * 4 + "\n")' "$OUT/research/04-pipeline.md"
fails "bundle refuses a file that holds a secret, even with --allow-leaks" "$PY" "$S" bundle "$OUT" --allow-leaks
grep -q "research/04-pipeline.md: looks like it contains a Slack" "$WORK/last.log"
cp "$WORK/04.bak" "$OUT/research/04-pipeline.md"

echo "see owner at someone@example.org" >> "$OUT/research/02-code.md"
fails "bundle refuses a file with an email address" "$PY" "$S" bundle "$OUT"
sed -i.bak '$d' "$OUT/research/02-code.md" && rm -f "$OUT/research/02-code.md.bak"
echo "found in /home/someone/projects" >> "$OUT/research/03-production.md"
fails "bundle refuses a file with an absolute path" "$PY" "$S" bundle "$OUT"

# measure-code version and sync gate
G="$WORK/gate"; "$PY" "$S" init "$G" >/dev/null
mkd() { mkdir -p "$G/code/$1"; printf '%s' "$2" > "$G/code/$1/measure.json"; }
mkd old '{"tool_version": "0.8.0", "status_reasons": [], "sync": {"status": "fetched"}}'
mkd nosync '{"tool_version": "0.8.4", "status_reasons": []}'
mkd wtfail '{"tool_version": "0.8.4", "status_reasons": ["tree_not_primary"], "sync": {"status": "fetched"}}'
mkd failed '{"tool_version": "0.8.4", "status_reasons": ["sync_failed"], "sync": {"status": "failed"}}'
mkd good '{"tool_version": "0.8.4", "status_reasons": [], "sync": {"status": "fetched"}, "branches": {"lfs": "git_lfs_missing"}}'
mkd plastic '{"tool_version": "0.8.4", "status_reasons": [], "sync": {"status": "no_remote"}}'
"$PY" "$S" check "$G" > "$WORK/gate.txt" 2>&1 || true
for want in "code/old: measured with measure-code 0.8.0" "code/nosync: no sync record" "code/wtfail: the measured branch could not be checked out" \
            "code/failed: could not fetch" "code/good: LFS files"; do
  grep -q "$want" "$WORK/gate.txt" || { echo "FAIL - check did not report: $want"; cat "$WORK/gate.txt"; exit 1; }
done
grep -q "ERROR: code/good" "$WORK/gate.txt" && { echo "FAIL - a good 0.8.4 run was refused"; exit 1; }
grep -q "ERROR: code/plastic" "$WORK/gate.txt" && { echo "FAIL - a repo with no remote (converted from Plastic) was refused"; exit 1; }
grep -qi "warn.*code/plastic.*no_remote" "$WORK/gate.txt" || { echo "FAIL - a repo with no remote is not warned"; grep plastic "$WORK/gate.txt"; exit 1; }
echo "ok - check refuses code from measure-code before 0.8.4, unsynced runs and runs on the wrong branch"

# an older result is accepted only with a fresh, matching, complete ok_keep drift.json from drift_check 0.8.4+
mkd kept '{"tool_version": "0.7.0", "status_reasons": []}'
mkd forged '{"tool_version": "0.6.0", "status_reasons": []}'
mkd broken '{"tool_version": "0.6.0", "status_reasons": []}'
mkd unsynced '{"tool_version": "0.7.0", "status_reasons": []}'
mkd stale '{"tool_version": "0.7.0", "status_reasons": []}'
mkd mism '{"tool_version": "0.7.0", "status_reasons": []}'
mkd rerun '{"tool_version": "0.7.0", "status_reasons": []}'
mkd oldtool '{"tool_version": "0.7.0", "status_reasons": []}'
"$PY" - "$G" <<'PYEOF'
import json, sys, hashlib, pathlib, datetime as dt
g = pathlib.Path(sys.argv[1]) / "code"
now = dt.datetime.now(dt.timezone.utc)
def put(lbl, verdict="ok_keep", ver="0.8.4", days=0, sha=None, sync="fetched"):
    m = (g / lbl / "measure.json").read_bytes(); md = json.loads(m)
    d = {"schema": "october.drift/v1", "tool": "drift_check", "tool_version": ver, "verdict": verdict,
         "reasons": [] if verdict == "ok_keep" else ["commits_missing"], "label": md.get("label"), "sync_status": sync,
         "checked_at": (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "previous": {"file_sha256": sha or hashlib.sha256(m).hexdigest(), "payload_verified": True,
                      "commits": (md.get("git") or {}).get("commits")},
         "now": {"commits_all_branches": 5}}
    (g / lbl / "drift.json").write_text(json.dumps(d))
put("kept"); put("stale", days=45); put("mism", sha="0" * 64); put("rerun", verdict="rerun"); put("oldtool", ver="0.8.2")
put("unsynced", sync="skipped")
m = (g / "forged" / "measure.json").read_bytes()  # the five fields an older gate accepted
(g / "forged" / "drift.json").write_text(json.dumps({"schema": "october.drift/v1", "tool_version": "0.8.4", "verdict": "ok_keep",
    "checked_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "previous": {"file_sha256": hashlib.sha256(m).hexdigest()}}))
(g / "broken" / "drift.json").write_text("[1, 2")
PYEOF
"$PY" "$S" check "$G" > "$WORK/gate2.txt" 2>&1 || true
grep -q "ERROR: code/kept" "$WORK/gate2.txt" && { echo "FAIL - an ok_keep drift check was not accepted"; cat "$WORK/gate2.txt"; exit 1; }
for l in stale mism rerun oldtool unsynced forged broken; do
  grep -q "ERROR: code/$l: measured with measure-code 0.[67].0" "$WORK/gate2.txt" || { echo "FAIL - $l drift was accepted"; cat "$WORK/gate2.txt"; exit 1; }
done
grep -q "Traceback" "$WORK/gate2.txt" && { echo "FAIL - check crashed on a malformed drift.json"; exit 1; }
echo "ok - check accepts an older result only with a fresh, matching, complete ok_keep drift check; forged and malformed ones are refused"

# a later session finds the earlier workspace; several studios on one machine stay apart
H="$WORK/home"; mkdir -p "$H"
HOME="$H" USERPROFILE="$H" "$PY" "$S" where >/dev/null 2>&1 && { echo "FAIL - where found a workspace in an empty home"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init --name Alpha >/dev/null
[ -f "$H/studio-assessment/categories.json" ] && [ -f "$H/.studio-assessments.json" ] || { echo "FAIL - init without a folder did not use the default"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init >/dev/null    # one workspace: a bare init reuses it
HOME="$H" USERPROFILE="$H" "$PY" "$S" dashboard >/dev/null || { echo "FAIL - dashboard did not default to the only workspace"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init "$WORK/elsewhere" --name Beta >/dev/null
HOME="$H" USERPROFILE="$H" "$PY" "$S" where > "$WORK/where.txt"
grep -q "Alpha" "$WORK/where.txt" && grep -q "Beta" "$WORK/where.txt" && grep -q "$WORK/elsewhere" "$WORK/where.txt" || { echo "FAIL - where does not list every workspace"; cat "$WORK/where.txt"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init >/dev/null 2>&1 && { echo "FAIL - a bare init picked one of two studios"; exit 1; }
rc=0; HOME="$H" USERPROFILE="$H" "$PY" "$S" check >/dev/null 2>&1 || rc=$?; [ $rc -eq 2 ] || { echo "FAIL - check without a folder did not stop on two workspaces"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init --name Alpha | grep -q "$H/studio-assessment" || { echo "FAIL - init --name did not find Alpha"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init "$H/studio-assessment" --name Beta >/dev/null 2>&1 && { echo "FAIL - init reused another studio's folder"; exit 1; }
HOME="$H" USERPROFILE="$H" "$PY" "$S" init --name Gamma | grep -q "studio-assessment-gamma" || { echo "FAIL - a third studio did not get its own folder"; exit 1; }
echo "ok - workspaces per studio: default folder, registry, where lists all, bare init/check refuse to guess"
# measured data sources (one measure.json with a sources list) are not shown as exports still to do
cp -R "$HERE/examples/mossbell/out" "$WORK/exdash"
"$PY" "$S" dashboard "$WORK/exdash" >/dev/null
"$PY" - "$WORK/exdash/dashboard.html" <<'EOF'
import sys
t = open(sys.argv[1], encoding="utf-8").read()
for tool in ("Slack", "Jira", "BigQuery", "Google Workspace", "Discord", "GitHub"):
    assert f"Export {tool}<" not in t and f"Export {tool} " not in t, f"{tool} is measured, not a to-do"
EOF
echo "ok - dashboard counts data tools measured through a sources list"
PYTHONIOENCODING=ascii "$PY" "$S" check "$WORK/exdash" >/dev/null 2>&1 || true
PYTHONIOENCODING=ascii "$PY" "$S" check "$WORK/exdash" 2>&1 | grep -q "Traceback" && { echo "FAIL - check crashed on an ascii console"; exit 1; }
echo "ok - an ascii (cp1252-like) console never crashes check"
printf '{"files": {"Source/x.cpp": "excluded"}}' > "$WORK/exdash/code/settle.json"
printf '{"themes": ["raw draft"]}' > "$WORK/exdash/code/census-draft.json"
"$PY" "$S" manifest "$WORK/exdash" >/dev/null 2>&1 || true
"$PY" "$S" bundle "$WORK/exdash" --date 2026-01-03 --allow-leaks > "$WORK/b3.log" 2>&1 || true
"$PY" - "$WORK/exdash" <<'EOF'
import sys, zipfile, pathlib
z = zipfile.ZipFile(next(pathlib.Path(sys.argv[1]).glob("studio-bundle-2026-01-03.zip")))
names = z.namelist()
assert not any(n.endswith(("settle.json", "census-draft.json")) for n in names), names
EOF
echo "ok - settle.json and drafts are never bundled"
"$PY" - "$S" <<'EOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("st", sys.argv[1]); st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)
for u in ("bitbucket.org/team/game", "see gitlab.com/a/b for it", "git@github.com:org/repo.git", "build.example.net/org/repo", "https://x.io", "www.studio.com"):
    assert st.URL_RE.search(u), u
for t in ("and/or", "client/server split", "v1.2/x", "measure-code 0.8.4/0.8.3", "e.g. a/b"):
    assert not st.URL_RE.search(t), t
EOF
echo "ok - check 8 catches links without a scheme"
"$PY" - "$S" <<'EOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("st", sys.argv[1]); st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)
assert st.same_studio("Studio A", "StudioA") and st.same_studio("studio-a", "STUDIO A") and not st.same_studio("Studio A", "Studio B")
assert not st.same_studio("", "")
EOF
echo "ok - studio names match without case, spaces or punctuation (no duplicate workspace)"
echo "selftest passed ($("$PY" --version 2>&1))"
