#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Derive per-trial metrics on stdout, preserving the original GuestBench stream."""
import json
import sys
from validate import records, TESTS


def derive(rows):
    first = None
    for row in rows:
        unit = TESTS[row["test_id"]].get("unit")
        ns = row["elapsed_ns"]
        value = None
        if row["correctness_status"] == "PASS" and ns:
            if unit == "MiB/s":
                value = row["working_set_bytes"] * row["iterations"] * 1e9 / (2**20 * ns)
            elif unit == "ns/pair":
                value = ns / row["iterations"]
            elif unit in ("ns/access", "ns/call"):
                value = ns / row["accesses"]
        result = {k: row[k] for k in ("synthetic", "notes", "run_id", "trial", "test_id",
                                       "variant", "working_set_bytes", "correctness_status")}
        result.update(value=value, unit=unit)
        if row["variant"] == "first":
            first = value
        elif row["variant"] == "second":
            result["first_minus_second_ns_per_access"] = (
                first - value if first is not None and value is not None else None)
            first = None
        yield result


if __name__ == "__main__":
    try:
        # Validate all rows before emitting anything from a possibly mixed stream.
        for item in derive(list(records(sys.stdin))):
            print(json.dumps(item))
    except ValueError as exc:
        sys.exit(str(exc))
