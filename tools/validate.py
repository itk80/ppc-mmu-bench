#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Validate the GuestBench v1 JSONL subset, one source per file."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TESTS = json.loads((ROOT / "common/manifest.json").read_text())["tests"]
REQUIRED = set("""schema_version run_id timestamp backend git_commit firmware_hash guest_hash
hardware clocks temperature throttling jit_config profiler_mode test_id variant seed working_set_bytes
page_size iterations accesses mapping_changes warmup_state elapsed_ticks timer_hz elapsed_ns counters
correctness_status checksum notes trial synthetic""".split())


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def uint(value, limit=2**64):
    return type(value) is int and 0 <= value < limit


def validate(row):
    require(isinstance(row, dict) and REQUIRED <= row.keys(), "missing required fields")
    require(row["schema_version"] == 1 and type(row["synthetic"]) is bool, "version or source")
    test = row["test_id"]
    require(isinstance(test, str) and test in TESTS, "test_id")
    spec = TESTS[test]
    size, n = row["working_set_bytes"], row["iterations"]
    require(row["page_size"] == 4096 and uint(size) and 0 < size <= 128 << 20 and size % 4096 == 0,
            "size or page_size")
    require(uint(n) and 0 < n <= 100000000 and uint(row["trial"]) and row["trial"] > 0, "iterations or trial")
    require(uint(row["seed"], 2**32), "seed")
    legacy_pending = test in ("G10", "G12") and row["variant"] == "pending" and row["correctness_status"] == "NOT_RUN"
    require(legacy_pending or (spec.get("size", size) == size and spec.get("iterations", n) == n),
            "test constraints")
    status = row["correctness_status"]
    require(status in ("PASS", "FAIL", "SKIP", "UNSUPPORTED", "NOT_RUN"), "status")
    require(spec.get("status", status) == status, "unimplemented test")
    variants = {"G08": ("first", "second"), "G09": ("alloc_free",),
                "G10": ("message_roundtrip",), "G12": ("static_pages",)}
    require(legacy_pending or row["variant"] in variants.get(test, ("default",)), "variant")
    for field in ("timer_hz", "elapsed_ticks", "elapsed_ns", "checksum", "accesses", "mapping_changes"):
        require(row[field] is None or uint(row[field]), field)
    require(row["timer_hz"] != 0, "timer frequency")
    if status in ("SKIP", "UNSUPPORTED", "NOT_RUN"):
        require(all(row[k] is None for k in ("accesses", "elapsed_ticks", "elapsed_ns", "checksum")),
                "unmeasured sample contains measurements")
        return
    require(test != "G12" or size <= 64 * 4096, "G12 static code capacity")
    require(uint(row["checksum"], 2**32), "checksum")
    ticks, hz = row["elapsed_ticks"], row["timer_hz"]
    require(uint(ticks) and (status == "FAIL" or ticks > 0), "elapsed_ticks")
    if row["elapsed_ns"] is not None:
        require(hz and row["elapsed_ns"] == ticks * 10**9 // hz, "timer conversion")
    divisor = 4096 if test in ("G05", "G06", "G07", "G08", "G12") else 4
    expected = size // divisor * n * (2 if test == "G11" else 1)
    if test == "G12" and status == "FAIL":
        require(uint(row["accesses"]) and row["accesses"] <= expected
                and row["accesses"] % (size // 4096) == 0, "completed calls")
        return
    require(row["accesses"] == (None if test in ("G09", "G10") else expected), "access count")


def records(lines):
    synthetic = None
    pending = None
    for i, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
            validate(row)
            if synthetic is None:
                synthetic = row["synthetic"]
            require(synthetic == row["synthetic"], "mixed synthetic and guest rows")
            if pending is not None:
                require(row["variant"] == "second" and all(row[k] == pending[k] for k in
                        ("trial", "working_set_bytes", "seed", "run_id", "timer_hz")), "broken G08 pair")
                if row["correctness_status"] == pending["correctness_status"] == "PASS":
                    require(row["checksum"] == pending["checksum"], "G08 mismatch")
                pending = None
            else:
                require(row["variant"] != "second", "orphan G08 result")
                if row["variant"] == "first":
                    pending = row
        except ValueError as exc:
            raise ValueError(f"line {i}: {exc}") from exc
        yield row
    require(pending is None and synthetic is not None, "empty stream or incomplete G08 pair")


if __name__ == "__main__":
    try:
        for path in sys.argv[1:] or ["-"]:
            stream = sys.stdin if path == "-" else open(path, encoding="utf-8")
            with stream:
                print(path, sum(1 for _ in records(stream)), "valid records")
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
