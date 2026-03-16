"""Chapter 5.1 empirical scalability diagnostics."""

from __future__ import annotations

import html
import math
import statistics
from dataclasses import dataclass
from pathlib import Path

from scoft.inspect import load_numeric_column, transform_series


@dataclass(frozen=True)
class ScaledDataset:
    label: str
    source: Path
    column: str
    transform: str
    sample_size: int
    deviations: list[float]
    ccdf_points: list[tuple[float, float]]
    scaling_points: list[tuple[float, float]]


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


def centered_absolute_deviations(values: list[float]) -> list[float]:
    center = statistics.fmean(values)
    deviations = [abs(value - center) for value in values if value != center]
    return [value for value in deviations if value > 0]


def empirical_ccdf_points(deviations: list[float]) -> list[tuple[float, float]]:
    sorted_values = sorted(deviations)
    n = len(sorted_values)
    points: list[tuple[float, float]] = []
    for index, value in enumerate(sorted_values):
        survival = (n - index) / n
        points.append((value, survival))
    return points


def _quantile(sorted_values: list[float], fraction: float) -> float:
    index = fraction * (len(sorted_values) - 1)
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return sorted_values[lower]
    lower_value = sorted_values[lower]
    upper_value = sorted_values[upper]
    return lower_value + (upper_value - lower_value) * (index - lower)


def empirical_scaling_points(
    deviations: list[float],
    multiple: float = 2.0,
    quantiles: tuple[float, ...] = (0.70, 0.75, 0.80, 0.85, 0.90, 0.93, 0.95),
) -> list[tuple[float, float]]:
    sorted_values = sorted(deviations)
    n = len(sorted_values)
    points: list[tuple[float, float]] = []
    min_count_k = max(20, int(0.01 * n))
    for quantile in quantiles:
        k = _quantile(sorted_values, quantile)
        count_k = sum(1 for value in sorted_values if value > k)
        count_mk = sum(1 for value in sorted_values if value > multiple * k)
        if count_k < min_count_k:
            continue
        survival_k = count_k / n
        survival_mk = count_mk / n
        points.append((quantile, survival_mk / survival_k))
    return points


def build_dataset(spec: str) -> ScaledDataset:
    path, column, transform, label = parse_dataset_spec(spec)
    stats = load_numeric_column(path, column)
    values = transform_series(stats.values, transform)
    deviations = centered_absolute_deviations(values)
    if not deviations:
        raise ValueError(f"No positive deviations available for {spec!r}.")
    return ScaledDataset(
        label=label,
        source=path,
        column=column,
        transform=transform,
        sample_size=len(values),
        deviations=deviations,
        ccdf_points=empirical_ccdf_points(deviations),
        scaling_points=empirical_scaling_points(deviations),
    )


