/* The executable is linked to the same AArch64 library as the bundle. */
#include "../tools/runtime/events.h"
#include <stdio.h>
#include <stdlib.h>
int dvs_digit(const uint32_t *, size_t, float *);

int main(void)
{
    static uint32_t grid[2*GRID];
    float v[12];
    if (dvs_digit(NULL, sizeof grid, v)!=-1 || dvs_digit(grid, sizeof grid-1, v)!=-1 ||
        dvs_digit(grid, sizeof grid, NULL)!=-1 || dvs_digit(grid, sizeof grid, v)!=0) return 2;
    for (size_t j=0;j<2*GRID;j++) grid[j]=UINT32_MAX;
    if (dvs_digit(grid, sizeof grid, v)!=0) return 3;
    while (1) {
        size_t n=fread(grid,1,sizeof grid,stdin);
        if (!n && feof(stdin)) break;
        if (n!=sizeof grid) return 4;
        int found=dvs_digit(grid,sizeof grid,v);
        if (found!=0 && found!=1) return 5;
        if (printf("%d %.5f %.5f %.0f %.0f %.0f\n",found,v[0],v[1],v[2],v[3],v[4])<0) return 6;
    }
    return fflush(stdout)!=0;
}
