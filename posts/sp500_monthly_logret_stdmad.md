# `scoft inspect` Report: SP500 [log-return]

This report uses the Chapter 4 intuition from *Statistical Consequences of Fat Tails*: compare standard deviation to mean absolute deviation and track when the ratio rises above the Gaussian reference point.

## Dataset

- Source: `data/spx_monthly.csv`
- Column: `SP500`
- Transform: `log-return`

## Summary

- Rows: `1832`
- Numeric values: `1832`
- Missing values: `0`
- Non-numeric values: `0`
- Min / Median / Mean / Max: `-0.307528` / `0.00662779` / `0.00377985` / `0.407459`
- P95 / P99: `0.057638` / `0.0862586`
- STD / Mean Absolute Deviation: `1.4321`
- Gaussian baseline: `1.2533`
- Top 1 share: `0.0137`
- Warnings: `max is very large relative to median; upper tail is far from the center; std/mad ratio is above the Gaussian baseline`

## Interpretation

- `STD / MAD = 1.4321` is only modestly above the Gaussian baseline `1.2533`, so the tail signal is present but not extreme at this sampling frequency.
- The rolling window signal is regime-dependent: `0.6900` of windows are above the Gaussian reference level, so the departure from thin-tail behavior is frequent but not constant.
- The rolling ratio is unstable across time, ranging from `1.1045` to `1.8871`. That makes the dispersion geometry itself regime-sensitive.
- When the series drops below the Gaussian baseline, those under-baseline regimes last between `1` and `49` windows, with an average length of `8.70`.
- The upper tail is far from the center of the sample, so tail observations are exerting more influence on dispersion than a central summary would suggest.
- Automated warning flags: `max is very large relative to median; upper tail is far from the center; std/mad ratio is above the Gaussian baseline`.
- This metric is a diagnostic, not a tail-exponent estimator. It is useful because it is simple, robust to explain, and fast to compare across datasets and rolling windows.

## Rolling STD / MAD

- Window: `36`
- Points: `1797`
- Latest: `1.3117`
- Min / Median / Max: `1.1045` / `1.2885` / `1.8871`
- Share above Gaussian baseline: `0.6900`
- Under-baseline regime lengths: `min=1` / `avg=8.70` / `max=49`

## Reproduce

```bash
PYTHONPATH=src venv/bin/python -m scoft.cli inspect \
  data/spx_monthly.csv \
  --column SP500 \
  --transform log-return \
  --rolling-window 36 \
  --rolling-output reference/sp500_monthly_logret_stdmad.csv \
  --chart-output reference/sp500_monthly_logret_stdmad.svg \
  --markdown-output posts/sp500_monthly_logret_stdmad.md
```

## Artifacts

- Rolling CSV: `reference/sp500_monthly_logret_stdmad.csv`
- Rolling chart: `reference/sp500_monthly_logret_stdmad.svg`

![Rolling STD / MAD](reference/sp500_monthly_logret_stdmad.svg)
