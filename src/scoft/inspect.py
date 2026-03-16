"""Initial CSV inspection utilities."""

from __future__ import annotations

import csv
import html
import math
import statistics
from dataclasses import dataclass
from pathlib import Path


GAUSSIAN_STD_OVER_MAD_BASELINE = math.sqrt(math.pi / 2.0)
SUPPORTED_TRANSFORMS = {
    "identity",
    "diff",
    "pct-return",
    "log-return",
    "abs",
    "abs-diff",
    "abs-pct-return",
    "abs-log-return",
}


@dataclass
class ColumnStats:
    name: str
    total_rows: int = 0
    missing: int = 0
    non_numeric: int = 0
    values: list[float] | None = None

    def __post_init__(self) -> None:
        if self.values is None:
            self.values = []


@dataclass(frozen=True)
class SeriesSummary:
    name: str
    rows: int
    numeric: int
    missing: int
    non_numeric: int
    min_value: float
    median: float
    mean: float
    max_value: float
    p95: float
    p99: float
    std_dev: float
    mean_abs_dev: float
    std_over_mad: float
    gaussian_baseline: float
    top_1_share: float
    warnings: list[str]


@dataclass(frozen=True)
class RollingPoint:
    end_index: int
    value: float


@dataclass(frozen=True)
class RollingSummary:
    window: int
    count: int
    valid: int
    latest: float
    min_value: float
    median: float
    max_value: float
    share_above_gaussian: float
    gaussian_baseline: float
    under_baseline_regime_count: int
    under_baseline_regime_min: int
    under_baseline_regime_avg: float
    under_baseline_regime_max: int


def _safe_label(name: str) -> str:
    return name if name else "<unnamed>"


def _parse_float(raw: str) -> float | None:
    value = raw.strip()
    if not value:
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    if math.isnan(parsed):
        return None
    return parsed


def _percentile(sorted_values: list[float], fraction: float) -> float:
    if not sorted_values:
        raise ValueError("percentile requires at least one value")
    if len(sorted_values) == 1:
        return sorted_values[0]
    index = fraction * (len(sorted_values) - 1)
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return sorted_values[lower]
    lower_value = sorted_values[lower]
    upper_value = sorted_values[upper]
    return lower_value + (upper_value - lower_value) * (index - lower)


def _mean_absolute_deviation(values: list[float], center: float) -> float:
    return statistics.fmean(abs(value - center) for value in values)


def _std_over_mad(values: list[float]) -> float:
    mean_value = statistics.fmean(values)
    std_dev = statistics.pstdev(values)
    mean_abs_dev = _mean_absolute_deviation(values, mean_value)
    if mean_abs_dev == 0:
        return math.nan
    return std_dev / mean_abs_dev


def load_numeric_columns(csv_path: Path) -> dict[str, ColumnStats]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")
        columns = {name: ColumnStats(name=name) for name in reader.fieldnames}
        for row in reader:
            for name in reader.fieldnames:
                stats = columns[name]
                stats.total_rows += 1
                raw = row.get(name, "")
                parsed = _parse_float(raw)
                if parsed is None:
                    if not (raw or "").strip():
                        stats.missing += 1
                    else:
                        stats.non_numeric += 1
                    continue
                stats.values.append(parsed)
    return columns


def load_numeric_column(csv_path: Path, column_name: str) -> ColumnStats:
    columns = load_numeric_columns(csv_path)
    if column_name not in columns:
        available = ", ".join(_safe_label(name) for name in columns)
        raise ValueError(f"Unknown column {column_name!r}. Available columns: {available}")
    return columns[column_name]


