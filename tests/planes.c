/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../tools/runtime/events.h"

extern int dvs_scrub(unsigned char *, size_t, int);
static _Alignas(4096) unsigned char mapping[DMA_BYTES * 2];

int main(void)
{
    memset(mapping,0xaa,sizeof mapping);
    assert(dvs_scrub(NULL,sizeof mapping,1) == -1);
    assert(dvs_scrub(mapping+1,sizeof mapping,1) == -1);
    assert(dvs_scrub(mapping,DMA_BYTES,1) == -1);
    assert(dvs_scrub(mapping,sizeof mapping,2) == -1);
    assert(dvs_scrub(mapping,sizeof mapping,1) == 0);
    for (unsigned i=0; i<DMA_BYTES; ++i)
        assert(mapping[i]==0 && mapping[i+DMA_BYTES]==0xa5);
    for (size_t i=DMA_BYTES; i<sizeof mapping; i+=4096) {
        mapping[i] ^= 1;
        assert(dvs_scrub(mapping,sizeof mapping,0)==-2);
        mapping[i] ^= 1;
    }
    mapping[sizeof mapping-1] ^= 1;
    assert(dvs_scrub(mapping,sizeof mapping,0)==-2);
    mapping[sizeof mapping-1] ^= 1;
    memset(mapping,0xb5,DMA_BYTES);
    assert(!dvs_scrub(mapping,sizeof mapping,0));
    for (unsigned i=0; i<DMA_BYTES; ++i)
        assert(!mapping[i]);
    puts("EXTENT_PASS changed=257 invalid=4");
}
