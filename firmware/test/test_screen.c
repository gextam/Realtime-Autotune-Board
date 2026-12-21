/* Renders the display code on a PC: writes test/out/screen_N.pbm (open with any image viewer). */
#include <stdio.h>
#include "screen.h"

static void save(const char *dir, int n)
{
    char path[512];
    snprintf(path, sizeof path, "%s/screen_%d.pbm", dir, n);
    FILE *f = fopen(path, "w");
    if (!f) return;
    fprintf(f, "P1\n128 64\n");
    for (int y = 0; y < 64; y++) {
        for (int x = 0; x < 128; x++) fputc((screen_fb[(y >> 3) * 128 + x] >> (y & 7)) & 1 ? '1' : '0', f);
        fputc('\n', f);
    }
    fclose(f);
}

int main(int argc, char **argv)
{
    const char *dir = argc > 1 ? argv[1] : "test/out";
    screen_t a = { 1, 1, 0, 1, 0, 70, -23, -14, 30, "Scale: Major" };
    screen_t b = { 1, 1, 0, 0, 1, 57, 4, -2, 42, "Speed: instant" };
    screen_t c = { 0, 0, 0, 0, 0, -1, 0, -48, 0, "48V phantom: off" };
    screen_t d = { 0, 1, 1, 0, 0, -1, 0, -60, 65, "CPU 12%  faults 0" };
    screen_draw(&a); save(dir, 1);
    screen_draw(&b); save(dir, 2);
    screen_draw(&c); save(dir, 3);
    screen_draw(&d); save(dir, 4);
    printf("display: 4 test screens written\n");
    return 0;
}
