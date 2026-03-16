"""Empirical Section 4.3 contribution-by-quantile diagnostics."""

from __future__ import annotations

import html
import math
import statistics
from dataclasses import dataclass
from pathlib import Path

from scoft.inspect import load_numeric_column, transform_series


MOMENT_POWERS = (1, 2, 3)
TOP_FRACTIONS = (0.01, 0.05, 0.10)


@dataclass(frozen=True)
class ContributionDataset:
    label: str
    source: Path
    column: str
    transform: str
    sample_size: int
    center: float
    top_shares: dict[int, dict[float, float]]
    curves: dict[int, list[tuple[float, float]]]


def parse_dataset_spec(spec: str) -> tuple[Path, str, str, str]:
    parts = spec.split(":")
    if len(parts) == 2:
        path_str, column = parts
        return Path(path_str), column, "identity", f"{Path(path_str).stem}:{column}"
    if len(parts) == 3:
        path_str, column, transform = parts
        return Path(path_str), column, transform, f"{Path(path_str).stem}:{column}[{transform}]"
    if len(parts) == 4:
        path_str, column, transform, label = parts
        return Path(path_str), column, transform, label
    raise ValueError("dataset spec must be path:column, path:column:transform, or path:column:transform:label")


def centered_absolute_deviations(values: list[float]) -> tuple[float, list[float]]:
    center = statistics.fmean(values)
    deviations = [abs(value - center) for value in values]
    return center, deviations


def cumulative_contribution_curve(deviations: list[float], power: int) -> tuple[list[tuple[float, float]], dict[float, float]]:
    weighted = sorted((deviation**power for deviation in deviations), reverse=True)
    total = sum(weighted)
    if total == 0:
        raise ValueError("Cannot compute contribution curve for constant data.")

    points = [(0.0, 0.0)]
    checkpoints = {fraction: 0.0 for fraction in TOP_FRACTIONS}
    running = 0.0
    n = len(weighted)
    checkpoint_indices = {max(1, math.ceil(fraction * n)): fraction for fraction in TOP_FRACTIONS}
    for index, value in enumerate(weighted, start=1):
        running += value
        x_fraction = index / n
        y_fraction = running / total
        points.append((x_fraction, y_fraction))
        if index in checkpoint_indices:
            checkpoints[checkpoint_indices[index]] = y_fraction
    return points, checkpoints


def build_dataset(spec: str) -> ContributionDataset:
    path, column, transform, label = parse_dataset_spec(spec)
    stats = load_numeric_column(path, column)
    values = transform_series(stats.values, transform)
    if not values:
        raise ValueError(f"No values available after applying transform {transform!r} to {spec!r}.")
    center, deviations = centered_absolute_deviations(values)
    curves: dict[int, list[tuple[float, float]]] = {}
    top_shares: dict[int, dict[float, float]] = {}
    for power in MOMENT_POWERS:
        curve, shares = cumulative_contribution_curve(deviations, power)
        curves[power] = curve
        top_shares[power] = shares
    return ContributionDataset(
        label=label,
        source=path,
        column=column,
        transform=transform,
        sample_size=len(values),
        center=center,
        top_shares=top_shares,
        curves=curves,
    )


