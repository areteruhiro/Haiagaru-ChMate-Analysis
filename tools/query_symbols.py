#!/usr/bin/env python3
"""Search the version-specific gzip TSV data without extracting all files."""
import argparse
import csv
import gzip
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version', choices=('191', '242'))
    parser.add_argument('table', choices=('classes', 'methods', 'fields', 'references'))
    parser.add_argument('query', help='Literal substring of one or more columns')
    parser.add_argument('--column', help='Match only the specified TSV column')
    parser.add_argument('--limit', type=int, default=30)
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error('--limit must be positive')
    path = Path(__file__).resolve().parents[1] / args.version / (args.table + '.tsv.gz')
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        if args.column and args.column not in reader.fieldnames:
            parser.error('columns: ' + ', '.join(reader.fieldnames))
        print('\t'.join(reader.fieldnames))
        count = 0
        for row in reader:
            values = [row[args.column]] if args.column else row.values()
            if any(args.query in value for value in values):
                print('\t'.join(row[column] for column in reader.fieldnames))
                count += 1
                if count >= args.limit:
                    break


if __name__ == '__main__':
    main()