def write_ch51_svg(output_path: Path, datasets: list[ScaledDataset]) -> None:
    if not datasets:
        raise ValueError("At least one dataset is required.")

    width = 1200
    height = 620
    left = 85
    right = 30
    top = 60
    bottom = 50
    panel_gap = 45
    panel_width = (width - left - right - panel_gap) / 2.0
    panel_height = height - top - bottom
    palette = ["#0f766e", "#b45309", "#1d4ed8", "#be123c", "#6d28d9"]

    ccdf_x_logs = [math.log10(x) for dataset in datasets for x, _ in dataset.ccdf_points if x > 0]
    ccdf_y_logs = [math.log10(y) for dataset in datasets for _, y in dataset.ccdf_points if y > 0]
    ratio_y_values = [y for dataset in datasets for _, y in dataset.scaling_points]

    ccdf_x_min, ccdf_x_max = min(ccdf_x_logs), max(ccdf_x_logs)
    ccdf_y_min, ccdf_y_max = min(ccdf_y_logs), max(ccdf_y_logs)
    ratio_y_min = max(0.0, min(ratio_y_values) - 0.05)
    ratio_y_max = min(1.0, max(ratio_y_values) + 0.05)
    if math.isclose(ratio_y_min, ratio_y_max):
        ratio_y_min = max(0.0, ratio_y_min - 0.1)
        ratio_y_max = min(1.0, ratio_y_max + 0.1)

    def x_pos(panel_left: float, x_log: float, x_min: float, x_max: float) -> float:
        return panel_left + ((x_log - x_min) / (x_max - x_min)) * panel_width

    def ratio_x_pos(panel_left: float, quantile: float) -> float:
        return panel_left + ((quantile - 0.70) / (0.95 - 0.70)) * panel_width

    def y_pos(y_value: float, y_min: float, y_max: float) -> float:
        return top + (1.0 - ((y_value - y_min) / (y_max - y_min))) * panel_height

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#fcfbf7" />',
        f'<text x="{left}" y="28" font-family="Georgia, serif" font-size="24" fill="#1f2933">Chapter 5.1: empirical scalability view</text>',
        f'<text x="{left}" y="46" font-family="monospace" font-size="12" fill="#52606d">Real-data absolute deviations, viewed through survival geometry and scaling ratios.</text>',
    ]

    panel_specs = [
        (left, "log-log CCDF", "log10 deviation", "log10 P(X > k)"),
        (left + panel_width + panel_gap, "scaling ratio by tail percentile", "tail percentile", "P(X > 2k) / P(X > k)"),
    ]
    for panel_left, title, _xlab, _ylab in panel_specs:
        parts.extend(
            [
                f'<line x1="{panel_left}" y1="{top}" x2="{panel_left}" y2="{top + panel_height}" stroke="#9aa5b1" stroke-width="1" />',
                f'<line x1="{panel_left}" y1="{top + panel_height}" x2="{panel_left + panel_width}" y2="{top + panel_height}" stroke="#9aa5b1" stroke-width="1" />',
                f'<text x="{panel_left}" y="{top - 12}" font-family="Georgia, serif" font-size="18" fill="#1f2933">{title}</text>',
            ]
        )
    for quantile in (0.70, 0.75, 0.80, 0.85, 0.90, 0.95):
        x_guide = ratio_x_pos(left + panel_width + panel_gap, quantile)
        parts.extend(
            [
                f'<line x1="{x_guide:.2f}" y1="{top}" x2="{x_guide:.2f}" y2="{top + panel_height}" stroke="#e2e8f0" stroke-width="1" />',
                f'<text x="{x_guide - 10:.2f}" y="{top + panel_height + 18:.2f}" font-family="monospace" font-size="11" fill="#64748b">{int(quantile * 100)}</text>',
            ]
        )
    for y_tick in (ratio_y_min, (ratio_y_min + ratio_y_max) / 2.0, ratio_y_max):
        y_tick_pos = y_pos(y_tick, ratio_y_min, ratio_y_max)
        parts.append(
            f'<line x1="{left + panel_width + panel_gap}" y1="{y_tick_pos:.2f}" x2="{width - right}" y2="{y_tick_pos:.2f}" stroke="#e2e8f0" stroke-width="1" />'
        )

    for dataset_index, dataset in enumerate(datasets):
        color = palette[dataset_index % len(palette)]
        ccdf_polyline = " ".join(
            f"{x_pos(left, math.log10(x), ccdf_x_min, ccdf_x_max):.2f},{y_pos(math.log10(y), ccdf_y_min, ccdf_y_max):.2f}"
            for x, y in dataset.ccdf_points
            if x > 0 and y > 0
        )
        ratio_polyline = " ".join(
            f"{ratio_x_pos(left + panel_width + panel_gap, quantile):.2f},{y_pos(ratio, ratio_y_min, ratio_y_max):.2f}"
            for quantile, ratio in dataset.scaling_points
        )
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{ccdf_polyline}" />')
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{ratio_polyline}" />')
        for quantile, ratio in dataset.scaling_points:
            parts.append(
                f'<circle cx="{ratio_x_pos(left + panel_width + panel_gap, quantile):.2f}" cy="{y_pos(ratio, ratio_y_min, ratio_y_max):.2f}" r="3.5" fill="{color}" stroke="#fcfbf7" stroke-width="1.2" />'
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
        cursor_x += 290

    parts.extend(
        [
            f'<text x="{left - 42}" y="{top + 10}" font-family="monospace" font-size="12" fill="#52606d">{ccdf_y_max:.1f}</text>',
            f'<text x="{left - 42}" y="{top + panel_height}" font-family="monospace" font-size="12" fill="#52606d">{ccdf_y_min:.1f}</text>',
            f'<text x="{650.0 - 42}" y="{top + 10}" font-family="monospace" font-size="12" fill="#52606d">{ratio_y_max:.2f}</text>',
            f'<text x="{650.0 - 42}" y="{top + panel_height}" font-family="monospace" font-size="12" fill="#52606d">{ratio_y_min:.2f}</text>',
            f'<text x="{650.0}" y="{top + panel_height + 34}" font-family="monospace" font-size="12" fill="#52606d">upper-tail percentile threshold</text>',
        ]
    )

    parts.append("</svg>")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(parts), encoding="utf-8")


