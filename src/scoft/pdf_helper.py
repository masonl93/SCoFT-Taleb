"""Utilities for navigating the SCoFT PDF from the command line."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import fitz


@dataclass(frozen=True)
class TocEntry:
    level: int
    title: str
    page: int


def load_toc(pdf_path: Path) -> list[TocEntry]:
    with fitz.open(pdf_path) as doc:
        return [
            TocEntry(level=level, title=title.strip(), page=page)
            for level, title, page, *_ in doc.get_toc(simple=False)
        ]


def filter_entries(
    entries: Iterable[TocEntry], *, max_level: int | None, contains: str | None
) -> list[TocEntry]:
    needle = contains.casefold() if contains else None
    filtered: list[TocEntry] = []
    for entry in entries:
        if max_level is not None and entry.level > max_level:
            continue
        if needle and needle not in entry.title.casefold():
            continue
        filtered.append(entry)
    return filtered


def print_outline(entries: Iterable[TocEntry]) -> None:
    for entry in entries:
        indent = "  " * (entry.level - 1)
        print(f"{entry.page:>4}  {indent}{entry.title}")


def find_unique_entry(entries: list[TocEntry], query: str) -> TocEntry:
    needle = query.casefold()
    matches = [entry for entry in entries if needle in entry.title.casefold()]
    if not matches:
        raise SystemExit(f"No table-of-contents entry matched {query!r}.")
    if len(matches) > 1:
        print("Multiple entries matched. Refine the query:")
        print_outline(matches)
        raise SystemExit(1)
    return matches[0]


def infer_range(entries: list[TocEntry], target: TocEntry, page_count: int) -> tuple[int, int]:
    end_page = page_count
    target_index = entries.index(target)
    for entry in entries[target_index + 1 :]:
        if entry.level <= target.level:
            end_page = entry.page - 1
            break
    return target.page, end_page


def extract_text(pdf_path: Path, start_page: int, end_page: int) -> str:
    with fitz.open(pdf_path) as doc:
        if start_page < 1 or end_page > doc.page_count or start_page > end_page:
            raise SystemExit(
                f"Invalid page range {start_page}-{end_page} for {doc.page_count} page PDF."
            )
        chunks = []
        for page_num in range(start_page - 1, end_page):
            chunks.append(doc[page_num].get_text("text").strip())
        return "\n\n".join(chunk for chunk in chunks if chunk)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="PYTHONPATH=src venv/bin/python -m scoft.pdf_helper",
        description="Inspect the SCoFT PDF outline and extract chapter text.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    outline_parser = subparsers.add_parser("outline", help="Print table-of-contents entries.")
    outline_parser.add_argument("pdf", type=Path, help="Path to the PDF file.")
    outline_parser.add_argument(
        "--max-level",
        type=int,
        default=2,
        help="Maximum outline depth to print.",
    )
    outline_parser.add_argument(
        "--contains",
        help="Only include entries whose title contains this text.",
    )

    extract_parser = subparsers.add_parser(
        "extract", help="Extract text by explicit page range or TOC title match."
    )
    extract_parser.add_argument("pdf", type=Path, help="Path to the PDF file.")
    source_group = extract_parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        "--title",
        help="Match a single table-of-contents entry and infer its page range.",
    )
    source_group.add_argument(
        "--start-page",
        type=int,
        help="First page to extract (1-based). Requires --end-page.",
    )
    extract_parser.add_argument(
        "--end-page",
        type=int,
        help="Last page to extract (1-based).",
    )
    extract_parser.add_argument(
        "--range-only",
        action="store_true",
        help="Only print the inferred page range.",
    )
    extract_parser.add_argument(
        "--output",
        type=Path,
        help="Write extracted text to a file instead of stdout.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "outline":
        entries = load_toc(args.pdf)
        selected = filter_entries(entries, max_level=args.max_level, contains=args.contains)
        print_outline(selected)
        return

    if args.start_page is not None and args.end_page is None:
        parser.error("--start-page requires --end-page.")
    if args.end_page is not None and args.start_page is None:
        parser.error("--end-page requires --start-page.")

    if args.title:
        with fitz.open(args.pdf) as doc:
            entries = load_toc(args.pdf)
            target = find_unique_entry(entries, args.title)
            start_page, end_page = infer_range(entries, target, doc.page_count)
    else:
        start_page = args.start_page
        end_page = args.end_page

    if args.range_only:
        print(f"{start_page}-{end_page}")
        return

    text = extract_text(args.pdf, start_page, end_page)
    if args.output:
        args.output.write_text(text)
        print(args.output)
        return
    print(text)


if __name__ == "__main__":
    main()
