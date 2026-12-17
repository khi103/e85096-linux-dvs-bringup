/* SPDX-License-Identifier: MIT */
/* Read a synthetic stream and independent per-window oracle through stdin only. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../tools/runtime/events.h"

static unsigned char block[DMA_BYTES];
static uint64_t windows;

static void compare(const void *p, size_t bytes)
{
    static unsigned char expected[PIXELS];
    assert(bytes <= sizeof expected);
    assert(fread(expected, 1, bytes, stdin) == bytes);
    assert(memcmp(p, expected, bytes) == 0);
}

static void planes(const struct stream *s)
{
    compare(dvs_map(s), PIXELS);
    compare(dvs_grid(s), 2 * GRID * sizeof(uint32_t));
}

static int window(const struct stream *s, uint64_t edge, void *unused)
{
    (void)unused;
    assert(edge == ++windows * 60000);
    compare(&edge, sizeof edge);
    planes(s);
    return 0;
}

int main(void)
{
    struct stream *s = malloc(dvs_size());
    assert(s != NULL);
    dvs_init(s);
    dvs_bind(s, window, NULL);
    uint64_t buffers;
    assert(fread(&buffers, sizeof buffers, 1, stdin) == 1 && buffers >= 16 && buffers <= 64);
    for (uint64_t i = 0; i < buffers; ++i) {
        assert(fread(block, 1, sizeof block, stdin) == sizeof block);
        assert(dvs_feed(s, block, sizeof block) == CLEAN);
        planes(s);
        compare(dvs_metrics(s), METRICS * sizeof(uint64_t));
    }
    assert(getchar() == EOF && feof(stdin) && !ferror(stdin) && windows > 0);
    printf("ARM_STREAM_PASS buffers=%llu windows=%llu\n",
           (unsigned long long)buffers, (unsigned long long)windows);
    free(s);
    return 0;
}
