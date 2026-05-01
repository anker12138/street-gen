#!/usr/bin/env python3
"""Count records per subcategory and report those with fewer than 50 entries."""

import json
from collections import Counter
from pathlib import Path

INPUT_FILE = Path("data/metadata.jsonl")


def main():
    counter = Counter()
    with INPUT_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            counter[record["subcategory"]] += 1

    print(f"Total subcategories: {len(counter)}\n")
    print(f"{'Subcategory':<30} {'Count':>5}")
    print("-" * 37)

    below_50 = {k: v for k, v in counter.items() if v < 50}

    for subcat, count in sorted(counter.items(), key=lambda x: x[1]):
        marker = " <<< BELOW 50" if count < 50 else ""
        print(f"{subcat:<30} {count:>5}{marker}")

    print(f"\n{'=' * 37}")
    print(f"Subcategories with fewer than 50 records: {len(below_50)}\n")

    if below_50:
        for subcat, count in sorted(below_50.items(), key=lambda x: x[1]):
            print(f"  {subcat:<30} {count:>5}")


if __name__ == "__main__":
    main()
