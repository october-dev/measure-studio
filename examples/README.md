# Example output

Everything in this folder is **synthetic**. "Lanternfish Interactive", its projects ("Game A", "Port D", "Engine H" ...), headcounts, dates, statuses and the repo figures are invented to show the formats. They describe no real company or dataset.

- `lanternfish/sheet/`: the staff sheet as the made-up studio filled it in, as `staff-by-year-filled.xlsx` and as the same five CSVs a studio without Excel would send. It includes an estimated year, a self-reported year, a fully unknown year (2022), an outsourced headcount that is not known (2020), a client-owned project and an unclear one. Its Tools tab marks 15 tools used (with where the data is and how it can be reached), 4 not used and 2 "Not sure"; `out/tools.json` is what `sheet` makes of it.
- `lanternfish/out/`: a workspace built from it:

  ```bash
  python3 scripts/studio.py init examples/lanternfish/out
  python3 scripts/studio.py sheet examples/lanternfish/sheet/staff-by-year-filled.xlsx --out examples/lanternfish/out
  python3 tests/fill_example.py examples/lanternfish/out      # synthetic statuses, connectors and one repo result (block-E row)
  python3 scripts/studio.py check examples/lanternfish/out    # -> check.txt
  python3 scripts/studio.py summary examples/lanternfish/out  # -> studio-summary.md
  python3 scripts/studio.py bundle examples/lanternfish/out --date 2026-11-27   # -> bundle.txt (zip not committed)
  ```

  `code/repo-a/measure.json` stands in for a measure-code result in the labelled-number shape: one block-E code table row (SKILL.md section 8) for an Unreal prototype, with own LOC, Blueprints and Blueprint nodes (as the Blueprint counter reports them), commits, contributors, PRs, % merged, source and test files, first/last commit and own/excluded Content folders, each labelled. `code/repo-a/report.md` shows the same row as the block-E table with a Total row and the exclusions.

  `studio-summary.md` is what `summary` makes of the workspace: headline totals, the code table, the connectors check, staff by year from the sheet and every category's status. Communications, files, databases and art say "not measured" because this synthetic studio has only one code result; `tests/fill_measures.py` builds a fuller synthetic set (two more repos, a measure-data run, an art library and a disk scan) that the selftest summarises.

The sheet was generated with `python3 scripts/build_templates.py --example examples/lanternfish/sheet` (with a measure-data clone next to this repository for the Tools tab).
