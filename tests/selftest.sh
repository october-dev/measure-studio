#!/usr/bin/env bash
# Checks studio.py end to end on synthetic data: init, sheet parsing (the filled example sheet as xlsx and as CSV,
# the blank template, and broken sheets that must be refused), check (passes when complete, fails on missing
# statuses, unlabelled numbers and zeros that should be unknown) and bundle (only safe files; refuses leaks).
# Also checks that SKILL.md starts with the broker's text and has valid frontmatter.
# Usage: bash tests/selftest.sh   (PY=/path/to/python3 to pick an interpreter)
set -euo pipefail
PY="${PY:-python3}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
S="$HERE/scripts/studio.py"
EX="$HERE/examples/lanternfish/sheet"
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
for k in ["source_control", "servers_storage", "pre_chatgpt", "2022-11-30", "client_owned", "Mixpanel", "Cloudflare",
          "repo-code-metadata", "staff-by-year.xlsx", "measure-disk", "master-valuate", "full mode"]:
    assert k in tail, k
EOF
pass "SKILL.md frontmatter and orchestration section"

# --- init
OUT="$WORK/out"
"$PY" "$S" init "$OUT" >/dev/null
for f in research/01-workforce.md research/02-code.md research/03-production.md research/04-pipeline.md \
         research/05-content.md research/06-comms-business.md assessment-runbook.md categories.json connectors.json; do
  test -s "$OUT/$f" || { echo "FAIL - init did not create $f"; exit 1; }
done
echo "edited" >> "$OUT/research/01-workforce.md"
"$PY" "$S" init "$OUT" | grep -q "kept     research/01-workforce.md"
grep -q edited "$OUT/research/01-workforce.md"
pass "init creates the six workstreams, runbook, categories and connectors, and keeps existing files"

# --- check before anything is filled
fails "check fails on an empty workspace (no statuses)" "$PY" "$S" check "$OUT"
grep -q "category source_control: no status" "$WORK/last.log"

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
assert len(y) == 13 and min(y) == 2014 and max(y) == 2026
assert y[2017]["unique_people"] == {"value": 18, "label": "verified"}
assert y[2019]["label"] == "estimated" and y[2019]["average_headcount"]["method"]
assert y[2020]["outsourced_people"] == {"value": None, "label": "unknown"}
assert y[2022]["label"] == "unknown" and all(y[2022][k]["value"] is None for k in ("unique_people", "average_headcount"))
assert y[2021]["label"] == "self_reported"
assert a["totals"]["peak_unique_people"]["value"] == 27 and a["totals"]["peak_unique_people"]["year"] == 2019
assert a["studio_facts"]["founded"] == {"value": 2014, "label": "verified"}
assert a["studio_facts"]["model_publishing_pct"]["value"] == 0
assert len(a["projects"]) == 8
own = {p["project"]: p["ownership"] for p in a["projects"]}
assert own["Game B"] == "client_owned" and own["Engine H"] == "unclear" and own["Game A"] == "own"
assert [p for p in a["projects"] if p["project"] == "Game B"][0]["restriction_flags"] == ["client_owned"]
assert len(a["systems"]) == 18 and a["systems"]["builds_ci"]["status"] == "exists_inaccessible"
assert a["validation"]["ok"] is True
txt = json.dumps(a)
assert "@" not in txt
EOF
pass "sheet parses the filled example (xlsx and CSV identical; labels, unknowns, ownership, systems)"

