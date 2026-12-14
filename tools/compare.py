#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Median per test of several result files side by side, as a Markdown table.

    python3 tools/compare.py "Blizzard PPC=a.jsonl" "My machine=b.jsonl"
"""
from collections import defaultdict
import json
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import derive  # noqa: E402


def medians(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    values, units = defaultdict(list), {}
    for m in derive(rows):
        if m["correctness_status"] == "PASS" and m["value"] is not None:
            key = (m["test_id"], m["working_set_bytes"], m["variant"])
            values[key].append(m["value"])
            units[key] = m["unit"]
    return {k: statistics.median(v) for k, v in values.items()}, units


def size(n):
    return f"{n // 1048576} MiB" if n >= 1048576 else f"{n // 1024} KiB"


def main(args):
    columns = [a.split("=", 1) for a in args]
    data = [medians(path) for _, path in columns]
    keys = sorted({k for d, _ in data for k in d})
    units = {k: u for _, us in data for k, u in us.items()}
    print("| Test | Size | Unit | " + " | ".join(name for name, _ in columns) + " |")
    print("|---|---:|---|" + "---:|" * len(columns))
    for k in keys:
        test, n, variant = k
        label = test if variant in ("default", "static_pages", "alloc_free", "message_roundtrip") else f"{test} {variant}"
        cells = [f"{d[k]:,.2f}" if k in d else "–" for d, _ in data]
        print(f"| {label} | {size(n)} | {units[k]} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
