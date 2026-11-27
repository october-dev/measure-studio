# Example output

Everything in this folder is **synthetic**. "Mossbell Studios", its projects ("Game A", "Prototype G", "Co-dev M" ...), headcounts, dates, statuses, systems, repos, people (only ever as hashed keys), commits (only ever as hashed ids), tickets and every count are invented to show the formats. They describe no real company or dataset.

- `mossbell/sheet/`: the staff sheet as the made-up studio filled it in, as `staff-by-year-filled.xlsx` and as the same six CSVs a studio without Excel would send. Sixteen years (2011-2026) with averages split into full-time and contractor/part-time, an estimated year, a self-reported year, a fully unknown year (2022), outsourced headcounts that are not known (2020, 2021), ten projects (two client-owned, one unclear), the studio's history, and a Tools tab with 18 tools used, 5 not used and 2 "Not sure".
- `mossbell/out/`: the workspace built from it, with a result from every sibling skill in its own shape:
  - `code/repo-a` to `code/repo-f`: six measure-code results. repo-a is an Unreal 5.3 game with Blueprint figures from the Blueprint counter (own Content folders only, template and bought folders excluded); repo-b is a Blueprint-heavy Unreal prototype (few lines of code, many Blueprint nodes); repo-c is a live Unity game and **repo-d a fork of it that shares 1,107 commits and 540 files**; repo-e holds the old Perforce server's code streams (changelists, people merged from accounts by hand); repo-f is a Python tool. Each has `commits.sha256.txt` and `own_files.sha256.txt` (hashed ids, one studio salt), so the manifest counts the fork's shared history and files once.
  - `data/measure.json`: measure-data sources for email (a mailbox export), chat (Slack, a Discord community), tickets (Jira, with hashed resolved bug keys), analytics (a BigQuery export), a player database and a shared drive.
  - `art/art-nas` (art and audio source) and `disk/build-server` (build logs, crash dumps, profiling captures).
  - `systems.json`: systems counted by hand (the Perforce content depots, Confluence, the Google Workspace admin console, Jenkins history, Sentry, GameAnalytics, Steam, a CRM, finance, HR and IT service desk).
  - `traceable.json`: six traceable-work counts with their methods; bug to fix is computed by `manifest` from the hashed ticket keys.
  - `studio-data-assessment.md`: the manifest, with every block A to H filled in, then the counting definitions, the next inputs and the totals-only appendix.
  - `check.txt` and `bundle.txt`: what `check` and `bundle` print.

Rebuild it with:

```bash
E=examples/mossbell/out
rm -rf $E
python3 scripts/studio.py init $E
python3 scripts/studio.py sheet examples/mossbell/sheet/staff-by-year-filled.xlsx --out $E
python3 tests/fill_example.py $E                               # synthetic sibling results, systems.json, traceable.json
python3 scripts/studio.py manifest $E --date 2026-11-27        # -> studio-data-assessment.md
python3 scripts/studio.py check $E > $E/check.txt              # every "Before finishing" check passes
python3 scripts/studio.py bundle $E --date 2026-11-27 > $E/bundle.txt && rm $E/studio-bundle-*.zip
```

The sheet was generated with `python3 scripts/build_templates.py --example examples/mossbell/sheet` (needs openpyxl and measure-data's `docs/tools.json` for the Tools tab).
