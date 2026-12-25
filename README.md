# ppc-mmu-bench

> **This repository is archived.** The benchmark is now part of
> [AmiPi603](https://github.com/itk80/AmiPi603), where it continues as PiBench (Workbench) and GuestBench (Shell)
> and ships with the AmiPi603 programs from the release after 0.4.0. What is here stays as version 0.1.0.

A small benchmark for AmigaOS 4.1 that measures what a PowerPC system spends on memory access,
address translation (MMU/TLB), memory allocation, task switching and code spread over many pages.
It was written to compare emulated PowerPC machines with each other and with real PowerPC hardware.
Every test checks its own result, so a fast but wrong run is reported as a failure, not as a score.

Two programs, the same tests:

- **GuestBench** — Shell command, one test per call, results as JSON Lines.
- **GuestBenchGUI** — Workbench program (ReAction): pick a test or run the *Quick* or *Full sweep*
  presets, watch per-trial results with median, IQR and range, stop a run, save results as JSON Lines.

Both run as ordinary user programs: no supervisor mode, no MMU changes, no installed handlers.

## Tests

One *iteration* is the unit the timing is divided by; *working set* is the buffer size (multiple of 4 KiB, up to 128 MiB).

| ID | What one iteration does | Unit |
|---|---|---|
| G01 / G02 | Read / write the 1024 words of one 4 KiB page | ns per access |
| G03 / G04 | Read / write the whole buffer, 32-bit words | MiB/s |
| G05 / G06 | Read / write one word per page, pages in a fixed random order | ns per access |
| G07 | Pointer chase, one word per page; each read gives the next address | ns per access |
| G08 | Two single passes of one word per page over the same buffer (first vs. second touch) | ns per access |
| G09 | One `AllocVecTagList` + `FreeVec` pair (cost includes the OS) | ns per pair |
| G10 | One message round trip to a second task and back | ns per pair |
| G11 | Copy between two buffers of the working-set size | MiB/s |
| G12 | Calls into 64 code entries placed on 64 different pages | ns per call |

G05–G08 are the address translation tests: once the pages of the working set no longer fit in the
TLB, every access pays for a translation miss. Run G07 over 4, 16, 32, 64 and 128 MiB to see where
that happens on your machine.

**Comparing different kinds of systems.** On a system without a guest MMU (for example PowerPC code
running in user mode under WarpOS or another environment that maps memory flat) G05–G08 do not
measure a TLB at all. Compare those only between systems of the same kind. G01–G04, G11, G12, G09
and G10 compare across all systems.

## Running

Copy `GuestBench`, `GuestBenchGUI` and `GuestBenchGUI.info` from the release archive to the Amiga
(for example `RAM:`).

Shell:

```
GuestBench --test G07 --size 33554432 --iterations 40 --seed 41 --repeat 10 --output RAM:g07.jsonl
```

Options come in pairs: `--test G01`…`G12`, `--size` bytes (multiple of 4096, at most 134217728),
`--iterations` 1–100000000, `--seed` 0–4294967295, `--repeat` 1–10000, `--output` a new file name
(without it, results go to the Shell). Exit code 10 means a failed check, 20 an argument or I/O error.
Choose `--iterations` so that one trial lasts at least half a second; G08 always uses one.

Workbench: double-click `GuestBenchGUI`. *Quick* (G01, and G07 at 16 and 32 MiB, three trials each) takes a few minutes; *Full sweep* runs every
test with 10 trials and raises the iteration count until each trial lasts at least 0.5 s
(about half an hour). *Save JSONL* writes all completed trials.

For a fair comparison: same benchmark build (see the SHA-256 in the release), a cold start of the
machine, no other load, at least 10 trials; report the median and the IQR.

## Reading results

Each line is one trial with the test, sizes, iteration and access counts, elapsed timebase ticks,
the timebase frequency reported by the OS, the checksum and `correctness_status`. On a computer:

```sh
python3 tools/validate.py results.jsonl    # schema and consistency checks
python3 tools/metrics.py < results.jsonl   # ns per access, MiB/s, ns per pair or call, per trial
```

Timing uses the PowerPC timebase and the frequency the OS reports (`GCIT_TimeBaseSpeed`). On an
emulator, check that this frequency is right before trusting absolute numbers: time a long run
against a clock outside the machine.

## Published results

[Blizzard PPC, Raspberry Pi 4 and Raspberry Pi 5 compared](results/README.md) ([po polsku](results/README.pl.md)).
`tools/compare.py` puts any number of result files side by side.

## Building

Needs the AmigaOS 4 SDK (from Hyperion Entertainment) and a stock PowerPC cross GCC with binutils
(tested with `powerpc-linux-gnu-gcc-15`):

```sh
SDK=/path/to/os4sdk sh tools/build.sh
```

The script builds both programs into `build/` and refuses images that link libgcc's position-independent
floating-point helpers: the AmigaOS 4 ELF loader does not apply their relocations, and such a program
fails at start-up with unrelocated addresses.

Host tests of the workloads and of the GUI logic (Python 3, a C compiler with AddressSanitizer):

```sh
python3 tests/test_guest.py
python3 tests/test_gui.py
```

## Licence

MPL-2.0, see [LICENSE](LICENSE). The AmigaOS 4 SDK is not included.
