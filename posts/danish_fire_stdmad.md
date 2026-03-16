# `scoft inspect` Report: x [identity]

This report uses the Chapter 4 intuition from *Statistical Consequences of Fat Tails*: compare standard deviation to mean absolute deviation and track when the ratio rises above the Gaussian reference point.

## Dataset

- Source: `data/Danish_Fire.csv`
- Column: `x`
- Transform: `identity`

## Summary

- Rows: `2167`
- Numeric values: `2167`
- Missing values: `0`
- Non-numeric values: `0`
- Min / Median / Mean / Max: `1` / `1.77815` / `3.38509` / `263.25`
- P95 / P99: `9.97265` / `26.0425`
- STD / Mean Absolute Deviation: `3.2283`
- Gaussian baseline: `1.2533`
- Top 1 share: `0.0359`
- Warnings: `max is very large relative to median; upper tail is far from the center; std/mad ratio is above the Gaussian baseline`

## Interpretation

- `STD / MAD = 3.2283` sits materially above the Gaussian baseline `1.2533`, which is consistent with thicker-tailed behavior than a thin-tail intuition would suggest.
- The upper tail is far from the center of the sample, so tail observations are exerting more influence on dispersion than a central summary would suggest.
- Automated warning flags: `max is very large relative to median; upper tail is far from the center; std/mad ratio is above the Gaussian baseline`.
- This metric is a diagnostic, not a tail-exponent estimator. It is useful because it is simple, robust to explain, and fast to compare across datasets and rolling windows.

## Reproduce

```bash
PYTHONPATH=src venv/bin/python -m scoft.cli inspect \
  data/Danish_Fire.csv \
  --column x \
  --transform identity \
  --markdown-output posts/danish_fire_stdmad.md
```
