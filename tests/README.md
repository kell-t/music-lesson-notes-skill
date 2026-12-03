# tests/ — executable contract for the pack's specs

Every functional test is tagged with the verbatim requirement/scenario
titles from `openspec/` (living specs use source key `spec:<capability>`);
`test_spec_traceability.py` fails in BOTH directions when a scenario changes
without amending tests, or a test claims a vanished scenario. This is the
regression gate for the pipeline contracts (see `openspec/config.yaml`
testing section for the full procedures).

## Setup
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r tests/requirements.txt
```

## Running
Run the whole suite, never the meta file alone (the traceability registry is
built while other modules are collected):
```bash
pytest -m "not network"   # offline tier: contracts, rendering, placement
pytest                    # full tier: adds real ASR model passes (downloads)
```
Model cache for the full tier honors `HF_HOME` (point it at the skill
`.cache` to reuse downloads).

## Conventions
- New scenario in a spec -> meta test fails with its exact title -> add an
  `@spec_case("spec:<cap>", "<Requirement title>", "<Scenario title>")` test
  (copy-paste titles from the spec file).
- Renamed/removed scenario -> stale-claim meta test names the orphaned test.
- Helper-only tests carry `@aux("reason")` and don't count as coverage.
- While a change proposal is open, its delta specs under
  `openspec/changes/<id>/specs/` are claimed by change-dir key; flip tests to
  `spec:<cap>` as a post-archive task.
- `test_media_recovery.py` needs `zip`/`unzip` binaries (present on GitHub
  runners); it skips cleanly when absent.
