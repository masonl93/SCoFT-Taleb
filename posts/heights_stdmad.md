# `scoft inspect` Report: Height(Inches) [identity]

This report uses the Chapter 4 intuition from *Statistical Consequences of Fat Tails*: compare standard deviation to mean absolute deviation and track when the ratio rises above the Gaussian reference point.

## Dataset

- Source: `data/SOCR-HeightWeight.csv`
- Column: `Height(Inches)`
- Transform: `identity`

## Summary

- Rows: `25000`
- Numeric values: `25000`
- Missing values: `0`
- Non-numeric values: `0`
- Min / Median / Mean / Max: `60.2784` / `67.9957` / `67.9931` / `75.1528`
- P95 / P99: `71.1102` / `72.3722`
- STD / Mean Absolute Deviation: `1.2528`
- Gaussian baseline: `1.2533`
- Top 1 share: `0.0000`
- Warnings: `none`

## Interpretation

- `STD / MAD = 1.2528` is at or below the Gaussian baseline `1.2533`, so this sample does not show a strong chapter-4 warning from this metric alone.
- This metric is a diagnostic, not a tail-exponent estimator. It is useful because it is simple, robust to explain, and fast to compare across datasets and rolling windows.

## Reproduce

```bash
PYTHONPATH=src venv/bin/python -m scoft.cli inspect \
  data/SOCR-HeightWeight.csv \
  --column Height(Inches) \
  --transform identity \
  --markdown-output posts/heights_stdmad.md
```
