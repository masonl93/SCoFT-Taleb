# AGENTS.md

## Purpose

This repo is a project workspace built from *The Statistical Consequences of Fat Tails*.

It is not a passive notes repository. The goal is to turn the book into a practical body of work with three outputs:

1. A CLI toolkit for tail diagnostics and model-fragility checks
2. Chapter notebooks that compress concepts into reproducible understanding
3. Public explainers that turn the work into clear external artifacts

## Document Roles

`AGENTS.md` is the stable, high-level project contract.

Use it for:

- project direction
- repo structure
- workflow standards
- what belongs in this repo and what does not

`docs/plan.md` is the evolving working plan.

Use it for:

- chapter order
- implementation phases
- current priorities
- open questions
- next actions

## Working Thesis

The strongest version of this project is:

**SCoFT Lab: a fat-tail diagnostics toolkit built while reading Taleb chapter by chapter.**

The core question behind the project is:

> "Given a real dataset, what breaks if I assume thin tails, stable moments, or benign aggregation?"

## Core Outputs

### 1. CLI Toolkit

The CLI is the main utility layer.

Initial command family:

- `scoft inspect`
- `scoft compare`
- `scoft stress`

V1 should stay narrow and useful. Start with `scoft inspect`.

### 2. Chapter Notebooks

Notebooks exist to produce understanding that can be reused in code and writing.

They should be selective, not exhaustive. A chapter notebook is worth keeping only if it produces a reusable simulation, diagnostic, figure, or implementation idea.

### 3. Public Explainers

Posts, screenshots, and short writeups should be downstream of real work in the toolkit and notebooks, not written as standalone summaries.

## Repo Structure

Current working layout:

```text
docs/
legacy/
data/
src/
  scoft/
tests/
notebooks/
  chapters/
posts/
reference/
```

Structure rules:

- `legacy/` holds old notebooks and exploratory material we do not want mixed into the new build
- `docs/` holds planning and supporting project documents
- `data/` holds small committed datasets and references that support examples
- `src/` holds the package and CLI implementation
- `tests/` holds automated checks for reusable code
- `notebooks/` holds fresh, intentional chapter notebooks
- `posts/` holds public-facing artifacts and drafts
- `reference/` can hold helper material derived from the book if needed

## PDF Workflow

The local book PDF is readable programmatically and should be treated as a first-class source.

In this repo:

- prefer `venv/bin/python` when using local PDF tooling
- prefer module execution with `PYTHONPATH=src venv/bin/python -m ...` for package code
- use the PDF to extract chapter text, page ranges, and outlines
- keep internal PDF automation in reusable code under `src/`
- avoid manual copy-paste workflows when simple scripts can make reading reproducible

## Workflow Standard

Each meaningful addition should strengthen at least one of these:

- practical diagnosis of tail risk, concentration, or instability
- reproducible understanding of a chapter concept
- a public artifact that demonstrates clear judgment and implementation quality

If an addition does not do one of those, it is probably drift.

## What Not To Do

Do not treat the repo as a notebook graveyard.

Do not try to summarize the whole book before building anything.

Do not build polished UI before the CLI and analysis workflow are useful.

Do not present tail diagnostics as more precise than they are. The project should expose instability, not conceal it.
