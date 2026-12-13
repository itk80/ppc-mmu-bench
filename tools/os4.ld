/* SPDX-License-Identifier: MPL-2.0 */
/* Layout of AmigaOS 4 executables: static ELF at 0x01000000 with relocations kept (--emit-relocs) */
ENTRY(_start)
SECTIONS
{
  . = 0x01000000 + SIZEOF_HEADERS;
  .text   : { *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  . = ALIGN(0x10000);
  .data   : { *(.data .data.*) *(.sdata .sdata.*) }
  .bss    : { *(.sbss .sbss.*) *(.bss .bss.*) *(COMMON) }
  /DISCARD/ : { *(.eh_frame) *(.note*) *(.comment) *(.gnu.attributes) }
}
