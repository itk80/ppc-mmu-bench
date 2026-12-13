#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Exercise the actual GUI worker, then compare its export with the CLI oracle."""
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "tools"))
from cases import CASES
from validate import records

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    gui, cli = out / "worker", out / "cli"
    flags = ["cc", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-O2", "-pthread",
             "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(flags + [base / "tests/gui_runner.c", "-o", gui], check=True)
    subprocess.run(flags + [base / "guest/amigaos4/main.c", "-o", cli], check=True)
    export = out / "gui.jsonl"
    plan = subprocess.check_output([gui, export], text=True, timeout=30)
    assert [tuple(map(int, row.split())) for row in plan.splitlines()] == [
        (int(test[1:]), size, n, 41, 10) for test, size, n in CASES]
    rows = list(records(export.read_text().splitlines()))
    assert len(rows) == 39 and len({r["run_id"] for r in rows}) == 12
    for i in range(1, 13):
        test = f"G{i:02}"
        result = subprocess.check_output([cli, "--test", test, "--size", "4096", "--repeat", "3",
                                          "--iterations", "1" if i == 8 else "2", "--seed", "4294967295"],
                                         text=True)
        assert [dict(r, run_id=None) for r in rows if r["test_id"] == test] == list(records(result.splitlines()))
    print("PASS 14 Full settings, Quick boundary cases, calibration retry, quartiles and mid-trial Stop")
    print("PASS 39 GUI JSONL rows validated, all 12 workloads match CLI fields and G08 pairing")

icon = (base / "guest/amigaos4/GuestBenchGUI.info").read_bytes()
assert icon == runpy.run_path(str(base / "tools/make-gui-icon.py"))["tool_icon"]()
assert icon[:4] == bytes.fromhex("e3100001") and icon[48] == 3
w, h, depth = struct.unpack_from(">HHH", icon, 82)
assert len(icon) == 98 + 2 * ((w+15)//16) * h * depth
print("PASS Workbench tool icon header, image planes and reproducible bytes")