"$PY" "$S" sheet "$HERE/templates/staff-by-year.xlsx" --out "$WORK/blank" >/dev/null
"$PY" - "$WORK/blank/staff.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert [y["year"] for y in d["years"]] == list(range(2010, 2027))
assert all(y["label"] == "unknown" and y["unique_people"]["value"] is None for y in d["years"])
assert len(d["systems"]) == 18 and all(s["status"] is None for s in d["systems"].values())
EOF
pass "blank template parses: 2010-2026 all unknown, 18 systems"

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
fails "sheet refuses an email address" "$PY" "$S" sheet "$(mk_bad email 'rows[3][9] = "ask jane.doe@example.com"')" --out "$WORK/bad"
grep -q "email" "$WORK/last.log"
fails "sheet refuses splits that exceed unique people" "$PY" "$S" sheet "$(mk_bad sum 'rows[3][2] = "40"')" --out "$WORK/bad"
grep -q "more than Unique people" "$WORK/last.log"
fails "sheet refuses 0 under label Unknown" "$PY" "$S" sheet "$(mk_bad zero 'rows[9][1] = "0"')" --out "$WORK/bad"
grep -q "unknown is blank, never 0" "$WORK/last.log"
fails "sheet refuses numbers with no label" "$PY" "$S" sheet "$(mk_bad nolabel 'rows[2][8] = ""')" --out "$WORK/bad"
grep -q "without a label" "$WORK/last.log"
fails "sheet refuses Estimated with no method" "$PY" "$S" sheet "$(mk_bad nomethod 'rows[6][9] = ""')" --out "$WORK/bad"
grep -q "needs a method" "$WORK/last.log"
fails "sheet refuses average headcount above unique people" "$PY" "$S" sheet "$(mk_bad avg 'rows[2][7] = "9"')" --out "$WORK/bad"
fails "sheet refuses text in a count" "$PY" "$S" sheet "$(mk_bad text 'rows[2][1] = "lots"')" --out "$WORK/bad"
d="$WORK/bad-names"; mkdir -p "$d"; cp "$EX"/*.csv "$d/"
"$PY" - "$d/staff-by-year.csv" <<'EOF'
import csv, sys
rows = list(csv.reader(open(sys.argv[1], newline="")))
rows[2][9] = "Payroll, checked by Priya Raman"
csv.writer(open(sys.argv[1], "w", newline="")).writerows(rows)
EOF
"$PY" "$S" sheet "$d/staff-by-year.csv" --out "$WORK/bad" | grep -q "may be a person's name"
pass "sheet warns about a possible person's name"

# --- check passes once everything is filled
"$PY" "$HERE/tests/fill_example.py" "$OUT"
"$PY" "$S" check "$OUT" >"$WORK/check.log" || { cat "$WORK/check.log"; exit 1; }
grep -q "check OK" "$WORK/check.log"
pass "check passes on the filled workspace"

cp -r "$OUT" "$WORK/c1"
"$PY" - "$WORK/c1" <<'EOF'
import json, sys, pathlib
o = pathlib.Path(sys.argv[1])
m = json.loads((o / "code/repo-a/measure.json").read_text())
m["commits"] = {"value": 9310}                                     # no label
m["blueprints"] = {"value": 0, "label": "unknown"}                 # zero that should be null
m["own_loc"] = {"value": 1000, "label": "estimated"}               # estimate without a method
(o / "code/repo-a/measure.json").write_text(json.dumps(m))
c = json.loads((o / "categories.json").read_text())
c["categories"]["audio"]["status"] = None
c["categories"]["profiling"]["status"] = "maybe"
c["categories"]["builds_ci"]["build_logs"] = {"value": 0, "label": "unknown"}
c["categories"]["telemetry"]["restriction_flags"] = ["gdpr"]
del c["categories"]["communication"]
(o / "categories.json").write_text(json.dumps(c))
n = json.loads((o / "connectors.json").read_text())
n["connectors"]["Mixpanel"]["status"] = None
(o / "connectors.json").write_text(json.dumps(n))
st = json.loads((o / "staff.json").read_text())
st["systems"]["audio"]["status"] = None   # no fallback status from the staff sheet either
(o / "staff.json").write_text(json.dumps(st))
EOF
fails "check fails on the broken workspace" "$PY" "$S" check "$WORK/c1"
for pat in "commits: number 9310 has no label" "blueprints: 0 with label unknown" "estimated without a method" \
           "category audio: no status" "status 'maybe'" "status exists_inaccessible but it holds a 0" \
           "restriction flag 'gdpr'" "'communication' was removed" "connector Mixpanel: no status"; do
  grep -q "$pat" "$WORK/last.log" || { echo "FAIL - check did not report: $pat"; cat "$WORK/last.log"; exit 1; }
done
pass "check reports missing statuses, unlabelled numbers, estimates without method, zeros that should be unknown"

# --- bundle
mkdir -p "$OUT/code/repo-a/.state" "$OUT/raw" "$OUT/data"
echo '{"secret": "checkpoint"}' > "$OUT/code/repo-a/.state/progress.json"
echo 'name,email' > "$OUT/raw/export.csv"
echo 'id,message' > "$OUT/data/messages.csv"
printf 'PK' > "$OUT/data/slack-export.zip"
"$PY" "$S" bundle "$OUT" --date 2026-01-02 >"$WORK/bundle.log"
Z="$OUT/studio-bundle-2026-01-02.zip"
test -s "$Z"
"$PY" - "$Z" <<'EOF'
import sys, zipfile
names = set(zipfile.ZipFile(sys.argv[1]).namelist())
for must in ["staff.json", "categories.json", "connectors.json", "assessment-runbook.md", "research/01-workforce.md",
             "research/06-comms-business.md", "code/repo-a/measure.json", "code/repo-a/report.md"]:
    assert must in names, must
for n in names:
    assert ".state" not in n and not n.startswith("raw/") and not n.endswith((".zip",)) and n != "data/messages.csv", n
EOF
grep -q "code/repo-a/measure.json" "$WORK/bundle.log"
pass "bundle includes manifests, reports, measure.json, staff.json; excludes .state, raw data and exports"

echo "see owner at someone@example.org" >> "$OUT/research/02-code.md"
fails "bundle refuses a file with an email address" "$PY" "$S" bundle "$OUT"
sed -i.bak '$d' "$OUT/research/02-code.md" && rm -f "$OUT/research/02-code.md.bak"
echo "found in /home/someone/projects" >> "$OUT/research/03-production.md"
fails "bundle refuses a file with an absolute path" "$PY" "$S" bundle "$OUT"

echo "selftest passed ($("$PY" --version 2>&1))"
