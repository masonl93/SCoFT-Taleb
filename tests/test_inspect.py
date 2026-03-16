import csv
from pathlib import Path
import tempfile
import unittest

from scoft.ch43 import build_ch43_demo, gaussian_crossovers
from scoft.ch43_contrib import build_contribution_demo
from scoft.ch51 import build_ch51_demo
from scoft.inspect import build_report, build_series_report


class InspectTest(unittest.TestCase):
    def test_build_report_for_sample_data(self) -> None:
        report = build_report(Path("data/Danish_Fire.csv"), "x")

        self.assertIn("Column: x", report)
        self.assertIn("rows=2167", report)
        self.assertIn("std_over_mad=", report)
        self.assertIn("gaussian_baseline=1.2533", report)
        self.assertIn("top_1_share=", report)
        self.assertIn("warning=", report)

    def test_build_series_report_with_transform_and_rolling_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "prices.csv"
            output_path = Path(tmp_dir) / "rolling.csv"
            chart_path = Path(tmp_dir) / "rolling.svg"
            markdown_path = Path(tmp_dir) / "report.md"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["price"])
                for value in [100, 101, 99, 102, 103, 107]:
                    writer.writerow([value])

            report = build_series_report(
                csv_path,
                "price",
                transform="pct-return",
                rolling_window=3,
                rolling_output=output_path,
                chart_output=chart_path,
                markdown_output=markdown_path,
            )

            self.assertIn("transform=pct-return", report)
            self.assertIn("rolling_std_over_mad_window=3", report)
            self.assertIn("under_baseline_regimes=", report)
            self.assertIn("rolling_output=", report)
            self.assertIn("chart_output=", report)
            self.assertIn("markdown_output=", report)
            self.assertTrue(output_path.exists())
            self.assertTrue(chart_path.exists())
            self.assertTrue(markdown_path.exists())

            rows = output_path.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(rows[0], "end_index,std_over_mad")
            self.assertGreaterEqual(len(rows), 2)
            self.assertIn("<svg", chart_path.read_text(encoding="utf-8"))
            markdown = markdown_path.read_text(encoding="utf-8")
            self.assertIn("# `scoft inspect` Report: price [pct-return]", markdown)
            self.assertIn("## Interpretation", markdown)
            self.assertIn("Under-baseline regime lengths", markdown)
            self.assertIn("## Reproduce", markdown)
            self.assertIn("![Rolling STD / MAD]", markdown)

    def test_ch43_demo_generates_artifacts(self) -> None:
        crossovers = gaussian_crossovers()
        self.assertAlmostEqual(crossovers.inner, 0.6622, places=3)
        self.assertAlmostEqual(crossovers.outer, 2.1360, places=3)

        with tempfile.TemporaryDirectory() as tmp_dir:
            chart_path = Path(tmp_dir) / "ch43.svg"
            markdown_path = Path(tmp_dir) / "ch43.md"
            report = build_ch43_demo(
                chart_output=chart_path,
                markdown_output=markdown_path,
                compare_specs=["data/Danish_Fire.csv:x:Danish fire"],
            )

            self.assertIn("Section 4.3 demo generated.", report)
            self.assertIn("compare=Danish fire", report)
            self.assertTrue(chart_path.exists())
            self.assertTrue(markdown_path.exists())
            self.assertIn("<svg", chart_path.read_text(encoding="utf-8"))
            markdown = markdown_path.read_text(encoding="utf-8")
            self.assertIn("## Empirical Comparisons", markdown)
            self.assertIn("Danish fire", markdown)

    def test_ch43_contribution_demo_generates_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            chart_path = Path(tmp_dir) / "contrib.svg"
            markdown_path = Path(tmp_dir) / "contrib.md"
            report = build_contribution_demo(
                chart_output=chart_path,
                markdown_output=markdown_path,
                dataset_specs=[
                    "data/SOCR-HeightWeight.csv:Height(Inches):identity:Heights",
                    "data/Danish_Fire.csv:x:identity:Fire",
                ],
            )

            self.assertIn("Section 4.3 empirical contribution demo generated.", report)
            self.assertIn("dataset=Heights", report)
            self.assertIn("dataset=Fire", report)
            self.assertTrue(chart_path.exists())
            self.assertTrue(markdown_path.exists())
            svg = chart_path.read_text(encoding="utf-8")
            self.assertIn("<svg", svg)
            self.assertIn(">1%<", svg)
            self.assertIn(">5%<", svg)
            self.assertIn(">10%<", svg)
            markdown = markdown_path.read_text(encoding="utf-8")
            self.assertIn("# Section 4.3 Empirical Demo: Contribution by Quantile", markdown)
            self.assertIn("p=2", markdown)

    def test_ch51_demo_generates_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            chart_path = Path(tmp_dir) / "ch51.svg"
            markdown_path = Path(tmp_dir) / "ch51.md"
            report = build_ch51_demo(
                chart_output=chart_path,
                markdown_output=markdown_path,
                dataset_specs=[
                    "data/SOCR-HeightWeight.csv:Height(Inches):identity:Heights",
                    "data/Danish_Fire.csv:x:identity:Fire",
                ],
            )

            self.assertIn("Chapter 5.1 empirical demo generated.", report)
            self.assertIn("dataset=Heights", report)
            self.assertIn("dataset=Fire", report)
            self.assertTrue(chart_path.exists())
            self.assertTrue(markdown_path.exists())
            svg = chart_path.read_text(encoding="utf-8")
            self.assertIn("<svg", svg)
            self.assertIn("log-log CCDF", svg)
            self.assertIn("scaling ratio", svg)
            markdown = markdown_path.read_text(encoding="utf-8")
            self.assertIn("# Chapter 5.1 Demo: Scalability and Power Laws", markdown)
            self.assertIn("Median empirical scaling ratio", markdown)


if __name__ == "__main__":
    unittest.main()
