# Studio data assessment: runbook

Resume from this file on later runs. Newest version first.

## Versions

| Version | Date | What changed |
|---|---|---|
| v1 | 2026-11-27 15:43 PST (UTC-0800) | Workspace created by `studio.py init`. |

## Workstreams

| File | Workstream | Status |
|---|---|---|
| `research/01-workforce.md` | Workforce | not started |
| `research/02-code.md` | Source control & code | not started |
| `research/03-production.md` | Tracking, design & production | not started |
| `research/04-pipeline.md` | Builds, crashes, telemetry, QA | not started |
| `research/05-content.md` | Art, audio & content | not started |
| `research/06-comms-business.md` | Communication & business | not started |

## Steps (from SKILL.md, October orchestration)

- [ ] Staff sheet received and parsed (`studio.py sheet`)
- [ ] measure-disk on every machine and drive
- [ ] measure-code on each repo
- [ ] measure-data on each export and connector
- [ ] measure-art on art, audio and engine content
- [ ] Connectors check done (`connectors.json`)
- [ ] Every category has a status (`categories.json`)
- [ ] Systems measured by hand recorded (`systems.json`) and traceable work counted (`traceable.json`)
- [ ] `studio.py check` passes (including the "Before finishing" checks)
- [ ] `studio.py manifest` written (`studio-data-assessment.md`)
- [ ] `studio.py bundle` made

## Next inputs that would improve the numbers

`studio.py manifest` lists them at the end of `studio-data-assessment.md` (the final report).
