# Example output

Everything in this folder is **synthetic**. "Lanternfish Interactive", its projects ("Game A", "Port D", "Engine H" ...), headcounts, dates, statuses and the repo figures are invented to show the formats. They describe no real company or dataset.

- `lanternfish/sheet/`: the staff sheet as the made-up studio filled it in, as `staff-by-year-filled.xlsx` and as the same five CSVs a studio without Excel would send. It includes an estimated year, a self-reported year, a fully unknown year (2022), an outsourced headcount that is not known (2020), a client-owned project and an unclear one.
- `lanternfish/out/`: a workspace built from it:

  ```bash
  python3 scripts/studio.py init examples/lanternfish/out
  python3 scripts/studio.py sheet examples/lanternfish/sheet/staff-by-year-filled.xlsx --out examples/lanternfish/out
  python3 tests/fill_example.py examples/lanternfish/out      # synthetic statuses, connectors and one repo result
  python3 scripts/studio.py check examples/lanternfish/out    # -> check.txt
  python3 scripts/studio.py bundle examples/lanternfish/out --date 2026-11-27   # -> bundle.txt (zip not committed)
  ```

  `code/repo-a/measure.json` stands in for a measure-code result in the labelled-number shape. Its Blueprint figures are `null` with label `unknown` and a `TODO: repo-code-metadata` note, as SKILL.md requires until that skill is available.

The sheet was generated with `python3 scripts/build_templates.py --example examples/lanternfish/sheet`.
