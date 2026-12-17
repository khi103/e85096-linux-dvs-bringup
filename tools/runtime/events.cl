/* SPDX-License-Identifier: MIT */
/* Each work item owns three bytes. Exact integer reference in events.c. */
__kernel void polarity(__global const uchar *src, __global uchar *rgb)
{
    const int width = 480, height = 360;
    const int x = (int)get_global_id(0), y = (int)get_global_id(1);
    if (x >= width || y >= height)
        return;
    const int i = y * width + x;
    const uint flags = src[i];
    uint n = 0;
    if (flags && !(flags & 4u)) {
        for (int dy = -1; dy <= 1; ++dy)
            for (int dx = -1; dx <= 1; ++dx)
                if ((uint)(x+dx) < (uint)width && (uint)(y+dy) < (uint)height)
                    n += src[i+dy*width+dx] != 0;
    }
    uint scale = flags & 4u ? 4u : n >= 3 ? 2u : 1u;
    uint on = (flags & 1u) != 0;
    uint off = (flags & 2u) != 0;
    rgb[3*i]   = (uchar)(9  + scale*(off ? 60 : 7*on));
    rgb[3*i+1] = (uchar)(21 + scale*(on ? 53 : 22*off));
    rgb[3*i+2] = (uchar)(34 + scale*(on ? 47 : 14*off));
}
