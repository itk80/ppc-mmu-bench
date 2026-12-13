// SPDX-License-Identifier: MPL-2.0
#include <assert.h>
#include "native.h"
#include "../common/workload.h"

int main(void)
{
    uint32_t v[64], same[64], other[64];
    shuffle(v, 64, 0);
    shuffle(same, 64, 0);
    shuffle(other, 64, 1);
    assert(!memcmp(v, same, sizeof(v)) && memcmp(v, other, sizeof(v)));
    uint64_t seen = 0;
    for (unsigned i = 0; i < 64; ++i) {
        assert(v[i] < 64);
        seen |= UINT64_C(1) << v[i];
    }
    assert(seen == UINT64_MAX);
    struct workload w = {7, PAGE * 64, 0, 3, allocate(PAGE * 64), v};
    assert(w.data);
    uint32_t expected = prepare(&w), index = 0;
    for (unsigned i = 0; i < 64; ++i) {
        assert(index < 64 * STRIDE && index % STRIDE == 0);
        assert(seen & (UINT64_C(1) << (index / STRIDE)));
        seen &= ~(UINT64_C(1) << (index / STRIDE));
        index = w.data[index];
    }
    assert(!seen && !index);
    assert(!strcmp(measure(&w, expected).status, "PASS"));
    w.data[0] = 0;
    assert(!strcmp(measure(&w, expected).status, "FAIL"));
    w.id = 5;
    expected = prepare(&w);
    w.data[STRIDE]++;
    assert(!strcmp(measure(&w, expected).status, "FAIL"));
    release(w.data);
    output = stdout;
    return !write_line("PASS cycle and corruption checks\n", 33);
}
