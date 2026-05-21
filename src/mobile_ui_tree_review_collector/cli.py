from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .adb_ui_tree_collector import ADBCollectorConfig, collect_reviews_with_adb, get_devices
from .qda_export import print_console_summary, write_dimension_summary
from .sensory_analysis import analyze_comments, load_text_comments, write_scores
from .uiautomator2_collector import collect_with_uiautomator2


ROOT = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="review-collector",
        description="Collect public review text from Android UI Tree and run milk sensory analysis.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Run the workflow on bundled sample comments.")
    demo.add_argument("--output-dir", type=Path, default=ROOT / "output" / "demo")

    analyze = subparsers.add_parser("analyze", help="Analyze a text file of one-comment-per-line reviews.")
    analyze.add_argument("--input", type=Path, required=True)
    analyze.add_argument("--dictionary", type=Path, default=ROOT / "data_sample" / "sensory_dictionary.csv")
    analyze.add_argument("--output-dir", type=Path, default=ROOT / "output" / "analysis")

    collect_u2 = subparsers.add_parser("collect-u2", help="Collect from the currently opened review page.")
    collect_u2.add_argument("--output", type=Path, default=ROOT / "output" / "comments.txt")
    collect_u2.add_argument("--max-items", type=int, default=200)
    collect_u2.add_argument("--device-url", default=None)

    collect_adb = subparsers.add_parser("collect-adb", help="Collect visible comments using ADB UI Tree dumps.")
    collect_adb.add_argument("--adb", default="adb")
    collect_adb.add_argument("--serial", default=None)
    collect_adb.add_argument("--output-dir", type=Path, default=ROOT / "output" / "adb")
    collect_adb.add_argument("--max-swipes", type=int, default=80)

    subparsers.add_parser("devices", help="List connected ADB devices.")
    return parser


def run_analysis(input_path: Path, dictionary_path: Path | None, output_dir: Path) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    comments = load_text_comments(input_path)
    rows = analyze_comments(comments, dictionary_path)
    scores_path = output_dir / "comment_sensory_scores.csv"
    summary_path = output_dir / "dimension_summary.csv"
    write_scores(scores_path, rows)
    write_dimension_summary(summary_path, rows)
    print_console_summary(rows)
    print(f"Saved: {scores_path}")
    print(f"Saved: {summary_path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "demo":
        input_path = ROOT / "data_sample" / "sample_comments.txt"
        dictionary_path = ROOT / "data_sample" / "sensory_dictionary.csv"
        return run_analysis(input_path, dictionary_path, args.output_dir)

    if args.command == "analyze":
        return run_analysis(args.input, args.dictionary, args.output_dir)

    if args.command == "collect-u2":
        collect_with_uiautomator2(args.output, max_items=args.max_items, device_url=args.device_url)
        print(f"Saved: {args.output}")
        return 0

    if args.command == "collect-adb":
        config = ADBCollectorConfig(
            adb_path=args.adb,
            serial=args.serial,
            output_dir=args.output_dir,
            max_swipes=args.max_swipes,
        )
        collect_reviews_with_adb(config)
        print(f"Saved: {args.output_dir}")
        return 0

    if args.command == "devices":
        for serial in get_devices():
            print(serial)
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2

