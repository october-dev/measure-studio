#!/usr/bin/env bash
# Checks studio.py end to end on synthetic data: init, sheet parsing (the filled example sheet as xlsx and as CSV,
# the blank template, and broken sheets that must be refused), check (passes when complete, fails on missing
# statuses, unlabelled numbers and zeros that should be unknown) and bundle (only safe files; refuses leaks).
# Also the Tools tab (tools.json; secrets anywhere in the sheet are refused) and that bundle never takes secrets.local.env.
# Also checks that SKILL.md starts with the broker's text and has valid frontmatter, and that
# scripts/count_blueprints.py is the SKILL.md appendix verbatim, compiles and runs (empty folder, LFS pointer).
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
assert "## 8. Counting code (own code only)" in head and "## Appendix: Blueprint counter" in head
for k in ["source_control", "servers_storage", "pre_chatgpt", "2022-11-30", "client_owned", "Mixpanel", "Cloudflare",
          "count_blueprints.py", "section 8", "block-E", "staff-by-year.xlsx", "measure-disk", "master-valuate",
          "full mode", "Tools tab", "secrets.local.env", "Not sure"]:
    assert k in tail, k
for bad in ["repo-code-metadata", "TODO: repo-code", "coming"]:
    assert bad not in tail, bad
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
assert a["summary"]["used"] == 15 and a["summary"]["not_used"] == 4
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
  'staff:rows[0][0] = rows[0][0]; import os; p2 = os.path.join(os.path.dirname(p), "staff-by-year.csv"); r2 = list(csv.reader(open(p2, newline=""))); r2[3][9] = "tok" + "en: " + "q" * 6 + "Z9" * 6; csv.writer(open(p2, "w", newline="")).writerows(r2)'; do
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
"$PY" - "$OUT/code/repo-a/measure.json" "$OUT/code/repo-a/report.md" <<'EOF'
import json, sys
m = json.load(open(sys.argv[1])); r = open(sys.argv[2]).read()
for k in ["project", "type", "engine", "vcs", "own_loc", "primary_language", "blueprints", "blueprint_nodes", "commits",
          "contributors", "prs", "pct_merged", "source_files", "test_files", "first_commit", "last_commit",
          "assets_own", "assets_excluded"]:
    assert k in m, k
for k in ["blueprints", "blueprint_nodes"]:
    assert m[k]["label"] == "verified" and isinstance(m[k]["value"], int) and m[k]["value"] > 0, k
    assert "count_blueprints.py" in m[k]["method"], k
assert "| Project | Type | Engine | VCS | Own LOC | Primary language | Blueprints | Blueprint nodes | Commits " in r
assert "| Contributors (people) | PRs | % merged | Source files | Test files | First / last commit | Assets own / excluded |" in r
assert "**Total**" in r and "unknown" not in r and "TODO" not in r
EOF
pass "check passes on the filled workspace; the code result has every block-E field and labelled Blueprint figures"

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
cp "$HERE/templates/secrets.local.env.example" "$OUT/secrets.local.env"
"$PY" -c 'import sys; open(sys.argv[1], "a").write("GITHUB_TOKEN=gh" + "p_" + "Zx81" * 9 + "\n")' "$OUT/secrets.local.env"
"$PY" "$S" bundle "$OUT" --date 2026-01-02 >"$WORK/bundle.log"
Z="$OUT/studio-bundle-2026-01-02.zip"
test -s "$Z"
"$PY" - "$Z" <<'EOF'
import sys, zipfile
names = set(zipfile.ZipFile(sys.argv[1]).namelist())
for must in ["staff.json", "tools.json", "categories.json", "connectors.json", "assessment-runbook.md", "research/01-workforce.md",
             "research/06-comms-business.md", "code/repo-a/measure.json", "code/repo-a/report.md"]:
    assert must in names, must
for n in names:
    assert ".state" not in n and not n.startswith("raw/") and not n.endswith((".zip",)) and n != "data/messages.csv", n
    assert "secrets" not in n and not n.endswith(".env"), n
EOF
grep -q "code/repo-a/measure.json" "$WORK/bundle.log"
grep -q "secrets.local.env  (secrets file: never sent)" "$WORK/bundle.log"
pass "bundle includes manifests, reports, measure.json, staff.json, tools.json; excludes .state, raw data, exports and secrets.local.env"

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

echo "selftest passed ($("$PY" --version 2>&1))"
