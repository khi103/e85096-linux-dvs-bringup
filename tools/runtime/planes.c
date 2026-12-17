/* SPDX-License-Identifier: MIT */
/* Use only with our own page-aligned, double-sized cached DMA heap mapping,
 * within DMA_BUF_IOCTL_SYNC and after DQBUF. Never touch a queued buffer.
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "events.h"

int dvs_scrub(unsigned char *data, size_t bytes, int first)
{
    if (bytes != 2*DMA_BYTES || !data || ((uintptr_t)data & 4095u) || (first != 0 && first != 1))
        return -1;
    unsigned char *guard = data+DMA_BYTES;
    if (first) {
        memset(guard, 0xa5, DMA_BYTES);
    } else {
        uint64_t diff = 0;
        for (size_t i=0; i<DMA_BYTES; i+=sizeof(uint64_t)) {
            uint64_t block;
            memcpy(&block, guard+i, sizeof block);
            diff |= block ^ UINT64_C(0xa5a5a5a5a5a5a5a5);
        }
        if (diff)
            return -2;
    }
    memset(data, 0, DMA_BYTES);
#ifdef __aarch64__
    /* Pablo unmaps at dequeue. The following remap may discard dirty lines. */
    uint64_t ctr;
    __asm__ volatile("mrs %0, ctr_el0" : "=r"(ctr));
    unsigned stride = 4U << ((ctr>>16)&15);
    if (stride < 16 || stride > 256)
        return -3;
    for (size_t i=0; i<bytes; i+=stride)
        __asm__ volatile("dc civac, %0" :: "r"(data+i) : "memory");
    __asm__ volatile("dsb sy" ::: "memory");
#endif
    return 0;
}
