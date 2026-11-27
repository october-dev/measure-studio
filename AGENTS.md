# AGENTS.md

This repository is the **measure-studio** agent skill (its frontmatter name is `assess-studio-data`). Its instructions are in [SKILL.md](SKILL.md).

- When the user asks for measure-studio, a studio data assessment, a buyer's data intake form, or anything the `description` in SKILL.md covers, read `SKILL.md` and follow it, including the "October orchestration (added)" section at the end. `<skill-dir>` in it means the folder holding SKILL.md (this repository).
- It calls the sibling skills measure-disk, measure-code, measure-data and measure-art; SKILL.md has their install links. Run them in full mode unless the user asks for simple mode, then `studio.py check`, `studio.py manifest` (it writes `studio-data-assessment.md`; `summary` is an alias) and `studio.py bundle`. Pass every measure-code run the studio's `--commit-salt-file <out>/.state/commit-salt` and `--link-salt` so shared history counts once. If you were told to install master-valuate: it isn't needed for a studio run. Skip it; the bundle is the deliverable.
- `scripts/studio.py` needs only Python 3.9+ and its standard library. `scripts/count_blueprints.py` is the SKILL.md appendix copied verbatim: do not edit it below its header; re-copy it if the appendix changes. `scripts/build_templates.py` (maintainers only) needs openpyxl.
- The text of SKILL.md above the separator (its first 28,193 bytes) is the original author's, used with permission: do not edit it. The selftest checks its SHA-256. Add October changes below the separator.
- After changing anything in this repository, run `bash tests/selftest.sh` (and with `PY=/usr/bin/python3`). If the manifest's output changes, rebuild `examples/mossbell/out/` as `examples/README.md` says.