def write_contribution_svg(output_path: Path, datasets: list[ContributionDataset]) -> None:
    if not datasets:
        raise ValueError("At least one dataset is required.")

    width = 1200
    height = 900
    left = 80
    right = 30
    top = 60
    bottom = 45
    panel_gap = 35
    panel_height = (height - top - bottom - 2 * panel_gap) / 3.0
    plot_width = width - left - right

    palette = ["#0f766e", "#b45309", "#1d4ed8", "#be123c", "#6d28d9"]

    def x_pos(x_fraction: float) -> float:
        return left + x_fraction * plot_width

    def y_pos(panel_top: float, y_fraction: float) -> float:
        return panel_top + (1.0 - y_fraction) * panel_height

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#fcfbf7" />',
        f'<text x="{left}" y="28" font-family="Georgia, serif" font-size="24" fill="#1f2933">Section 4.3: contribution by quantile on real data</text>',
        f'<text x="{left}" y="46" font-family="monospace" font-size="12" fill="#52606d">Top fraction of observations by absolute deviation vs cumulative share of L^p mass.</text>',
    ]

    for panel_index, power in enumerate(MOMENT_POWERS):
        panel_top = top + panel_index * (panel_height + panel_gap)
        panel_bottom = panel_top + panel_height
        parts.extend(
            [
                f'<line x1="{left}" y1="{panel_top}" x2="{left}" y2="{panel_bottom}" stroke="#9aa5b1" stroke-width="1" />',
                f'<line x1="{left}" y1="{panel_bottom}" x2="{width - right}" y2="{panel_bottom}" stroke="#9aa5b1" stroke-width="1" />',
                f'<text x="{left}" y="{panel_top - 12}" font-family="Georgia, serif" font-size="18" fill="#1f2933">p={power}</text>',
                f'<line x1="{left}" y1="{panel_bottom}" x2="{width - right}" y2="{panel_top}" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="6 4" />',
                f'<text x="{width - right - 170}" y="{panel_top + 16}" font-family="monospace" font-size="12" fill="#64748b">uniform contribution line</text>',
            ]
        )

        for fraction in TOP_FRACTIONS:
            x_guide = x_pos(fraction)
            parts.extend(
                [
                    f'<line x1="{x_guide:.2f}" y1="{panel_top}" x2="{x_guide:.2f}" y2="{panel_bottom}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="4 4" />',
                    f'<text x="{x_guide + 4:.2f}" y="{panel_bottom - 8:.2f}" font-family="monospace" font-size="11" fill="#64748b">{int(fraction * 100)}%</text>',
                ]
            )

        for dataset_index, dataset in enumerate(datasets):
            color = palette[dataset_index % len(palette)]
            polyline = " ".join(
                f"{x_pos(x_fraction):.2f},{y_pos(panel_top, y_fraction):.2f}"
                for x_fraction, y_fraction in dataset.curves[power]
            )
            parts.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{polyline}" />'
            )
            shares = dataset.top_shares[power]
            for fraction in TOP_FRACTIONS:
                circle_x = x_pos(fraction)
                circle_y = y_pos(panel_top, shares[fraction])
                parts.append(
                    f'<circle cx="{circle_x:.2f}" cy="{circle_y:.2f}" r="3.5" fill="{color}" stroke="#fcfbf7" stroke-width="1.2" />'
                )

        parts.append(
            f'<text x="18" y="{panel_top + 12}" font-family="monospace" font-size="12" fill="#52606d">1.0</text>'
        )
        parts.append(
            f'<text x="18" y="{panel_bottom}" font-family="monospace" font-size="12" fill="#52606d">0.0</text>'
        )

    legend_y = height - 12
    cursor_x = left
    for dataset_index, dataset in enumerate(datasets):
        color = palette[dataset_index % len(palette)]
        parts.append(
            f'<line x1="{cursor_x}" y1="{legend_y - 4}" x2="{cursor_x + 30}" y2="{legend_y - 4}" stroke="{color}" stroke-width="2.5" />'
        )
        parts.append(
            f'<text x="{cursor_x + 38}" y="{legend_y}" font-family="monospace" font-size="12" fill="#334155">{html.escape(dataset.label)}</text>'
        )
        cursor_x += 280

    parts.append("</svg>")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(parts), encoding="utf-8")


def write_contribution_markdown(output_path: Path, *, chart_path: Path, datasets: list[ContributionDataset]) -> None:
    lines = [
        "# Section 4.3 Empirical Demo: Contribution by Quantile",
        "",
        "This note uses real data only. For each dataset, it centers the series, sorts observations by absolute deviation from the mean, and asks:",
        "",
        "> How much of the total L^p mass comes from the top x% of observations?",
        "",
        "If the curve sits near the diagonal, contribution is diffuse. If it bends sharply upward, the largest observations dominate the geometry.",
        "",
        f"![Contribution by quantile]({chart_path.as_posix()})",
    ]

    for dataset in datasets:
        lines.extend(
            [
                "",
                f"## {dataset.label}",
                "",
                f"- Source: `{dataset.source}`",
                f"- Column: `{dataset.column}`",
                f"- Transform: `{dataset.transform}`",
                f"- Sample size: `{dataset.sample_size}`",
                f"- Center used for deviations: mean `{dataset.center:.6g}`",
            ]
        )
        for power in MOMENT_POWERS:
            shares = dataset.top_shares[power]
            lines.append(
                f"- `p={power}` top 1% / 5% / 10% contribution: `{shares[0.01]:.4f}` / `{shares[0.05]:.4f}` / `{shares[0.10]:.4f}`"
            )

    lines.extend(
        [
            "",
            "## Read",
            "",
            "- Thin-tail data should stay closer to the diagonal, especially for `p=1` and `p=2`.",
            "- Fat-tail data should bow upward quickly, and the effect should strengthen as `p` rises.",
            "- This is a more practical Section 4.3 lens than a purely theoretical crossover picture because it shows where contribution concentration actually appears in the data.",
            "",
            "## Reproduce",
            "",
            "```bash",
            "PYTHONPATH=src venv/bin/python -m scoft.cli ch43-contrib \\",
            f"  --chart-output {chart_path} \\",
            f"  --markdown-output {output_path}",
            "```",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_contribution_demo(
    *,
    chart_output: Path,
    markdown_output: Path,
    dataset_specs: list[str],
) -> str:
    datasets = [build_dataset(spec) for spec in dataset_specs]
    write_contribution_svg(chart_output, datasets)
    write_contribution_markdown(markdown_output, chart_path=chart_output, datasets=datasets)

    lines = [
        "Section 4.3 empirical contribution demo generated.",
        f"  chart_output={chart_output}",
        f"  markdown_output={markdown_output}",
    ]
    for dataset in datasets:
        p2 = dataset.top_shares[2]
        lines.append(
            f"  dataset={dataset.label} p2_top1={p2[0.01]:.4f} p2_top5={p2[0.05]:.4f} p2_top10={p2[0.10]:.4f}"
        )
    return "\n".join(lines)
