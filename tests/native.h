// SPDX-License-Identifier: MPL-2.0
/* Deterministic clock for checking the output protocol. No host speed measurements. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static FILE *output;
static unsigned allocations;
static uint64_t ticks(void)
{
    static uint64_t clock;
    clock += 1000;
    return clock;
}
static void *allocate(uint32_t bytes)
{
    void *p = NULL;
    ++allocations;
    if (getenv("AMB_FAIL_AT") && atoi(getenv("AMB_FAIL_AT")) == (int)allocations) return NULL;
    return posix_memalign(&p, 4096, bytes) ? NULL : p;
}
static void release(void *p) { free(p); }
static int write_line(const char *line, unsigned length)
{
    return fwrite(line, 1, length, output) == length;
}
