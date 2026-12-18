/* Convert a decoded 180 x 320 phone frame to a binary sensor at a chosen pose.
 * A difference from the last optical sample generates ON or OFF counts.
 * This is a geometric simulation, not a camera noise model. */
#include "../tools/runtime/events.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static uint8_t previous[SENSOR_X*SENSOR_Y];
void clear_scene(void) { memset(previous,0,sizeof previous); }
void show_card(const uint8_t *frame,uint32_t *counts,int scale,int dx,int dy,int roll,int flip)
{
    for(int y=0;y<SENSOR_Y;y++){
        int j=y-SENSOR_Y/2-dy;
        for(int x=0;x<SENSOR_X;x++) {
            int i=x-SENSOR_X/2-dx;
            int a=(100*i+roll*j)/scale, b=(100*j-roll*i)/scale;
            if(flip&1) a=-a;
            if(flip&2) b=-b;
            a+=90; b+=160;
            int index=y*SENSOR_X+x;
            unsigned cur=(unsigned)a<180 && (unsigned)b<320 && frame[b*180+a]>127;
            if(cur!=previous[index]){
                counts[(cur?0:GRID)+(y/6)*INPUT_X+x/6]++;
                previous[index]=cur;
            }
        }
    }
}
