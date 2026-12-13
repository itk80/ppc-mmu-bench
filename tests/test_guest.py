#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Build a native oracle with a fake clock. No SDK or external libraries required."""
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "tools"))
from validate import records, validate, TESTS

flags = [os.environ.get("CC", "cc"), "-pthread", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
         "-O2", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]


def check_rejected(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("invalid input accepted")


with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "check"
    subprocess.run(flags + [base / "tests/workload.c", "-o", exe], check=True)
    subprocess.run([exe], check=True)
    subprocess.run(flags + [base / "guest/amigaos4/main.c", "-o", exe], check=True)

    def invoke(*args, fail=0, rc=0):
        proc = subprocess.run([exe, *args], stdout=subprocess.PIPE, text=True,
                              env={**os.environ, "AMB_FAIL_AT": str(fail)})
        assert proc.returncode == rc, (args, proc.returncode)
        return proc.stdout.splitlines()

    for test, spec in TESTS.items():
        size = spec.get("size", 16384)
        n = spec.get("iterations", 3)
        args = ["--test", test, "--size", str(size), "--iterations", str(n),
                "--seed", "4294967295", "--repeat", "2"]
        lines = invoke(*args)
        assert lines == invoke(*args)
        rows = list(records(lines))
        assert len(rows) == (4 if test == "G08" else 2)
        assert all(r["synthetic"] and r["correctness_status"] == spec.get("status", "PASS") for r in rows)
        if "status" in spec:
            continue
        r = rows[0]
        assert r["elapsed_ns"] == 1000000
        words = size // 4
        data = [(0xffffffff ^ 0xa53c91e7) + i * 0x9e3779b9 for i in range(words)]
        if test in ("G01", "G03"):
            expected = sum(data) * n
        elif test in ("G02", "G04"):
            expected = sum(range(words)) + (n-2) * words
        elif test in ("G05", "G08"):
            expected = sum(data[::1024]) * n
        elif test == "G06":
            data[::1024] = [n-2+i for i in range(words // 1024)]
            expected = sum(data)
        elif test == "G07":
            expected = sum(range(0, words, 1024)) * n
        elif test in ("G09", "G10"):
            expected = n
        elif test == "G12":
            pages = size // 4096
            expected = 0xffffffff + n * pages * (pages + 1) // 2
        else:
            expected = sum(data)
        assert r["checksum"] == expected % 2**32, test
        check_rejected(lambda: validate(dict(r, elapsed_ns=1)))
        if test == "G08":
            check_rejected(lambda: list(records(lines[:1])))
        if test != "G12":
            assert list(records(invoke(*args, fail=1)))[0]["correctness_status"] == "SKIP"
    for test in ("G05", "G06", "G07", "G09", "G11"):
        row, = records(invoke("--test", test, "--iterations", "2", fail=2))
        assert row["correctness_status"] == "SKIP" and row["elapsed_ticks"] is None
    for args in ("--test G00", "--test G13", "--size 0", "--iterations -1", "--repeat 0",
                 "--test G08 --iterations 2", "--test G01 --size 8192", "--seed 4294967296",
                 "--size 134221824", "--size 4097", "--size", "--unknown 1"):
        assert not invoke(*args.split(), rc=20)
    output = Path(tmp) / "rows.jsonl"
    assert not invoke("--output", str(output))
    line = output.read_text()
    row, = records([line])
    check_rejected(lambda: list(records([line, json.dumps(dict(row, synthetic=False))])))
    print("PASS 12 workloads, JSONL, CLI, allocation failures and G08 pairing")
    from metrics import derive

    first, second = derive(records(invoke("--test", "G08", "--size", "16384")))
    assert first["value"] == 250000 and second["first_minus_second_ns_per_access"] == 0
    copy, = derive(records(invoke("--test", "G11", "--iterations", "2")))
    assert copy["value"] == 2000 and copy["unit"] == "MiB/s"
    skipped, = derive(records(invoke("--test", "G03", fail=1)))
    assert skipped["value"] is None
    failed, = derive([dict(row, correctness_status="FAIL")])
    assert failed["value"] is None
    for size in json.loads((base / "common/manifest.json").read_text())["sizes"]:
        chase, = records(invoke("--test", "G07", "--size", str(size), "--seed", "0"))
        assert chase["correctness_status"] == "PASS" and chase["accesses"] == size // 4096
    print("PASS 4 KiB to 128 MiB pointer chains, payload rate, paired latency and non-PASS exclusion")

    for test in ("G10", "G12"):
        proc = subprocess.run([exe, "--test", test, "--size", "4096", "--repeat", "7"],
                              env={**os.environ, "AMB_BREAK": "1"}, capture_output=True,
                              text=True, timeout=5)
        assert proc.returncode == 10
        aborted, = records(proc.stdout.splitlines())
        assert aborted["correctness_status"] == "FAIL"
    proc = subprocess.run([exe, "--test", "G10", "--repeat", "10"],
                          env={**os.environ, "AMB_NO_WORKER_PORT": "1"}, capture_output=True,
                          text=True, timeout=5, check=True)
    assert [r["correctness_status"] for r in records(proc.stdout.splitlines())] == ["SKIP"] * 10
    for r in records(invoke("--test", "G10", "--iterations", "256", "--repeat", "3")):
        assert r["checksum"] == 256 and r["correctness_status"] == "PASS"
    for size, status in ((262144, "PASS"), (266240, "UNSUPPORTED")):
        paged, = records(invoke("--test", "G12", "--size", str(size), "--iterations", "7"))
        assert paged["correctness_status"] == status
        if status == "PASS":
            assert paged["accesses"] == 448 and paged["checksum"] == 1 + 2080 * 7
    for test, completed in (("G10", 256), ("G12", 1024)):
        proc = subprocess.run([exe, "--test", test, "--size", "4096", "--iterations", "2050"],
                              env={**os.environ, "AMB_BREAK_AFTER": "1"}, capture_output=True,
                              text=True, timeout=5)
        assert proc.returncode == 10
        partial, = records(proc.stdout.splitlines())
        assert partial["correctness_status"] == "FAIL"
        assert partial["checksum" if test == "G10" else "accesses"] == completed
    print("PASS G10 worker exit, failed startup, G10/G12 break, G12 64 pages and capacity limit")

    symbols = Path(tmp) / "GuestBench.nm"
    names = ["stub_" + "".join(parts) for parts in product("abcd", repeat=3)]
    layout = [f"{i*4096:08x} 00000008 t {name}" for i, name in enumerate(names, 1)]
    for lines, rc in ((layout, 0), (layout[:-1], 1), (layout[:-1] + layout[:1], 1),
                      ([layout[0].replace("00001000", "00001004")] + layout[1:], 1),
                      ([layout[0].replace("00000008", "00000044")] + layout[1:], 1)):
        symbols.write_text("\n".join(lines) + "\n")
        assert subprocess.run(["sh", base / "tools/check-pages.sh", symbols],
                              capture_output=True).returncode == rc
    print("PASS G12 ELF layout checker on valid, missing, duplicate, misaligned and oversized fixtures")
