# SCoFT Lab

SCoFT Lab is a practical toolkit and learning workspace built from Nassim Nicholas Taleb's *The Statistical Consequences of Fat Tails*.

The repo has three parallel outputs:

- a CLI toolkit for tail diagnostics and model-fragility checks
- chapter notebooks that turn the book into reproducible understanding
- public explainers derived from actual code and analysis

## Current Layout

```text
docs/
legacy/
data/
src/
tests/
notebooks/
posts/
reference/
```

## Current Status

The repo now has:

- archived legacy notebooks under `legacy/`
- a working PDF helper at `src/scoft/pdf_helper.py`
- a minimal `scoft inspect` command for CSV numeric summaries

## Quick Start

Use the repo virtual environment and run package modules through `PYTHONPATH=src`.

```bash
PYTHONPATH=src venv/bin/python -m scoft.pdf_helper outline scoft.pdf --max-level 2
PYTHONPATH=src venv/bin/python -m scoft.pdf_helper extract scoft.pdf --title "9 Extreme Values and Hidden Tails" --range-only
PYTHONPATH=src venv/bin/python -m scoft.cli inspect data/Danish_Fire.csv --column x
PYTHONPATH=src venv/bin/python -m unittest tests/test_inspect.py
```

## Planning Docs

- High-level structure: `AGENTS.md`
- Active working plan: `docs/plan.md`

## Notes

Some of the older exploratory code came from prior reading work and the Global Uncertainty Reading Group:
https://www.techincertoreadingclub.com/
