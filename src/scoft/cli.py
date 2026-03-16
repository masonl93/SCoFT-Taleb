"""Command-line entry points for SCoFT Lab."""

from __future__ import annotations

import argparse
from pathlib import Path

from scoft.ch43 import build_ch43_demo
from scoft.ch43_contrib import build_contribution_demo
from scoft.ch51 import build_ch51_demo
from scoft.inspect import SUPPORTED_TRANSFORMS, build_report, build_series_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scoft", description="SCoFT Lab command-line tools.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser(
        "inspect", help="Inspect a CSV file for basic numeric concentration diagnostics."
    )
    inspect_parser.add_argument("csv_path", type=Path, help="Path to a CSV file.")
    inspect_parser.add_argument(
        "--column",
        help="Optional column name to inspect. If omitted, all columns are summarized.",
    )
    inspect_parser.add_argument(
        "--transform",
        default="identity",
        choices=sorted(SUPPORTED_TRANSFORMS),
        help="Transform to apply to the selected series before analysis.",
    )
    inspect_parser.add_argument(
        "--rolling-window",
        type=int,
        help="Window size for rolling std/MAD diagnostics. Requires --column.",
    )
    inspect_parser.add_argument(
        "--rolling-output",
        type=Path,
        help="Optional CSV output path for the rolling std/MAD series.",
    )
    inspect_parser.add_argument(
        "--chart-output",
        type=Path,
        help="Optional SVG output path for the rolling std/MAD chart.",
    )
    inspect_parser.add_argument(
        "--markdown-output",
        type=Path,
        help="Optional Markdown report path for the current inspection run.",
    )

    ch43_parser = subparsers.add_parser(
        "ch43-demo",
        help="Generate a Section 4.3 crossover demo and optional empirical comparisons.",
    )
    ch43_parser.add_argument(
        "--chart-output",
        type=Path,
        default=Path("reference/ch43_gaussian_crossovers.svg"),
        help="Output SVG path for the crossover chart.",
    )
    ch43_parser.add_argument(
        "--markdown-output",
        type=Path,
        default=Path("posts/ch43_demo.md"),
        help="Output Markdown path for the Section 4.3 note.",
    )
    ch43_parser.add_argument(
        "--compare",
        action="append",
        default=[],
        help="Dataset comparison spec: path:column or path:column:label. Repeatable.",
    )
    ch43_parser.add_argument(
        "--sigma",
        type=float,
        default=1.0,
        help="Baseline Gaussian sigma for the theory chart.",
    )
    ch43_parser.add_argument(
        "--delta",
        type=float,
        default=0.35,
        help="Scale perturbation amount for the stochasticized Gaussian mixture.",
    )

    ch43_contrib_parser = subparsers.add_parser(
        "ch43-contrib",
        help="Generate a real-data Section 4.3 contribution-by-quantile comparison.",
    )
    ch43_contrib_parser.add_argument(
        "--chart-output",
        type=Path,
        default=Path("reference/ch43_contribution_curves.svg"),
        help="Output SVG path for the empirical contribution chart.",
    )
    ch43_contrib_parser.add_argument(
        "--markdown-output",
        type=Path,
        default=Path("posts/ch43_contribution_demo.md"),
        help="Output Markdown path for the empirical contribution note.",
    )
    ch43_contrib_parser.add_argument(
        "--dataset",
        action="append",
        default=[],
        help="Dataset spec: path:column, path:column:transform, or path:column:transform:label. Repeatable.",
    )

    ch51_parser = subparsers.add_parser(
        "ch51-demo",
        help="Generate a Chapter 5.1 empirical scalability comparison.",
    )
    ch51_parser.add_argument(
        "--chart-output",
        type=Path,
        default=Path("reference/ch51_scalability.svg"),
        help="Output SVG path for the Chapter 5.1 chart.",
    )
    ch51_parser.add_argument(
        "--markdown-output",
        type=Path,
        default=Path("posts/ch51_demo.md"),
        help="Output Markdown path for the Chapter 5.1 note.",
    )
    ch51_parser.add_argument(
        "--dataset",
        action="append",
        default=[],
        help="Dataset spec: path:column, path:column:transform, or path:column:transform:label. Repeatable.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "inspect":
        if (
            args.transform != "identity"
            or args.rolling_window is not None
            or args.rolling_output
            or args.chart_output
            or args.markdown_output
        ):
            if not args.column:
                parser.error("--column is required when using transforms or rolling diagnostics.")
            if args.chart_output and args.rolling_window is None:
                parser.error("--chart-output requires --rolling-window.")
            report = build_series_report(
                args.csv_path,
                args.column,
                transform=args.transform,
                rolling_window=args.rolling_window,
                rolling_output=args.rolling_output,
                chart_output=args.chart_output,
                markdown_output=args.markdown_output,
            )
        else:
            report = build_report(args.csv_path, args.column)
        print(report)
        return

    if args.command == "ch43-demo":
        compare_specs = args.compare or [
            "data/Danish_Fire.csv:x:Danish fire losses",
            "data/SOCR-HeightWeight.csv:Height(Inches):Human heights",
        ]
        report = build_ch43_demo(
            chart_output=args.chart_output,
            markdown_output=args.markdown_output,
            compare_specs=compare_specs,
            sigma=args.sigma,
            delta=args.delta,
        )
        print(report)
        return

    if args.command == "ch43-contrib":
        dataset_specs = args.dataset or [
            "data/SOCR-HeightWeight.csv:Height(Inches):identity:Human heights",
            "data/spx_monthly.csv:SP500:log-return:S&P 500 monthly log returns",
            "data/Danish_Fire.csv:x:identity:Danish fire losses",
        ]
        report = build_contribution_demo(
            chart_output=args.chart_output,
            markdown_output=args.markdown_output,
            dataset_specs=dataset_specs,
        )
        print(report)
        return

    if args.command == "ch51-demo":
        dataset_specs = args.dataset or [
            "data/SOCR-HeightWeight.csv:Height(Inches):identity:Human heights",
            "data/spx_monthly.csv:SP500:log-return:S&P 500 monthly log returns",
            "data/Danish_Fire.csv:x:identity:Danish fire losses",
        ]
        report = build_ch51_demo(
            chart_output=args.chart_output,
            markdown_output=args.markdown_output,
            dataset_specs=dataset_specs,
        )
        print(report)
        return

    parser.error(f"Unknown command {args.command!r}")


if __name__ == "__main__":
    main()
