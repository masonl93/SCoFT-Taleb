# Chapter 4 Ratio Comparison

This note compares the Chapter 4 `STD / mean absolute deviation` diagnostic across three very different datasets.

The Gaussian reference level is:

- `sqrt(pi / 2) ~= 1.2533`

## Datasets

### Human Heights

- Source: `data/SOCR-HeightWeight.csv`
- Column: `Height(Inches)`
- Transform: `identity`
- `STD / MAD = 1.2528`
- Read: almost exactly Gaussian baseline

Reference report:

- [heights_stdmad.md](/home/mlevy/Workspace/SCoFT-Taleb/posts/heights_stdmad.md)

### S&P 500 Monthly Log Returns

- Source: `data/spx_monthly.csv`
- Column: `SP500`
- Transform: `log-return`
- `STD / MAD = 1.4321`
- Rolling 36-month share above baseline: `0.6900`
- Under-baseline regime lengths: `min=1`, `avg=8.70`, `max=49`
- Read: fatter-tailed than Gaussian intuition, but not extreme at monthly frequency

Reference report:

- [sp500_monthly_logret_stdmad.md](/home/mlevy/Workspace/SCoFT-Taleb/posts/sp500_monthly_logret_stdmad.md)

### Danish Fire Losses

- Source: `data/Danish_Fire.csv`
- Column: `x`
- Transform: `identity`
- `STD / MAD = 3.2283`
- Read: strongly tail-dominated relative to the Gaussian benchmark

Reference report:

- [danish_fire_stdmad.md](/home/mlevy/Workspace/SCoFT-Taleb/posts/danish_fire_stdmad.md)

## Takeaway

As a first Chapter 4 diagnostic, the ratio already separates:

- a thin-tail benchmark: human heights
- a market series with visible but moderate tail effects at monthly sampling: S&P 500 log returns
- a strongly tail-dominated loss dataset: Danish fire losses

That makes it useful as an entry diagnostic, but not sufficient as a full tail analysis. It tells us that the geometry of dispersion is changing, not why or exactly where the tail starts to dominate.

## Why This Matters For The Next Tool

This is why Section `4.3` looks like the right next move.

The next useful question is not just:

> "Is dispersion becoming tail-sensitive?"

It is:

> "Where does the center stop being representative, and where do the shoulders and tails begin to dominate?"
