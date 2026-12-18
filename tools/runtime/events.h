/* SPDX-License-Identifier: MIT */
#ifndef E850_EVENTS_H
#define E850_EVENTS_H
#include <stddef.h>
#include <stdint.h>

enum { SENSOR_X=960, SENSOR_Y=720, FRAME_X=480, FRAME_Y=360,
       INPUT_X=160, INPUT_Y=120, ROW_BYTES=8192, ROW_COUNT=128,
       DMA_BYTES=ROW_BYTES*ROW_COUNT, PIXELS=FRAME_X*FRAME_Y,
       GRID=INPUT_X*INPUT_Y };
enum metric {
    BUFFERS, ROWS, WORDS, ON, OFF, SUPPORTED, COLUMNS, REFS, SUBS, ENDS,
    FIRST_US, LAST_US, ELAPSED_US, WRAPS, LAST_FRAME, MIN_STEP, MAX_STEP,
    UNANCHORED, BAD_ROW, BAD_WORD, ERROR, METRICS
};
enum decode_result {
    CLEAN, LENGTH, EMPTY_ROW, BAD_TYPE, BAD_COLUMN, BAD_GROUP, BAD_SUB,
    CLOCK_GAP, FRAME_GAP, SYNC_LOST, BAD_PADDING, NO_CLOCK, SINK_FAILED
};

struct stream;
typedef int (*dvs_sink)(const struct stream *, uint64_t, void *);
size_t dvs_size(void);
void dvs_init(struct stream *);
int dvs_band(struct stream *, unsigned);
int dvs_preview(struct stream *, unsigned);
int dvs_fast_view(struct stream *);
int dvs_collect(unsigned, const unsigned char *, const unsigned char *, unsigned char *, unsigned char *);
void dvs_bind(struct stream *, dvs_sink, void *);
void dvs_clear(struct stream *);
int dvs_feed(struct stream *, const unsigned char *, size_t);
const uint64_t *dvs_metrics(const struct stream *);
const unsigned char *dvs_map(const struct stream *);
const uint32_t *dvs_grid(const struct stream *);
void dvs_rgb(const unsigned char *, unsigned char *);
#endif
