#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Build GuestBench (Shell) and GuestBenchGUI (Workbench) for AmigaOS 4.1 with a stock PowerPC GCC.
#   SDK=<AmigaOS 4 SDK folder with base/Include/include_h and newlib-53.87/newlib/include> sh tools/build.sh
#   Optional: CC (default powerpc-linux-gnu-gcc-15), LD, NM, OBJDUMP, OUT (default build).
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
: "${SDK:?set SDK to your AmigaOS 4 SDK folder}"
CC=${CC:-powerpc-linux-gnu-gcc-15}
LD=${LD:-powerpc-linux-gnu-ld}
NM=${NM:-powerpc-linux-gnu-nm}
READELF=${READELF:-powerpc-linux-gnu-readelf}
OUT=${OUT:-"$ROOT/build"}
mkdir -p "$OUT"
build() {
    "$CC" -std=gnu11 -O2 -Wall -Wextra -Werror -mcpu=603e -msdata=none \
        -ffreestanding -fno-builtin -fno-pic -fno-pie -fno-stack-protector \
        -fno-tree-loop-distribute-patterns -fno-asynchronous-unwind-tables \
        -DAMB_OS4 -D__amigaos4__ -DSD_EXPLICIT_SELF -U__linux__ \
        -isystem "$SDK/base/Include/include_h" -isystem "$SDK/newlib-53.87/newlib/include" \
        -c "$ROOT/guest/amigaos4/$1.c" -o "$OUT/$2.o"
    "$LD" -m elf32ppc -static --emit-relocs -T "$ROOT/tools/os4.ld" \
        "$OUT/$2.o" "$("$CC" -print-libgcc-file-name)" -o "$OUT/$2"
    "$NM" -n -S "$OUT/$2" > "$OUT/$2.nm"
    sh "$ROOT/tools/check-pages.sh" "$OUT/$2.nm"
    # The AmigaOS 4 ELF loader stops at the PC-relative relocations of libgcc's PIC helpers
    # (.got2, R_PPC_REL16): the program then starts with half of its addresses unrelocated.
    if "$READELF" -S -W "$OUT/$2" | grep -q '\.got2' || "$READELF" -r -W "$OUT/$2" | grep -q 'R_PPC_REL16' \
       || grep -q -E ' __(float|fix)[a-z]*$' "$OUT/$2.nm"; then
        echo "$2: links libgcc PIC float helpers, which AmigaOS 4 cannot load" >&2; exit 1
    fi
}
build main GuestBench
build gui GuestBenchGUI
cp "$ROOT/guest/amigaos4/GuestBenchGUI.info" "$OUT/"
(cd "$OUT" && sha256sum GuestBench GuestBenchGUI GuestBenchGUI.info 2>/dev/null || shasum -a 256 GuestBench GuestBenchGUI GuestBenchGUI.info)
