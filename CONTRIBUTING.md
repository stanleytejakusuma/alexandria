# Contributing to Alexandria

Thanks for your interest. This is a pre-alpha project: the design is stable,
the implementation is young, and honest issues beat polite silence.

## Local setup

```bash
uv sync                                  # creates .venv, installs deps
.venv/bin/python -m pytest tests/ -q     # run the full suite
```

Always use `.venv/bin/python` — never system python. The full suite must be
invoked as `python -m pytest` (not bare `pytest`) so `import tests.X` resolves.

Before committing, run the leak scanner:

```bash
.venv/bin/python scripts/precommit-scan.py --all
```

## Repo layout

| Path | What it is |
|---|---|
| `src/alexandria/` | The engine: `index/`, `retrieval/`, `synthesis/`, `eval/`, `connectors/`, plus the CLI (`cli.py`) |
| `tests/` | Offline test suite (synthetic fixtures only — never real corpus content) |
| `docs/` | Current documentation: architecture, quickstart, threat model, HTTP API |
| `docs/archive/v1/` | Archived v1 development records (work orders, eval reports, decision docs) — history, not current docs |
| `demo-corpus/` | Small demo corpus for end-to-end runs on a fresh clone |
| `extensions/` | Harness extensions (e.g. the Pi adapter) |
| `scripts/` | Tooling: pre-commit leak scan, calibration, evaluation helpers |

## v1 vs. v2

`main` is the **v1 Python engine**: hybrid search, cited synthesis, demo
corpus, and the erasure core. It is in maintenance mode — bug fixes and small
improvements are welcome.

The next major direction is a **v2 Rust rewrite** (standalone single binary,
simple vaults, deterministic invalidation, cryptographic erasure, typed recall
states, modular harness adapters). Large new features may land in v2 instead
of v1 — open an issue first so effort isn't wasted.

## Ground rules

- Tests before implementation; the suite must be green at every commit.
- All LLM/retrieval calls in tests must be offline (see the existing
  `ScriptedClient` / `FakeEngine` patterns in `tests/`).
- Never pass `--enrich` to `index` — it measurably hurts retrieval quality
  (see `docs/archive/v1/DECISION-enrichment-2026-08-11.md`).
- No private corpus content, machine-local paths, or hostnames in commits —
  the leak scanner blocks them.

## Security

Report vulnerabilities per [`SECURITY.md`](SECURITY.md), not in public issues.