#!/usr/bin/env python3
"""
Merge two labeled Excel files (original + synthetic emails) into one shuffled dataset.

    pip install pandas openpyxl

    python merge_datasets.py --original original.xlsx --synthetic synthetic.xlsx --output merged.xlsx

Options:
    --seed 42                       same seed gives the same shuffle every time
    --original-sheet / --synthetic-sheet   sheet name or index (default: first sheet)
    --rename-synthetic "Email=text,Label=label"   rename columns so the two files match
    --rename-original  "body=text"                (format: old=new,old=new)
    --keep-common                   if columns still differ, keep only the shared ones
    --dedupe-col text               drop rows with identical text (original is kept over synthetic)
    --source-col source             name of the column that records where each row came from
    --output merged.csv             a .csv extension writes CSV instead of Excel
"""
import argparse
import sys

import pandas as pd


def to_sheet(value):
    """Sheet argument: '0' -> 0 (index), anything else stays a sheet name."""
    try:
        return int(value)
    except ValueError:
        return value


def parse_renames(spec):
    if not spec:
        return {}
    pairs = {}
    for part in spec.split(","):
        if "=" not in part:
            sys.exit(f"Bad rename '{part}'. Use the form old=new,old2=new2")
        old, new = part.split("=", 1)
        pairs[old.strip()] = new.strip()
    return pairs


def main():
    ap = argparse.ArgumentParser(description="Merge two labeled Excel files and shuffle the rows.")
    ap.add_argument("--original", required=True, help="Excel file with the original emails")
    ap.add_argument("--synthetic", required=True, help="Excel file with the synthetic emails")
    ap.add_argument("--output", default="merged.xlsx")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--original-sheet", default="0")
    ap.add_argument("--synthetic-sheet", default="0")
    ap.add_argument("--rename-original", default=None)
    ap.add_argument("--rename-synthetic", default=None)
    ap.add_argument("--keep-common", action="store_true")
    ap.add_argument("--dedupe-col", default=None)
    ap.add_argument("--source-col", default="source")
    args = ap.parse_args()

    org = pd.read_excel(args.original, sheet_name=to_sheet(args.original_sheet))
    syn = pd.read_excel(args.synthetic, sheet_name=to_sheet(args.synthetic_sheet))

    org = org.rename(columns=parse_renames(args.rename_original))
    syn = syn.rename(columns=parse_renames(args.rename_synthetic))

    # The two files must have the same columns, otherwise labels end up as blanks in half the rows.
    only_org = [c for c in org.columns if c not in syn.columns]
    only_syn = [c for c in syn.columns if c not in org.columns]
    if only_org or only_syn:
        print("Column mismatch between the two files:", file=sys.stderr)
        print(f"  only in original : {only_org}", file=sys.stderr)
        print(f"  only in synthetic: {only_syn}", file=sys.stderr)
        if not args.keep_common:
            sys.exit(
                "Fix with --rename-original / --rename-synthetic, "
                "or pass --keep-common to keep only the shared columns."
            )
        common = [c for c in org.columns if c in syn.columns]
        if not common:
            sys.exit("The two files share no columns.")
        org, syn = org[common], syn[common]

    if args.source_col in org.columns:
        sys.exit(f"Column '{args.source_col}' already exists. Choose another with --source-col.")
    org[args.source_col] = "original"
    syn[args.source_col] = "synthetic"

    # Original goes first so that, if duplicates are dropped, the original copy wins.
    merged = pd.concat([org, syn], ignore_index=True)

    if args.dedupe_col:
        if args.dedupe_col not in merged.columns:
            sys.exit(f"--dedupe-col '{args.dedupe_col}' is not a column. Columns: {list(merged.columns)}")
        before = len(merged)
        merged = merged.drop_duplicates(subset=[args.dedupe_col], keep="first")
        print(f"Dropped {before - len(merged)} duplicate rows on '{args.dedupe_col}'")

    merged = merged.sample(frac=1, random_state=args.seed).reset_index(drop=True)

    if args.output.lower().endswith(".csv"):
        merged.to_csv(args.output, index=False)
    else:
        merged.to_excel(args.output, index=False)

    print(f"Wrote {args.output}: {len(merged)} rows")
    print(merged[args.source_col].value_counts().to_string())


if __name__ == "__main__":
    main()
