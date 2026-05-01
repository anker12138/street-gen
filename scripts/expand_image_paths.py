#!/usr/bin/env python3
"""Expand relative image_path in metadata.jsonl to absolute paths."""

import json
from pathlib import Path

INPUT_FILE = Path("data/metadata.jsonl")
OUTPUT_FILE = Path("data/metadata_with_abs_paths.jsonl")
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main():
    with INPUT_FILE.open("r", encoding="utf-8") as fin, OUTPUT_FILE.open(
        "w", encoding="utf-8"
    ) as fout:
        for line in fin:
            record = json.loads(line)
            rel_path = record.get("image_path", "")
            if rel_path:
                abs_path = (PROJECT_ROOT / rel_path).resolve()
                record["image_path"] = str(abs_path)
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Done! Wrote {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