def transform_series(values: list[float], transform: str) -> list[float]:
    if transform not in SUPPORTED_TRANSFORMS:
        options = ", ".join(sorted(SUPPORTED_TRANSFORMS))
        raise ValueError(f"Unsupported transform {transform!r}. Supported: {options}")
    if transform == "identity":
        return list(values)
    if transform == "abs":
        return [abs(value) for value in values]

    transformed: list[float] = []
    for previous, current in zip(values, values[1:]):
        if transform == "diff":
            transformed.append(current - previous)
        elif transform == "pct-return":
            if previous == 0:
                raise ValueError("pct-return transform encountered zero previous value.")
            transformed.append((current / previous) - 1.0)
        elif transform == "log-return":
            if previous <= 0 or current <= 0:
                raise ValueError("log-return transform requires strictly positive values.")
            transformed.append(math.log(current / previous))
        elif transform == "abs-diff":
            transformed.append(abs(current - previous))
        elif transform == "abs-pct-return":
            if previous == 0:
                raise ValueError("abs-pct-return transform encountered zero previous value.")
            transformed.append(abs((current / previous) - 1.0))
        elif transform == "abs-log-return":
            if previous <= 0 or current <= 0:
                raise ValueError("abs-log-return transform requires strictly positive values.")
            transformed.append(abs(math.log(current / previous)))
    return transformed


def rolling_std_over_mad(values: list[float], window: int) -> list[RollingPoint]:
    if window < 2:
        raise ValueError("rolling window must be at least 2.")
    if len(values) < window:
        return []
    points: list[RollingPoint] = []
    for end_index in range(window, len(values) + 1):
        window_values = values[end_index - window : end_index]
        points.append(RollingPoint(end_index=end_index, value=_std_over_mad(window_values)))
    return points


def under_baseline_regime_lengths(
    points: list[RollingPoint], baseline: float = GAUSSIAN_STD_OVER_MAD_BASELINE
) -> list[int]:
    lengths: list[int] = []
    current = 0
    for point in points:
        if math.isnan(point.value):
            if current:
                lengths.append(current)
                current = 0
            continue
        if point.value <= baseline:
            current += 1
        elif current:
            lengths.append(current)
            current = 0
    if current:
        lengths.append(current)
    return lengths


def compute_rolling_summary(points: list[RollingPoint], window: int) -> RollingSummary | None:
    if not points:
        return None

    valid_values = [point.value for point in points if not math.isnan(point.value)]
    if not valid_values:
        return None

    above_baseline = sum(value > GAUSSIAN_STD_OVER_MAD_BASELINE for value in valid_values)
    under_lengths = under_baseline_regime_lengths(points)
    return RollingSummary(
        window=window,
        count=len(points),
        valid=len(valid_values),
        latest=valid_values[-1],
        min_value=min(valid_values),
        median=statistics.median(valid_values),
        max_value=max(valid_values),
        share_above_gaussian=above_baseline / len(valid_values),
        gaussian_baseline=GAUSSIAN_STD_OVER_MAD_BASELINE,
        under_baseline_regime_count=len(under_lengths),
        under_baseline_regime_min=min(under_lengths) if under_lengths else 0,
        under_baseline_regime_avg=statistics.fmean(under_lengths) if under_lengths else 0.0,
        under_baseline_regime_max=max(under_lengths) if under_lengths else 0,
    )


def format_rolling_summary(points: list[RollingPoint], window: int) -> list[str]:
    summary = compute_rolling_summary(points, window)
    if summary is None:
        return [f"  rolling_std_over_mad_window={window} count=0"]
    return [
        (
            f"  rolling_std_over_mad_window={summary.window} count={summary.count} valid={summary.valid} "
            f"latest={summary.latest:.4f}"
        ),
        (
            f"  rolling_min={summary.min_value:.4f} rolling_median={summary.median:.4f} "
            f"rolling_max={summary.max_value:.4f}"
        ),
        (
            f"  rolling_share_above_gaussian={summary.share_above_gaussian:.4f} "
            f"gaussian_baseline={summary.gaussian_baseline:.4f}"
        ),
        (
            f"  under_baseline_regimes={summary.under_baseline_regime_count} "
            f"min={summary.under_baseline_regime_min} avg={summary.under_baseline_regime_avg:.2f} "
            f"max={summary.under_baseline_regime_max}"
        ),
    ]


