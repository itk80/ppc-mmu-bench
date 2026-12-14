# Results

[Polska wersja](README.pl.md)

Three machines, the same twelve tests, medians of 10 trials. Every trial passed its own data check.
All three ran AmigaOS 4.1 on an Amiga 1200.

| Test | What it measures | Blizzard PPC<br>real card | Pi 4<br>AmiPi603 0.2.0 | Pi 5<br>AmiPi603 dev (pi5ppc25) | Better |
|---|---|---:|---:|---:|---|
| **G01** | **Reading** one 4 KiB page over and over: raw cached access | 14.2 ns | 1.67 ns | 0.77 ns | lower |
| **G02** | **Writing** one 4 KiB page over and over | 19.0 ns | 2.62 ns | 2.69 ns | lower |
| **G03** | **Reading** a 4 MiB buffer front to back: memory bandwidth | 57 MiB/s | 2,017 MiB/s | 4,984 MiB/s | higher |
| **G04** | **Writing** a 4 MiB buffer: write bandwidth | 39 MiB/s | 1,342 MiB/s | 1,422 MiB/s | higher |
| **G05** | **Reading** one word from every page of 32 MiB in random order: each access needs a new address translation (TLB) | 1,314 ns | 41 ns | 40 ns | lower |
| **G06** | As G05, but **writing** | 1,340 ns | 57 ns | 89 ns | lower |
| **G07** | **Pointer chase** across 32 MiB of pages: each read gives the next address, so nothing can be guessed ahead; pure translation-miss cost | 1,241 ns | 178 ns | 129 ns | lower |
| **G08** | **First and second pass** over the same 32 MiB of pages: cold versus warm translations | 1,221 / 1,221 ns | 36 / 25 ns | 45 / 33 ns | lower |
| **G09** | One memory **allocation and release** by the OS (`AllocVecTagList` + `FreeVec`) | 98.9 µs | 109.0 µs | 33.4 µs | lower |
| **G10** | **Task switch**: a message to a second task and the reply back; kernel, interrupt and exception work | 29.7 µs | 50.5 µs | 20.2 µs | lower |
| **G11** | **Copying** between two 4 MiB buffers | 23 MiB/s | 1,411 MiB/s | 1,338 MiB/s | higher |
| **G12** | **Calls into code spread over 64 pages**: instruction translation and cache | 439 ns | 254 ns | 91 ns | lower |

ns: nanosecond (10⁻⁹ s); µs: microsecond (10⁻⁶ s).

**In one sentence:** the emulated machines are many times faster than the real card at memory work
(G01–G08, G11, G12), but the Pi 4 is slower than the real card at task switching (G10) and about level at
memory allocation (G09) — the tests dominated by exceptions, interrupts and processor mode changes,
which are the most expensive parts to emulate. The Pi 5 build is faster than the real card in every test.

## Machines

| Column | Hardware | Software | Data |
|---|---|---|---|
| Blizzard PPC | Amiga 1200 with a Blizzard PPC card, real PowerPC 603e; timebase 15.0049 MHz | AmigaOS 4.1; GuestBenchGUI, Full sweep | [blizzard-ppc.jsonl](blizzard-ppc.jsonl) |
| Pi 4 | Amiga 1200, PiStorm32-lite, Raspberry Pi 4 | [AmiPi603](https://github.com/itk80/AmiPi603) 0.2.0 firmware configuration (unchanged in 0.2.1): emulated Blizzard PPC with 603e, software TLB 128 MiB data / 16 MiB code; AmigaOS 4.1 FE Update 3; GuestBench (Shell), same sweep | [amipi603-0.2-pi4.jsonl](amipi603-0.2-pi4.jsonl) |
| Pi 5 | Amiga 1200, PiStorm32-lite, Raspberry Pi 5 (2 GB, Active Cooler) | AmiPi603 development build pi5ppc25 (not released): software TLB 256 MiB data / 16 MiB code; AmigaOS 4.1 FE Update 3, Workbench 1920×1080; GuestBenchGUI, Full sweep | [amipi603-dev-pi5.jsonl](amipi603-dev-pi5.jsonl) |

The Blizzard PPC's clock rate, memory and AmigaOS update level were not recorded with the results.
One run per machine; boot-to-boot variation is largest in G09.

## Reproduce the table

```sh
python3 tools/compare.py "Blizzard PPC=results/blizzard-ppc.jsonl" \
    "Pi 4=results/amipi603-0.2-pi4.jsonl" "Pi 5=results/amipi603-dev-pi5.jsonl"
```

Add your own machine with one more `"Name=file.jsonl"` argument. Results from other real PowerPC
machines (CyberStorm PPC, Blizzard 604e, AmigaOne, X1000, X5000, Sam) are welcome in the issue tracker.