def write_ch51_markdown(output_path: Path, *, chart_path: Path, datasets: list[ScaledDataset]) -> None:
    lines = [
        "# Chapter 5.1 Demo: Scalability and Power Laws",
        "",
        "This note uses real data only. For each dataset, it centers the series, takes absolute deviations, and compares:",
        "",
        "- the empirical CCDF on log-log axes",
        "- the empirical scaling ratio `P(X > 2k) / P(X > k)` across upper-tail thresholds",
        "",
        "A more scalable tail should keep that ratio from collapsing too quickly as `k` rises.",
        "The scaling-ratio panel filters out thresholds with too few exceedances so the far-right edge is not dominated by finite-sample zeros.",
        "",
        f"![Chapter 5.1 empirical scalability]({chart_path.as_posix()})",
    ]

    for dataset in datasets:
        median_ratio = statistics.median(y for _, y in dataset.scaling_points)
        latest_ratio = dataset.scaling_points[-1][1]
        lines.extend(
            [
                "",
                f"## {dataset.label}",
                "",
                f"- Source: `{dataset.source}`",
                f"- Column: `{dataset.column}`",
                f"- Transform: `{dataset.transform}`",
                f"- Sample size: `{dataset.sample_size}`",
                f"- Median empirical scaling ratio: `{median_ratio:.4f}`",
                f"- Latest empirical scaling ratio: `{latest_ratio:.4f}`",
            ]
        )

    lines.extend(
        [
            "",
            "## Read",
            "",
            "- Thin-tail data should curve downward more aggressively on the log-log CCDF and show a scaling ratio that decays quickly.",
            "- More scalable tails should look straighter on the log-log CCDF and keep the scaling ratio from collapsing as fast.",
            "- This is a first empirical Chapter 5.1 lens, not a formal tail-exponent estimator.",
            "",
            "## Reproduce",
            "",
            "```bash",
            "PYTHONPATH=src venv/bin/python -m scoft.cli ch51-demo \\",
            f"  --chart-output {chart_path} \\",
            f"  --markdown-output {output_path}",
            "```",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_ch51_demo(
    *,
    chart_output: Path,
    markdown_output: Path,
    dataset_specs: list[str],
) -> str:
    datasets = [build_dataset(spec) for spec in dataset_specs]
    write_ch51_svg(chart_output, datasets)
    write_ch51_markdown(markdown_output, chart_path=chart_output, datasets=datasets)

    lines = [
        "Chapter 5.1 empirical demo generated.",
        f"  chart_output={chart_output}",
        f"  markdown_output={markdown_output}",
    ]
    for dataset in datasets:
        median_ratio = statistics.median(y for _, y in dataset.scaling_points)
        lines.append(f"  dataset={dataset.label} median_scaling_ratio={median_ratio:.4f}")
    return "\n".join(lines)
