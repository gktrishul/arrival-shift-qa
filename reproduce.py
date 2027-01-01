"""Reproduce the paper tables or supporting empirical evidence from offline aggregates."""
import argparse
import csv
from pathlib import Path

from analysis import cycles, historical, pilot, tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=tables.DATA)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--table', choices=tables.TABLES, help='Show one numbered manuscript table')
    mode.add_argument('--evidence', action='store_true', help='Validate and report supporting results instead of the numbered tables')
    mode.add_argument('--figure', action='store_true', help='Show the values plotted in Figure 1')
    args = parser.parse_args()
    try:
        if args.evidence:
            result = '\n\n'.join(f(args.data_dir) for f in (historical.report, cycles.report, pilot.report))
        elif args.figure:
            result = cycles.figure(args.data_dir)
        else:
            result = tables.render(args.data_dir, [args.table] if args.table else tables.TABLES)
        print(result)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f'Invalid aggregate input: {exc}\n')


if __name__ == '__main__':
    main()
