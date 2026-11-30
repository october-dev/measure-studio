# measure-studio

An agent skill for Claude Code, Codex, Grok, Hermes and other coding agents that runs a **games studio's data assessment** end to end: which systems hold the studio's code, tickets, design docs, builds, crashes, telemetry, art, audio and chat, how much each holds, how many people worked there each year, and what is restricted. It is the one skill a studio runs: it calls the other October measurement skills underneath and produces a manifest in the format data buyers ask for. Counts only, with a label on every number. It never values the data or gives a legal opinion.

Part of the October measurement skills: [measure-disk](https://github.com/october-dev/measure-disk) · [measure-code](https://github.com/october-dev/measure-code) · [measure-data](https://github.com/october-dev/measure-data) · [measure-art](https://github.com/october-dev/measure-art) · **measure-studio**

## What is in it

- [`SKILL.md`](SKILL.md): the studio data assessment skill (`assess-studio-data`), written by a data broker and used verbatim with the author's permission, followed by an **"October orchestration (added)"** section that wires it to the sibling skills, the staff sheet, the connectors check, the category status table and the manifest (`studio-data-assessment.md`).
- [`templates/staff-by-year.xlsx`](templates/staff-by-year.xlsx): the sheet the studio fills in (instructions, staff by year 2010-2026, studio facts, projects, systems, and a **Tools** tab: every tool in measure-data's master list plus the connectors check, with "We used it?", years, where the data is and how it can be reached). The same sheets are in [`templates/`](templates/) as CSV files for people without Excel.
- [`templates/secrets.local.env.example`](templates/secrets.local.env.example): commented `KEY=` lines for the common connectors, with the read-only scope to ask for. The studio copies it to `secrets.local.env` on the machine running the assessment; keys never go in the sheet or the chat, and the file is never sent.
- [`scripts/studio.py`](scripts/studio.py): a small helper (standard library only) with eight commands: `where` (lists every assessment on this machine by studio name), `init --name <studio>` (default `~/studio-assessment`; a second studio gets its own folder), `sheet`, `check`, `manifest` (alias `summary`), `bundle`, plus `dashboard` (a local page with progress, what the studio needs to do and what was found; never sent) and `progress` (updates it).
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
python3 $S init     ./studio-out --name <studio>                            # workstream files, runbook, categories/connectors/systems/traceable.json, local salts
python3 $S sheet    ~/Downloads/staff-by-year.xlsx --out ./studio-out   # filled staff sheet -> staff.json + tools.json (validated; refuses secrets)
python3 $S check    ./studio-out                             # statuses and labels, plus SKILL.md's "Before finishing" list (PASS / FAIL each)
python3 $S manifest ./studio-out                             # studio-data-assessment.md: blocks A-H, definitions, next inputs, totals appendix
python3 $S bundle   ./studio-out                             # studio-bundle-<date>.zip with only what is safe to send
```

Between `init` and `check`, the agent runs the sibling skills into the same folder (`studio-out/disk/`, `studio-out/code/<repo>/`, `studio-out/data/`, `studio-out/art/`), walks the connectors check with you (telemetry, backends, stores, ads), fills in each category's status and restriction flags, and records systems it counted by hand (`systems.json`) and traceable-work counts (`traceable.json`). Every measure-code run gets the studio's salts, so a fork, copy, mirror or second Perforce stream is counted once:

```bash
python3 <measure-code>/scripts/measure_code.py <repo> --out ./studio-out/code/repo-a --label repo-a \
    --commit-salt-file ./studio-out/.state/commit-salt --link-salt "$(cat ./studio-out/.state/link-salt)"
```

`manifest` then writes `studio-data-assessment.md` from all of it, and `bundle` packs it.

### The manifest

`studio-data-assessment.md` is the final report the broker's skill asks for (SKILL.md sections 6 and 7), for one studio:

| Block | What it holds |
|---|---|
| A. Studio summary | One paragraph: operating dates, former names, history, studio model and split, peak and current headcount, projects by type and ownership, engines |
| B. Staff by year | Year, unique people, average full-time, average contractor/part-time, US / non-US, combined average, label (from the staff sheet; commit history corroborates it) |
| C. Projects | Every project with type, engine and version, platforms, status, dates, ownership flag and label |
| D. Systems manifest | One row per platform instance: data types, volume and unit, size in GB, date range, pre-Nov-2022 share, version history, restrictions, label; systems in use that nothing measured stay as rows marked unknown. Then the status of every category, the connectors check and the Tools tab |
| E. Code | The block-E table per repo, a Total row and what was excluded and why. Commits in the Total row are **distinct** across repos (with the per-repo sum beside them); own lines count a file shared by two repos once |
| F. Traceable work | Seven workflows, one number each with its method, or unknown with what would establish it |
| G. Totals | Systems, size, date range, own lines of code, Blueprints and nodes, distinct commits, contributors, one total per unit |
| H. Buyer intake summary | One row per field of a buyer's intake form, plus staff by year with one column per year |

Then the counting definitions, the smallest set of next inputs that would improve the numbers, and an appendix with the broker's **totals only, by repo and by system** view (headline totals including years of operation, communications, files, one row per repo). Every category has a status, every figure a label, unknown is never 0, and there are no money figures.

Those four sibling skills are all a studio run needs. If you were told to install master-valuate: it isn't needed for a studio run. Skip it; the bundle is the deliverable.

### Quick and full mode

| | Quick mode | Full mode |
|---|---|---|
| When | A first buyer conversation; the information comes from the studio's answers and the staff sheet | You have authorised access to the studio's systems and want a real audit |
| Runs | `init`, the staff sheet, connectors check and category statuses, `check`, `manifest`, `bundle` | All of quick mode, plus measure-disk on every machine and drive, measure-code on each repo, measure-data on each export and measure-art on content, all in full mode |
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

1. `studio-out/studio-bundle-<date>.zip` from `studio.py bundle`. It holds `studio-data-assessment.md` (the manifest, blocks A to H; counts only), plus the reports, `measure.json` files, the hashed commit and own-file id lists (`commits.sha256.txt`, `own_files.sha256.txt`), `staff.json`, `tools.json`, `categories.json`, `connectors.json`, `systems.json`, `traceable.json` and the research notes, and the command prints every file in it. It never includes `.state/` folders (the salts stay there) or raw data, and it refuses to write the zip if a file contains an email address or an absolute path.
2. The filled staff sheet (`staff-by-year.xlsx`, or the CSV files).

## Privacy

- Read-only. No network calls from `studio.py`; the sibling skills follow their own privacy rules (counts only, people hashed).
- No names: the staff sheet asks for counts, and `sheet` refuses emails and warns about anything that looks like a person's name.
- Projects get neutral labels ("Game A"); repos get neutral labels ("repo-a").
- Commit and file ids are salted, truncated hashes. The two salts (`.state/commit-salt`, `.state/link-salt`) are random, made by `init`, and never leave the studio's machine, so the id lists cannot be turned back into commits, files or ticket keys, or matched to another studio's lists. They are safe to send.
- No secrets: API keys live only in `secrets.local.env` on the studio's machine (gitignored). `sheet` refuses a sheet with anything that looks like a key, token or password and writes nothing; `bundle` never includes `secrets.local.env` or any `.env` file and refuses to zip a file that looks like it holds a secret. Paths from the Tools tab stay in `.state/`, which is never bundled.

## Test

```bash
bash tests/selftest.sh                     # PY=/usr/bin/python3 bash tests/selftest.sh for another interpreter
```

It checks SKILL.md's frontmatter, that its first 28,193 bytes (the broker's text) still hash to the original, and the orchestration section; that the Blueprint counter matches the SKILL.md appendix and runs (a TOTAL line on an empty folder, an LFS-pointer `.uasset` reported as `lfs pointer`); `init` (including `systems.json`, `traceable.json` and the salts); `sheet` on the synthetic filled sheet (xlsx and CSV must parse identically), on the blank template and on a sheet without the two average columns; the Tools tab (tools.json, "Not sure" list, local paths kept out of it); that broken sheets are refused (an email, splits above unique people, group averages that do not add up, 0 under Unknown, numbers without a label, an estimate without a method, a key or token in any cell); that `check` passes on the example with every "Before finishing" check passing, and reports every kind of gap and each failing check on a broken one; that `manifest` writes blocks A to H with the broker's columns and the expected figures for the example (and that the committed example is current), reads every sibling's shape, merges people across repos, counts distinct commits and own lines across two synthetic repos that share history, labels lists made with different salts, and, when a measure-code clone sits next to this repository, counts a real fork run through measure-code once; that no link to a skill outside the run and no money wording remains; and that `bundle` includes the right files (the manifest and the id lists), leaves out `.state/`, raw data and `secrets.local.env`, and refuses leaks and secrets.

To rebuild the templates after changing the columns (maintainers only, needs openpyxl and a clone of [measure-data](https://github.com/october-dev/measure-data) next to this repository for the Tools tab, or `--tools-json <path to measure-data/docs/tools.json>`): `python3 scripts/build_templates.py`.

See [`examples/`](examples/) for a fully synthetic studio, Mossbell Studios, with every block of the manifest filled in.

## License

MIT for everything October added (scripts, templates, tests, examples, docs and the "October orchestration (added)" section of SKILL.md). The original text of SKILL.md above that section is used with its author's permission; see [LICENSE](LICENSE).
