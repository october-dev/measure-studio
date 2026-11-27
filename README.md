# measure-studio

An agent skill for Claude Code, Codex, Grok, Hermes and other coding agents that runs a **games studio's data assessment** end to end: which systems hold the studio's code, tickets, design docs, builds, crashes, telemetry, art, audio and chat, how much each holds, how many people worked there each year, and what is restricted. It is the one skill a studio runs: it calls the other October measurement skills underneath and produces a manifest in the format data buyers ask for. Counts only, with a label on every number. It never values the data or gives a legal opinion.

Part of the October measurement skills: [measure-disk](https://github.com/october-dev/measure-disk) · [measure-code](https://github.com/october-dev/measure-code) · [measure-data](https://github.com/october-dev/measure-data) · [measure-art](https://github.com/october-dev/measure-art) · **measure-studio**

## What is in it

- [`SKILL.md`](SKILL.md): the studio data assessment skill (`assess-studio-data`), written by a data broker and used verbatim with the author's permission, followed by an **"October orchestration (added)"** section that wires it to the sibling skills, the staff sheet, the connectors check, the category status table and the studio summary.
- [`templates/staff-by-year.xlsx`](templates/staff-by-year.xlsx): the sheet the studio fills in (instructions, staff by year 2010-2026, studio facts, projects, systems, and a **Tools** tab: every tool in measure-data's master list plus the connectors check, with "We used it?", years, where the data is and how it can be reached). The same sheets are in [`templates/`](templates/) as CSV files for people without Excel.
- [`templates/secrets.local.env.example`](templates/secrets.local.env.example): commented `KEY=` lines for the common connectors, with the read-only scope to ask for. The studio copies it to `secrets.local.env` on the machine running the assessment; keys never go in the sheet or the chat, and the file is never sent.
- [`scripts/studio.py`](scripts/studio.py): a small helper (standard library only) with five commands: `init`, `sheet`, `check`, `summary`, `bundle`.
- [`scripts/count_blueprints.py`](scripts/count_blueprints.py): the Unreal Blueprint counter from the appendix of SKILL.md, copied verbatim with the author's permission.

## Install

Requires Python 3.9+. No pip packages.

This is a plain agent skill: `SKILL.md` holds the instructions and `scripts/` holds the tools, so any coding agent that can read files and run Python can use it. Install the sibling skills next to it (same folder), because measure-studio calls them.

- **Claude Code**: clone it and its siblings into your skills folder. It is picked up as the `assess-studio-data` skill:
  ```bash
  cd ~/.claude/skills
  for s in measure-studio measure-disk measure-code measure-data measure-art; do
    git clone https://github.com/october-dev/$s
  done
  ```
- **Codex**: the same, into the Codex skills folder:
  ```bash
  cd ~/.codex/skills
  for s in measure-studio measure-disk measure-code measure-data measure-art; do
    git clone https://github.com/october-dev/$s
  done
  ```
  Or clone them anywhere and point Codex at `measure-studio/SKILL.md`. When Codex works inside the repo, it reads `AGENTS.md`, which points to `SKILL.md`.
- **Grok, Hermes and other agents**: clone them anywhere (one folder) and tell the agent: *"Read `<path>/measure-studio/SKILL.md` and follow it."*

The commands below use `$SKILL` for the folder you cloned measure-studio into, for example `SKILL=~/.claude/skills/measure-studio`.

## Use

In your coding agent (Claude Code, Codex, Grok, Hermes ...):

> Use measure-studio to assess our studio's data. The repos are in ~/work, the Jira and Slack exports are in ~/exports, and the art NAS is mounted at /Volumes/art.

The agent follows SKILL.md. The helper commands it uses:

```bash
S=$SKILL/scripts/studio.py
python3 $S init   ./studio-out                              # workstream files, runbook, categories.json, connectors.json
python3 $S sheet  ~/Downloads/staff-by-year.xlsx --out ./studio-out   # filled staff sheet -> staff.json + tools.json (validated; refuses secrets)
python3 $S check   ./studio-out                             # every category and connector has a status, every number a label
python3 $S summary ./studio-out                             # studio-summary.md: this studio's totals, code table, staff by year, statuses
python3 $S bundle  ./studio-out                             # studio-bundle-<date>.zip with only what is safe to send
```

Between `init` and `check`, the agent runs the sibling skills into the same folder (`studio-out/disk/`, `studio-out/code/<repo>/`, `studio-out/data/`, `studio-out/art/`), walks the connectors check with you (telemetry, backends, stores, ads), and fills in each category's status and restriction flags. `summary` then writes `studio-summary.md` from all of it, and `bundle` packs it.

Those four sibling skills are all a studio run needs. If you were told to install master-valuate: it isn't needed for a studio run. Skip it; the bundle is the deliverable.

### Quick and full mode

| | Quick mode | Full mode |
|---|---|---|
| When | A first buyer conversation; the information comes from the studio's answers and the staff sheet | You have authorised access to the studio's systems and want a real audit |
| Runs | `init`, the staff sheet, connectors check and category statuses, `check`, `summary`, `bundle` | All of quick mode, plus measure-disk on every machine and drive, measure-code on each repo, measure-data on each export and measure-art on content, all in full mode |
| Labels | Mostly `self_reported` and `unknown` | Mostly `verified`, with estimates stating their method |
| Time | Under an hour | Hours to days, depending on size; parallel agents per workstream where the runtime allows |

Whenever a sibling skill runs, it runs in **full mode** by default. Its simple (sampled) mode is used only if you ask for it.

### Labels and cutoffs

Every number carries `verified`, `estimated` (with a method), `self_reported`, `unknown` (written as `null`, never `0`) or `not_applicable`. Where dates exist, every source reports two shares: before 2025-01-01 (`pre_2025`) and before 2022-11-30 (`pre_chatgpt`).

### Code metrics

Code is counted as section 8 of SKILL.md says: own code only, with engine source, third-party plugins, bought or template content, vendored and generated code excluded, and contributors counted as people. measure-code is the helper that does this per repo and writes the block-E code table (Project, Type, Engine, VCS, Own LOC, Primary language, Blueprints, Blueprint nodes, Commits, Contributors, PRs, % merged, Source files, Test files, First / last commit, Assets own / excluded). For Unreal projects the Blueprint counter runs too:

```bash
python3 $SKILL/scripts/count_blueprints.py "<unreal project folder>"   # Blueprints and nodes per Content folder and plugin, then TOTAL
```

It is read-only, needs Python 3.8+ and nothing else, and flags LFS pointers and cooked assets, which mean the counts are incomplete.

## What to send back

Two files:

1. `studio-out/studio-bundle-<date>.zip` from `studio.py bundle`. It holds `studio-summary.md` (the per-studio summary from `studio.py summary`: headline totals, communications, files, the code table, telemetry and databases, art and engine content, staff by year, category statuses and labels; counts only), plus the manifests, reports, `measure.json` files, `staff.json`, `tools.json`, `categories.json`, `connectors.json` and the research notes, and the command prints every file in it. It never includes `.state/` folders or raw data, and it refuses to write the zip if a file contains an email address or an absolute path.
2. The filled staff sheet (`staff-by-year.xlsx`, or the CSV files).

## Privacy

- Read-only. No network calls from `studio.py`; the sibling skills follow their own privacy rules (counts only, people hashed).
- No names: the staff sheet asks for counts, and `sheet` refuses emails and warns about anything that looks like a person's name.
- Projects get neutral labels ("Game A"); repos get neutral labels ("repo-a").
- No secrets: API keys live only in `secrets.local.env` on the studio's machine (gitignored). `sheet` refuses a sheet with anything that looks like a key, token or password and writes nothing; `bundle` never includes `secrets.local.env` or any `.env` file and refuses to zip a file that looks like it holds a secret. Paths from the Tools tab stay in `.state/`, which is never bundled.

## Test

```bash
bash tests/selftest.sh                     # PY=/usr/bin/python3 bash tests/selftest.sh for another interpreter
```

It checks SKILL.md's frontmatter and orchestration section, that the Blueprint counter matches the SKILL.md appendix and runs (a TOTAL line on an empty folder, an LFS-pointer `.uasset` reported as `lfs pointer`), `init`, `sheet` on the synthetic filled sheet (xlsx and CSV must parse identically) and on the blank template, the Tools tab (tools.json, "Not sure" list, local paths kept out of it), that broken sheets are refused (an email, splits above unique people, 0 under Unknown, numbers without a label, an estimate without a method, a key or token in any cell), that `check` passes on a complete workspace and reports every kind of gap on a broken one, that `summary` writes the expected totals (including people merged across repos and the per-repo-maximum fallback) from synthetic results in each sibling's shape, that no link to a skill outside the run and no money wording remains, and that `bundle` includes the right files, leaves out `.state/`, raw data and `secrets.local.env`, and refuses leaks and secrets.

To rebuild the templates after changing the columns (maintainers only, needs openpyxl and a clone of [measure-data](https://github.com/october-dev/measure-data) next to this repository for the Tools tab, or `--tools-json <path to measure-data/docs/tools.json>`): `python3 scripts/build_templates.py`.

See [`examples/`](examples/) for a fully synthetic studio.

## License

MIT for everything October added (scripts, templates, tests, examples, docs and the "October orchestration (added)" section of SKILL.md). The original text of SKILL.md above that section is used with its author's permission; see [LICENSE](LICENSE).
