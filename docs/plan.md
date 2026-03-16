# Plan

## Status

This is the active working plan for SCoFT Lab.

`AGENTS.md` defines the stable project structure.
This file tracks what we are doing next and why.

Foundation work now completed:

- old notebooks are preserved in `legacy/`
- the fresh working directories exist
- the first PDF helper lives at `src/scoft/pdf_helper.py`
- the repo has a minimal `scoft inspect` command and a basic test

## Current Project Shape

Working product:

- `scoft inspect` first
- chapter-driven learning in parallel
- public explainers only after we have real outputs worth showing

## Near-Term Goal

Ship a small but useful first version of `scoft inspect` that can take a numeric dataset and surface signs of fragile thin-tail assumptions.

Initial output should likely include:

- row count and missingness
- numeric column selection
- summary statistics
- histogram
- CCDF / survival view
- log-log tail plot
- Hill estimator sweep over a range of `k`
- basic concentration diagnostics
- warning text for unstable-tail situations

## Reading And Build Order

Use the book in two tracks.

### Track A: Build The First CLI

1. Chapter 3: non-technical overview
2. Chapter 4: univariate fat tails, finite moments
3. Chapter 5: subexponentials and power laws
4. Chapter 8: how much data do you need?
5. Chapter 9: extreme values and hidden tails
6. Chapter 10: diagnosing the SP500

Reason:

- this track supports the first diagnostic command directly
- it moves from intuition to estimation limits to applied diagnosis

### Track B: Extend Into Concentration

1. Chapter 15: Gini estimation under infinite variance
2. Chapter 16: biases of quantile contribution

Reason:

- this is the right place for top-share and concentration features
- it should come after the base inspect workflow is usable

## Build Phases

### Phase 0: Clean Foundation

- keep old material in `legacy/`
- create the fresh repo skeleton
- add a small PDF helper script for chapter extraction
- choose packaging and plotting libraries

Current result:

- `src/`, `tests/`, `notebooks/chapters/`, `posts/`, and `reference/` now exist
- the PDF helper can print outline entries and extract text by title or page range

### Phase 1: First Utility

- implement `scoft inspect`
- run it on at least one sample dataset
- write enough tests to keep the command stable

Current result:

- `scoft inspect` summarizes CSV numeric columns today
- the sample `Danish_Fire.csv` runs end to end
- one basic unit test now covers the command's report builder

### Phase 2: First Learning Loop

- create the first clean chapter notebook
- tie one notebook insight back to the CLI
- capture one public-facing figure or result

### Phase 3: Extensions

- add concentration diagnostics
- consider `scoft compare`
- consider `scoft stress`

## Chapter Notebook Template

Each chapter notebook should try to include:

1. Core claim
2. Vocabulary map
3. Minimal math
4. One reproduced figure or simulation
5. One misuse warning
6. One hook into the toolkit

## Open Decisions

- package manager and project layout
- plotting stack for CLI outputs
- whether plots are saved by default or only on request
- what sample dataset should serve as the first end-to-end demo

## PDF Helper

Current usage:

```bash
PYTHONPATH=src venv/bin/python -m scoft.pdf_helper outline scoft.pdf --max-level 2
PYTHONPATH=src venv/bin/python -m scoft.pdf_helper outline scoft.pdf --contains "diagnosing"
PYTHONPATH=src venv/bin/python -m scoft.pdf_helper extract scoft.pdf --title "10 \"It is what it is\": Diagnosing the SP500" --range-only
PYTHONPATH=src venv/bin/python -m scoft.pdf_helper extract scoft.pdf --title "9 Extreme Values and Hidden Tails" --output reference/ch09.txt
```

## Immediate Next Steps

1. Expand `scoft inspect` beyond summary stats into plots and tail-specific diagnostics
2. Decide whether plot outputs should be terminal-only summaries, saved files, or both
3. Create the first clean notebook tied to chapters 3 to 5 and the current inspect command
4. Add tests around column selection, missing values, and warning behavior
