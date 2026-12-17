import argparse
import os
import sys
import time
from pathlib import Path

from adagg.output import write_csv
from adagg.ranking import DEFAULT_TOP_N, top_by_cpa, top_by_ctr
from adagg.reader import aggregate_file

CTR_FILE = "top10_ctr.csv"
CPA_FILE = "top10_cpa.csv"
EXIT_USAGE_OR_IO = 2


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aggregator.py",
        description="Aggregate an ad performance CSV and write the top campaigns by CTR and CPA.",
    )
    parser.add_argument("--input", required=True, type=Path, help="path to ad_data.csv")
    parser.add_argument("--output", type=Path, default=Path("results"), help="output directory")
    parser.add_argument(
        "--workers",
        type=_positive_int,
        default=os.cpu_count() or 1,
        help="worker processes (default: CPU count)",
    )
    parser.add_argument("--top", type=_positive_int, default=DEFAULT_TOP_N, help="rows per file")
    parser.add_argument("--quiet", action="store_true", help="suppress the summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.input.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return EXIT_USAGE_OR_IO
    try:
        args.output.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        print(f"error: cannot use output directory {args.output}: {error}", file=sys.stderr)
        return EXIT_USAGE_OR_IO

    started = time.perf_counter()
    try:
        result = aggregate_file(args.input, workers=args.workers)
        write_csv(args.output / CTR_FILE, top_by_ctr(result.totals, args.top))
        write_csv(args.output / CPA_FILE, top_by_cpa(result.totals, args.top))
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE_OR_IO
    elapsed = time.perf_counter() - started

    if not args.quiet:
        print(
            f"{result.rows_ok} rows aggregated into {len(result.totals)} campaigns "
            f"in {elapsed:.2f}s; {result.rows_bad} malformed rows skipped",
            file=sys.stderr,
        )
        for sample in result.bad_samples:
            print(f"  skipped: {sample}", file=sys.stderr)
    return 0