def write_rolling_csv(output_path: Path, points: list[RollingPoint]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["end_index", "std_over_mad"])
        for point in points:
            writer.writerow([point.end_index, f"{point.value:.10g}"])


def write_rolling_svg(
    output_path: Path,
    points: list[RollingPoint],
    *,
    title: str,
    baseline: float = GAUSSIAN_STD_OVER_MAD_BASELINE,
) -> None:
    if not points:
        raise ValueError("Cannot render SVG without rolling points.")

    valid_points = [point for point in points if not math.isnan(point.value)]
    if not valid_points:
        raise ValueError("Cannot render SVG without valid rolling values.")

    width = 1200
    height = 480
    left = 70
    right = 30
    top = 50
    bottom = 50
    plot_width = width - left - right
    plot_height = height - top - bottom

    min_value = min(min(point.value for point in valid_points), baseline)
    max_value = max(max(point.value for point in valid_points), baseline)
    if math.isclose(min_value, max_value):
        min_value -= 1.0
        max_value += 1.0

    first_index = valid_points[0].end_index
    last_index = valid_points[-1].end_index
    index_span = max(last_index - first_index, 1)
    value_span = max_value - min_value

    def x_pos(end_index: int) -> float:
        return left + ((end_index - first_index) / index_span) * plot_width

    def y_pos(value: float) -> float:
        return top + (1.0 - ((value - min_value) / value_span)) * plot_height

    polyline = " ".join(f"{x_pos(point.end_index):.2f},{y_pos(point.value):.2f}" for point in valid_points)
    baseline_y = y_pos(baseline)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#fcfbf7" />
  <text x="{left}" y="28" font-family="Georgia, serif" font-size="22" fill="#1f2933">{html.escape(title)}</text>
  <text x="{left}" y="46" font-family="monospace" font-size="12" fill="#52606d">rolling std_over_mad with Gaussian baseline</text>
  <line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" stroke="#9aa5b1" stroke-width="1" />
  <line x1="{left}" y1="{height - bottom}" x2="{width - right}" y2="{height - bottom}" stroke="#9aa5b1" stroke-width="1" />
  <line x1="{left}" y1="{baseline_y:.2f}" x2="{width - right}" y2="{baseline_y:.2f}" stroke="#d64545" stroke-width="1.5" stroke-dasharray="6 4" />
  <polyline fill="none" stroke="#0f766e" stroke-width="2" points="{polyline}" />
  <text x="{width - right - 170}" y="{baseline_y - 8:.2f}" font-family="monospace" font-size="12" fill="#d64545">Gaussian baseline {baseline:.4f}</text>
  <text x="{left}" y="{height - 15}" font-family="monospace" font-size="12" fill="#52606d">start index {first_index}</text>
  <text x="{width - right - 120}" y="{height - 15}" font-family="monospace" font-size="12" fill="#52606d">end index {last_index}</text>
  <text x="10" y="{top + 10}" font-family="monospace" font-size="12" fill="#52606d">{max_value:.2f}</text>
  <text x="10" y="{height - bottom}" font-family="monospace" font-size="12" fill="#52606d">{min_value:.2f}</text>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def write_markdown_report(
    output_path: Path,
    *,
    csv_path: Path,
    column_name: str,
    transform: str,
    summary: SeriesSummary,
    rolling_summary: RollingSummary | None,
    rolling_output: Path | None,
    chart_output: Path | None,
) -> None:
    warning_text = "; ".join(summary.warnings) if summary.warnings else "none"
    interpretation_lines = build_interpretation_lines(summary, rolling_summary)
    lines = [
        f"# `scoft inspect` Report: {column_name} [{transform}]",
        "",
        "This report uses the Chapter 4 intuition from *Statistical Consequences of Fat Tails*: compare standard deviation to mean absolute deviation and track when the ratio rises above the Gaussian reference point.",
        "",
        "## Dataset",
        "",
        f"- Source: `{csv_path}`",
        f"- Column: `{column_name}`",
        f"- Transform: `{transform}`",
        "",
        "## Summary",
        "",
        f"- Rows: `{summary.rows}`",
        f"- Numeric values: `{summary.numeric}`",
        f"- Missing values: `{summary.missing}`",
        f"- Non-numeric values: `{summary.non_numeric}`",
        (
            f"- Min / Median / Mean / Max: "
            f"`{summary.min_value:.6g}` / `{summary.median:.6g}` / `{summary.mean:.6g}` / `{summary.max_value:.6g}`"
        ),
        f"- P95 / P99: `{summary.p95:.6g}` / `{summary.p99:.6g}`",
        f"- STD / Mean Absolute Deviation: `{summary.std_over_mad:.4f}`",
        f"- Gaussian baseline: `{summary.gaussian_baseline:.4f}`",
        f"- Top 1 share: `{summary.top_1_share:.4f}`" if not math.isnan(summary.top_1_share) else "- Top 1 share: `n/a`",
        f"- Warnings: `{warning_text}`",
    ]

    lines.extend(["", "## Interpretation", ""])
    lines.extend(f"- {line}" for line in interpretation_lines)

    if rolling_summary is not None:
        lines.extend(
            [
                "",
                "## Rolling STD / MAD",
                "",
                f"- Window: `{rolling_summary.window}`",
                f"- Points: `{rolling_summary.count}`",
                f"- Latest: `{rolling_summary.latest:.4f}`",
                (
                    f"- Min / Median / Max: "
                    f"`{rolling_summary.min_value:.4f}` / `{rolling_summary.median:.4f}` / `{rolling_summary.max_value:.4f}`"
                ),
                f"- Share above Gaussian baseline: `{rolling_summary.share_above_gaussian:.4f}`",
                (
                    f"- Under-baseline regime lengths: "
                    f"`min={rolling_summary.under_baseline_regime_min}` / "
                    f"`avg={rolling_summary.under_baseline_regime_avg:.2f}` / "
                    f"`max={rolling_summary.under_baseline_regime_max}`"
                ),
            ]
        )

    lines.extend(
        [
            "",
            "## Reproduce",
            "",
            "```bash",
            "PYTHONPATH=src venv/bin/python -m scoft.cli inspect \\",
            f"  {csv_path} \\",
            f"  --column {column_name} \\",
            f"  --transform {transform} \\",
            *(
                [f"  --rolling-window {rolling_summary.window} \\"]
                if rolling_summary is not None
                else []
            ),
            *([f"  --rolling-output {rolling_output} \\"] if rolling_output is not None else []),
            *([f"  --chart-output {chart_output} \\"] if chart_output is not None else []),
            *([f"  --markdown-output {output_path}"] if output_path is not None else []),
            "```",
        ]
    )

    if rolling_output is not None or chart_output is not None:
        lines.extend(["", "## Artifacts", ""])
        if rolling_output is not None:
            lines.append(f"- Rolling CSV: `{rolling_output}`")
        if chart_output is not None:
            lines.append(f"- Rolling chart: `{chart_output}`")
            lines.extend(["", f"![Rolling STD / MAD]({chart_output.as_posix()})"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_interpretation_lines(
    summary: SeriesSummary, rolling_summary: RollingSummary | None
) -> list[str]:
    lines: list[str] = []
    ratio_gap = summary.std_over_mad - summary.gaussian_baseline
    if ratio_gap >= 0.25:
        lines.append(
            f"`STD / MAD = {summary.std_over_mad:.4f}` sits materially above the Gaussian baseline `{summary.gaussian_baseline:.4f}`, which is consistent with thicker-tailed behavior than a thin-tail intuition would suggest."
        )
    elif ratio_gap > 0:
        lines.append(
            f"`STD / MAD = {summary.std_over_mad:.4f}` is only modestly above the Gaussian baseline `{summary.gaussian_baseline:.4f}`, so the tail signal is present but not extreme at this sampling frequency."
        )
    else:
        lines.append(
            f"`STD / MAD = {summary.std_over_mad:.4f}` is at or below the Gaussian baseline `{summary.gaussian_baseline:.4f}`, so this sample does not show a strong chapter-4 warning from this metric alone."
        )

    if rolling_summary is not None:
        share = rolling_summary.share_above_gaussian
        if share >= 0.8:
            lines.append(
                f"The rolling window signal is persistent: `{share:.4f}` of windows stay above the Gaussian reference level."
            )
        elif share >= 0.5:
            lines.append(
                f"The rolling window signal is regime-dependent: `{share:.4f}` of windows are above the Gaussian reference level, so the departure from thin-tail behavior is frequent but not constant."
            )
        else:
            lines.append(
                f"The rolling window signal is intermittent: only `{share:.4f}` of windows are above the Gaussian reference level."
            )

        if rolling_summary.max_value - rolling_summary.min_value >= 0.4:
            lines.append(
                f"The rolling ratio is unstable across time, ranging from `{rolling_summary.min_value:.4f}` to `{rolling_summary.max_value:.4f}`. That makes the dispersion geometry itself regime-sensitive."
            )
        if rolling_summary.under_baseline_regime_count > 0:
            lines.append(
                f"When the series drops below the Gaussian baseline, those under-baseline regimes last between `{rolling_summary.under_baseline_regime_min}` and `{rolling_summary.under_baseline_regime_max}` windows, with an average length of `{rolling_summary.under_baseline_regime_avg:.2f}`."
            )

    if summary.p99 > 0 and summary.median != 0 and abs(summary.p99 / summary.median) >= 10:
        lines.append(
            "The upper tail is far from the center of the sample, so tail observations are exerting more influence on dispersion than a central summary would suggest."
        )

    if summary.warnings:
        lines.append(f"Automated warning flags: `{'; '.join(summary.warnings)}`.")

    lines.append(
        "This metric is a diagnostic, not a tail-exponent estimator. It is useful because it is simple, robust to explain, and fast to compare across datasets and rolling windows."
    )
    return lines


def compute_summary(stats: ColumnStats) -> SeriesSummary | None:
    values = stats.values
    if not values:
        return None

    sorted_values = sorted(values)
    positive_total = sum(value for value in values if value > 0)
    top_share = max(values) / positive_total if positive_total > 0 else math.nan
    mean_value = statistics.fmean(values)
    median = statistics.median(sorted_values)
    std_dev = statistics.pstdev(values)
    mean_abs_dev = _mean_absolute_deviation(values, mean_value)
    std_mad_ratio = std_dev / mean_abs_dev if mean_abs_dev > 0 else math.nan
    gaussian_baseline = GAUSSIAN_STD_OVER_MAD_BASELINE
    p95 = _percentile(sorted_values, 0.95)
    p99 = _percentile(sorted_values, 0.99)
    max_to_median = sorted_values[-1] / median if median else math.inf

    warnings: list[str] = []
    if max_to_median >= 20:
        warnings.append("max is very large relative to median")
    if median > 0 and p99 / median >= 10:
        warnings.append("upper tail is far from the center")
    if positive_total > 0 and top_share >= 0.1:
        warnings.append("top observation contributes a large share of total mass")
    if not math.isnan(std_mad_ratio) and std_mad_ratio >= 1.4:
        warnings.append("std/mad ratio is above the Gaussian baseline")

    return SeriesSummary(
        name=stats.name,
        rows=stats.total_rows,
        numeric=len(values),
        missing=stats.missing,
        non_numeric=stats.non_numeric,
        min_value=sorted_values[0],
        median=median,
        mean=mean_value,
        max_value=sorted_values[-1],
        p95=p95,
        p99=p99,
        std_dev=std_dev,
        mean_abs_dev=mean_abs_dev,
        std_over_mad=std_mad_ratio,
        gaussian_baseline=gaussian_baseline,
        top_1_share=top_share,
        warnings=warnings,
    )


def summarize_column(stats: ColumnStats) -> list[str]:
    summary = compute_summary(stats)
    if summary is None:
        return [
            f"Column: {_safe_label(stats.name)}",
            f"  rows={stats.total_rows} numeric=0 missing={stats.missing} non_numeric={stats.non_numeric}",
            "  No numeric values found.",
        ]

    lines = [
        f"Column: {_safe_label(summary.name)}",
        (
            f"  rows={summary.rows} numeric={summary.numeric} "
            f"missing={summary.missing} non_numeric={summary.non_numeric}"
        ),
        (
            f"  min={summary.min_value:.6g} median={summary.median:.6g} mean={summary.mean:.6g} "
            f"max={summary.max_value:.6g}"
        ),
        f"  p95={summary.p95:.6g} p99={summary.p99:.6g}",
        (
            f"  std={summary.std_dev:.6g} mean_abs_dev={summary.mean_abs_dev:.6g} "
            f"std_over_mad={summary.std_over_mad:.4f} gaussian_baseline={summary.gaussian_baseline:.4f}"
        ),
    ]
    if math.isnan(summary.top_1_share):
        lines.append("  top_1_share=n/a")
    else:
        lines.append(f"  top_1_share={summary.top_1_share:.4f}")
    if summary.warnings:
        lines.append(f"  warning={'; '.join(summary.warnings)}")
    else:
        lines.append("  warning=none")
    return lines


def build_report(csv_path: Path, column_name: str | None = None) -> str:
    columns = load_numeric_columns(csv_path)
    if column_name is not None:
        if column_name not in columns:
            available = ", ".join(_safe_label(name) for name in columns)
            raise ValueError(f"Unknown column {column_name!r}. Available columns: {available}")
        selected = [columns[column_name]]
    else:
        selected = [
            stats
            for stats in columns.values()
            if stats.values or stats.missing or stats.non_numeric
        ]

    reports = [summarize_column(stats) for stats in selected]
    return "\n\n".join("\n".join(lines) for lines in reports)


def build_series_report(
    csv_path: Path,
    column_name: str,
    *,
    transform: str = "identity",
    rolling_window: int | None = None,
    rolling_output: Path | None = None,
    chart_output: Path | None = None,
    markdown_output: Path | None = None,
) -> str:
    stats = load_numeric_column(csv_path, column_name)
    transformed_values = transform_series(stats.values, transform)
    transformed_stats = ColumnStats(
        name=f"{column_name} [{transform}]",
        total_rows=len(transformed_values),
        values=transformed_values,
    )
    summary = compute_summary(transformed_stats)
    if summary is None:
        raise ValueError("Series report requires at least one numeric value.")
    lines = summarize_column(transformed_stats)
    lines.insert(1, f"  transform={transform}")

    rolling_summary: RollingSummary | None = None
    if rolling_window is not None:
        points = rolling_std_over_mad(transformed_values, rolling_window)
        rolling_summary = compute_rolling_summary(points, rolling_window)
        lines.extend(format_rolling_summary(points, rolling_window))
        if rolling_output is not None:
            write_rolling_csv(rolling_output, points)
            lines.append(f"  rolling_output={rolling_output}")
        if chart_output is not None:
            chart_title = f"{column_name} [{transform}] rolling std_over_mad ({rolling_window})"
            write_rolling_svg(chart_output, points, title=chart_title)
            lines.append(f"  chart_output={chart_output}")
    if markdown_output is not None:
        write_markdown_report(
            markdown_output,
            csv_path=csv_path,
            column_name=column_name,
            transform=transform,
            summary=summary,
            rolling_summary=rolling_summary,
            rolling_output=rolling_output,
            chart_output=chart_output,
        )
        lines.append(f"  markdown_output={markdown_output}")

    return "\n".join(lines)
