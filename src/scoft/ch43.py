"""Section 4.3 demo utilities: body, shoulders, and tails."""

from __future__ import annotations

import html
import math
from dataclasses import dataclass
from pathlib import Path

from scoft.inspect import load_numeric_column


@dataclass(frozen=True)
class GaussianCrossovers:
    inner: float
    outer: float


@dataclass(frozen=True)
class RegionShares:
    peak: float
    shoulder: float
    tail: float


@dataclass(frozen=True)
class DatasetComparison:
    label: str
    source: Path
    column: str
    sample_size: int
    mean: float
    std_dev: float
    observed: RegionShares
    gaussian: RegionShares


def gaussian_crossovers(sigma: float = 1.0) -> GaussianCrossovers:
    inner = math.sqrt((5.0 - math.sqrt(17.0)) / 2.0) * sigma
    outer = math.sqrt((5.0 + math.sqrt(17.0)) / 2.0) * sigma
    return GaussianCrossovers(inner=inner, outer=outer)


def normal_pdf(x: float, sigma: float = 1.0) -> float:
    return math.exp(-(x * x) / (2.0 * sigma * sigma)) / (math.sqrt(2.0 * math.pi) * sigma)


def stochasticized_normal_pdf(x: float, sigma: float = 1.0, delta: float = 0.35) -> float:
    if delta <= 0 or delta >= sigma:
        raise ValueError("delta must be positive and smaller than sigma.")
    return 0.5 * normal_pdf(x, sigma - delta) + 0.5 * normal_pdf(x, sigma + delta)


def standard_normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def gaussian_region_shares(crossovers: GaussianCrossovers) -> RegionShares:
    peak = standard_normal_cdf(crossovers.inner) - standard_normal_cdf(-crossovers.inner)
    shoulder = (
        standard_normal_cdf(crossovers.outer)
        - standard_normal_cdf(crossovers.inner)
        + standard_normal_cdf(-crossovers.inner)
        - standard_normal_cdf(-crossovers.outer)
    )
    tail = 1.0 - peak - shoulder
    return RegionShares(peak=peak, shoulder=shoulder, tail=tail)


def observed_region_shares(values: list[float], crossovers: GaussianCrossovers) -> tuple[float, float, RegionShares]:
    mean_value = sum(values) / len(values)
    variance = sum((value - mean_value) ** 2 for value in values) / len(values)
    std_dev = math.sqrt(variance)
    if std_dev == 0:
        raise ValueError("Cannot compute region shares for a constant series.")

    peak_count = 0
    shoulder_count = 0
    tail_count = 0
    for value in values:
        z_score = (value - mean_value) / std_dev
        abs_z = abs(z_score)
        if abs_z < crossovers.inner:
            peak_count += 1
        elif abs_z < crossovers.outer:
            shoulder_count += 1
        else:
            tail_count += 1

    total = len(values)
    observed = RegionShares(
        peak=peak_count / total,
        shoulder=shoulder_count / total,
        tail=tail_count / total,
    )
    return mean_value, std_dev, observed


def parse_compare_spec(spec: str) -> tuple[Path, str, str]:
    parts = spec.split(":")
    if len(parts) == 2:
        path_str, column = parts
        path = Path(path_str)
        label = f"{path.stem}:{column}"
        return path, column, label
    if len(parts) == 3:
        path_str, column, label = parts
        return Path(path_str), column, label
    raise ValueError("compare spec must be path:column or path:column:label")


def build_dataset_comparison(spec: str, crossovers: GaussianCrossovers) -> DatasetComparison:
    path, column, label = parse_compare_spec(spec)
    stats = load_numeric_column(path, column)
    values = stats.values
    if not values:
        raise ValueError(f"No numeric data found for comparison spec {spec!r}.")
    mean_value, std_dev, observed = observed_region_shares(values, crossovers)
    gaussian = gaussian_region_shares(crossovers)
    return DatasetComparison(
        label=label,
        source=path,
        column=column,
        sample_size=len(values),
        mean=mean_value,
        std_dev=std_dev,
        observed=observed,
        gaussian=gaussian,
    )


