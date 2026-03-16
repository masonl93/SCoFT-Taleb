# Chapter 5.1 Demo: Scalability and Power Laws

This note uses real data only. For each dataset, it centers the series, takes absolute deviations, and compares:

- the empirical CCDF on log-log axes
- the empirical scaling ratio `P(X > 2k) / P(X > k)` across upper-tail thresholds

A more scalable tail should keep that ratio from collapsing too quickly as `k` rises.
The scaling-ratio panel filters out thresholds with too few exceedances so the far-right edge is not dominated by finite-sample zeros.

![Chapter 5.1 empirical scalability](reference/ch51_scalability.svg)

## Human heights

- Source: `data/SOCR-HeightWeight.csv`
- Column: `Height(Inches)`
- Transform: `identity`
- Sample size: `25000`
- Median empirical scaling ratio: `0.0208`
- Latest empirical scaling ratio: `0.0008`

## S&P 500 monthly log returns

- Source: `data/spx_monthly.csv`
- Column: `SP500`
- Transform: `log-return`
- Sample size: `1832`
- Median empirical scaling ratio: `0.1739`
- Latest empirical scaling ratio: `0.1739`

## Danish fire losses

- Source: `data/Danish_Fire.csv`
- Column: `x`
- Transform: `identity`
- Sample size: `2167`
- Median empirical scaling ratio: `0.4081`
- Latest empirical scaling ratio: `0.4771`

## Read

- Thin-tail data should curve downward more aggressively on the log-log CCDF and show a scaling ratio that decays quickly.
- More scalable tails should look straighter on the log-log CCDF and keep the scaling ratio from collapsing as fast.
- This is a first empirical Chapter 5.1 lens, not a formal tail-exponent estimator.

## Reproduce

```bash
PYTHONPATH=src venv/bin/python -m scoft.cli ch51-demo \
  --chart-output reference/ch51_scalability.svg \
  --markdown-output posts/ch51_demo.md
```
