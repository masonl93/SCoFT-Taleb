# Section 4.3 Empirical Demo: Contribution by Quantile

This note uses real data only. For each dataset, it centers the series, sorts observations by absolute deviation from the mean, and asks:

> How much of the total L^p mass comes from the top x% of observations?

If the curve sits near the diagonal, contribution is diffuse. If it bends sharply upward, the largest observations dominate the geometry.

![Contribution by quantile](reference/ch43_contribution_curves.svg)

## Human heights

- Source: `data/SOCR-HeightWeight.csv`
- Column: `Height(Inches)`
- Transform: `identity`
- Sample size: `25000`
- Center used for deviations: mean `67.9931`
- `p=1` top 1% / 5% / 10% contribution: `0.0359` / `0.1456` / `0.2578`
- `p=2` top 1% / 5% / 10% contribution: `0.0829` / `0.2757` / `0.4365`
- `p=3` top 1% / 5% / 10% contribution: `0.1523` / `0.4210` / `0.6030`

## S&P 500 monthly log returns

- Source: `data/spx_monthly.csv`
- Column: `SP500`
- Transform: `log-return`
- Sample size: `1832`
- Center used for deviations: mean `0.00377985`
- `p=1` top 1% / 5% / 10% contribution: `0.0726` / `0.2077` / `0.3219`
- `p=2` top 1% / 5% / 10% contribution: `0.2772` / `0.5074` / `0.6348`
- `p=3` top 1% / 5% / 10% contribution: `0.6055` / `0.8094` / `0.8815`

## Danish fire losses

- Source: `data/Danish_Fire.csv`
- Column: `x`
- Transform: `identity`
- Sample size: `2167`
- Center used for deviations: mean `3.38509`
- `p=1` top 1% / 5% / 10% contribution: `0.2127` / `0.3951` / `0.4633`
- `p=2` top 1% / 5% / 10% contribution: `0.8647` / `0.9544` / `0.9642`
- `p=3` top 1% / 5% / 10% contribution: `0.9909` / `0.9993` / `0.9996`

## Read

- Thin-tail data should stay closer to the diagonal, especially for `p=1` and `p=2`.
- Fat-tail data should bow upward quickly, and the effect should strengthen as `p` rises.
- This is a more practical Section 4.3 lens than a purely theoretical crossover picture because it shows where contribution concentration actually appears in the data.

## Reproduce

```bash
PYTHONPATH=src venv/bin/python -m scoft.cli ch43-contrib \
  --chart-output reference/ch43_contribution_curves.svg \
  --markdown-output posts/ch43_contribution_demo.md
```