def write_gaussian_crossover_svg(
    output_path: Path,
    *,
    sigma: float = 1.0,
    delta: float = 0.35,
) -> None:
    crossovers = gaussian_crossovers(sigma)
    width = 1200
    height = 520
    left = 80
    right = 30
    top = 55
    bottom = 55
    plot_width = width - left - right
    plot_height = height - top - bottom

    x_min = -5.0 * sigma
    x_max = 5.0 * sigma
    xs = [x_min + (x_max - x_min) * i / 500.0 for i in range(501)]
    base_vals = [normal_pdf(x, sigma) for x in xs]
    mixed_vals = [stochasticized_normal_pdf(x, sigma, delta) for x in xs]
    y_max = max(max(base_vals), max(mixed_vals))

    def x_pos(x_value: float) -> float:
        return left + ((x_value - x_min) / (x_max - x_min)) * plot_width

    def y_pos(y_value: float) -> float:
        return top + (1.0 - (y_value / y_max)) * plot_height

    def polyline(values: list[float]) -> str:
        return " ".join(
            f"{x_pos(x_value):.2f},{y_pos(y_value):.2f}" for x_value, y_value in zip(xs, values)
        )

    regions = [
        (-crossovers.inner, crossovers.inner, "#d9f2e6", "peak"),
        (-crossovers.outer, -crossovers.inner, "#fef0c7", "left shoulder"),
        (crossovers.inner, crossovers.outer, "#fef0c7", "right shoulder"),
        (x_min, -crossovers.outer, "#fee2e2", "left tail"),
        (crossovers.outer, x_max, "#fee2e2", "right tail"),
    ]
    region_rects = []
    for start, end, fill, _label in regions:
        x1 = x_pos(start)
        x2 = x_pos(end)
        region_rects.append(
            f'<rect x="{x1:.2f}" y="{top}" width="{x2 - x1:.2f}" height="{plot_height}" fill="{fill}" opacity="0.5" />'
        )

    crossover_lines = []
    for value, label in [
        (-crossovers.outer, "-a4"),
        (-crossovers.inner, "-a3"),
        (crossovers.inner, "a3"),
        (crossovers.outer, "a4"),
    ]:
        xpos = x_pos(value)
        crossover_lines.append(
            f'<line x1="{xpos:.2f}" y1="{top}" x2="{xpos:.2f}" y2="{height - bottom}" stroke="#7c3aed" stroke-width="1.5" stroke-dasharray="6 4" />'
        )
        crossover_lines.append(
            f'<text x="{xpos + 4:.2f}" y="{top + 16}" font-family="monospace" font-size="12" fill="#7c3aed">{label}={value:.2f}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#fcfbf7" />
  <text x="{left}" y="28" font-family="Georgia, serif" font-size="24" fill="#1f2933">Section 4.3: body, shoulders, and tails</text>
  <text x="{left}" y="46" font-family="monospace" font-size="12" fill="#52606d">Gaussian density vs stochasticized scale mixture; vertical lines mark crossover boundaries.</text>
  {''.join(region_rects)}
  <line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" stroke="#9aa5b1" stroke-width="1" />
  <line x1="{left}" y1="{height - bottom}" x2="{width - right}" y2="{height - bottom}" stroke="#9aa5b1" stroke-width="1" />
  {''.join(crossover_lines)}
  <polyline fill="none" stroke="#334155" stroke-width="2" points="{polyline(base_vals)}" />
  <polyline fill="none" stroke="#0f766e" stroke-width="2.5" points="{polyline(mixed_vals)}" />
  <text x="{left}" y="{height - 20}" font-family="monospace" font-size="12" fill="#334155">baseline Gaussian</text>
  <line x1="{left + 125}" y1="{height - 24}" x2="{left + 160}" y2="{height - 24}" stroke="#334155" stroke-width="2" />
  <text x="{left + 180}" y="{height - 20}" font-family="monospace" font-size="12" fill="#0f766e">stochasticized scale mixture</text>
  <line x1="{left + 410}" y1="{height - 24}" x2="{left + 445}" y2="{height - 24}" stroke="#0f766e" stroke-width="2.5" />
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def write_ch43_markdown(
    output_path: Path,
    *,
    chart_path: Path,
    comparisons: list[DatasetComparison],
    sigma: float = 1.0,
    delta: float = 0.35,
) -> None:
    crossovers = gaussian_crossovers(sigma)
    gaussian = gaussian_region_shares(crossovers)
    lines = [
        "# Section 4.3 Demo: The Body, The Shoulders, and The Tails",
        "",
        "This note reproduces the Section 4.3 intuition: perturb the Gaussian scale parameter and inspect where probability mass moves.",
        "",
        "## Theoretical Setup",
        "",
        f"- Baseline distribution: Gaussian with `sigma={sigma}`",
        f"- Stochasticized scale mixture: `0.5 * N(0, {sigma - delta:.2f}) + 0.5 * N(0, {sigma + delta:.2f})`",
        f"- Inner crossover: `±{crossovers.inner:.2f} sigma`",
        f"- Outer crossover: `±{crossovers.outer:.2f} sigma`",
        "",
        "Interpretation:",
        "",
        "- The inner region is the peak/body.",
        "- The intermediate regions are the shoulders, where density is lost under scale uncertainty.",
        "- The outer regions are the tails, where density is gained under scale uncertainty.",
        "",
        f"![Section 4.3 crossover demo]({chart_path.as_posix()})",
        "",
        "## Gaussian Region Shares",
        "",
        f"- Peak: `{gaussian.peak:.4f}`",
        f"- Shoulders: `{gaussian.shoulder:.4f}`",
        f"- Tails: `{gaussian.tail:.4f}`",
    ]

    if comparisons:
        lines.extend(["", "## Empirical Comparisons", ""])
        lines.extend(
            [
                "Caveat:",
                "",
                "- These empirical shares are computed after standardizing by each dataset's sample standard deviation.",
                "- For fat-tailed datasets, `STD` itself can be inflated by extremes, which can make tail regions look smaller than intuition suggests.",
                "- So this comparison is useful as a first lens, but it should not be treated as the final empirical test for Section 4.3.",
                "",
            ]
        )
        for comparison in comparisons:
            tail_ratio = (
                comparison.observed.tail / comparison.gaussian.tail
                if comparison.gaussian.tail > 0
                else math.nan
            )
            lines.extend(
                [
                    f"### {comparison.label}",
                    "",
                    f"- Source: `{comparison.source}`",
                    f"- Column: `{comparison.column}`",
                    f"- Sample size: `{comparison.sample_size}`",
                    f"- Mean / STD: `{comparison.mean:.6g}` / `{comparison.std_dev:.6g}`",
                    f"- Observed peak / shoulder / tail shares: `{comparison.observed.peak:.4f}` / `{comparison.observed.shoulder:.4f}` / `{comparison.observed.tail:.4f}`",
                    f"- Gaussian benchmark shares: `{comparison.gaussian.peak:.4f}` / `{comparison.gaussian.shoulder:.4f}` / `{comparison.gaussian.tail:.4f}`",
                    f"- Tail share vs Gaussian benchmark: `{tail_ratio:.2f}x`",
                ]
            )
            if comparison.observed.tail > comparison.gaussian.tail:
                lines.append("- Read: this dataset puts more mass in the Section 4.3 tail region than a Gaussian benchmark would.")
            else:
                lines.append("- Read: this dataset does not show excess mass in the Section 4.3 tail region relative to a Gaussian benchmark.")
            lines.append("")

    lines.extend(
        [
            "## Reproduce",
            "",
            "```bash",
            "PYTHONPATH=src venv/bin/python -m scoft.cli ch43-demo \\",
            f"  --chart-output {chart_path} \\",
            f"  --markdown-output {output_path}",
            "```",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_ch43_demo(
    *,
    chart_output: Path,
    markdown_output: Path,
    compare_specs: list[str],
    sigma: float = 1.0,
    delta: float = 0.35,
) -> str:
    write_gaussian_crossover_svg(chart_output, sigma=sigma, delta=delta)
    crossovers = gaussian_crossovers(sigma)
    comparisons = [build_dataset_comparison(spec, crossovers) for spec in compare_specs]
    write_ch43_markdown(
        markdown_output,
        chart_path=chart_output,
        comparisons=comparisons,
        sigma=sigma,
        delta=delta,
    )

    lines = [
        "Section 4.3 demo generated.",
        f"  inner_crossover={crossovers.inner:.4f}",
        f"  outer_crossover={crossovers.outer:.4f}",
        f"  chart_output={chart_output}",
        f"  markdown_output={markdown_output}",
    ]
    for comparison in comparisons:
        lines.append(
            f"  compare={comparison.label} tail_share={comparison.observed.tail:.4f} "
            f"gaussian_tail={comparison.gaussian.tail:.4f}"
        )
    return "\n".join(lines)
