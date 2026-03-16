# Section 4.3 Demo: The Body, The Shoulders, and The Tails

This note reproduces the Section 4.3 intuition: perturb the Gaussian scale parameter and inspect where probability mass moves.

## Theoretical Setup

- Baseline distribution: Gaussian with `sigma=1.0`
- Stochasticized scale mixture: `0.5 * N(0, 0.65) + 0.5 * N(0, 1.35)`
- Inner crossover: `±0.66 sigma`
- Outer crossover: `±2.14 sigma`

Interpretation:

- The inner region is the peak/body.
- The intermediate regions are the shoulders, where density is lost under scale uncertainty.
- The outer regions are the tails, where density is gained under scale uncertainty.

![Section 4.3 crossover demo](reference/ch43_gaussian_crossovers.svg)

## Gaussian Region Shares

- Peak: `0.4921`
- Shoulders: `0.4752`
- Tails: `0.0327`

## Empirical Comparisons

Caveat:

- These empirical shares are computed after standardizing by each dataset's sample standard deviation.
- For fat-tailed datasets, `STD` itself can be inflated by extremes, which can make tail regions look smaller than intuition suggests.
- So this comparison is useful as a first lens, but it should not be treated as the final empirical test for Section 4.3.

### Danish fire losses

- Source: `data/Danish_Fire.csv`
- Column: `x`
- Sample size: `2167`
- Mean / STD: `3.38509` / `8.50549`
- Observed peak / shoulder / tail shares: `0.9460` / `0.0397` / `0.0143`
- Gaussian benchmark shares: `0.4921` / `0.4752` / `0.0327`
- Tail share vs Gaussian benchmark: `0.44x`
- Read: this dataset does not show excess mass in the Section 4.3 tail region relative to a Gaussian benchmark.

### Human heights

- Source: `data/SOCR-HeightWeight.csv`
- Column: `Height(Inches)`
- Sample size: `25000`
- Mean / STD: `67.9931` / `1.90164`
- Observed peak / shoulder / tail shares: `0.4916` / `0.4759` / `0.0325`
- Gaussian benchmark shares: `0.4921` / `0.4752` / `0.0327`
- Tail share vs Gaussian benchmark: `0.99x`
- Read: this dataset does not show excess mass in the Section 4.3 tail region relative to a Gaussian benchmark.

## Reproduce

```bash
PYTHONPATH=src venv/bin/python -m scoft.cli ch43-demo \
  --chart-output reference/ch43_gaussian_crossovers.svg \
  --markdown-output posts/ch43_demo.md
```
