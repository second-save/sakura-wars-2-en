/* Optimal PRS packer: cheapest sequence of literals and copies, found from the end backwards. Returns the packed length. */
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
static u8 *out; static int at, bits, used;
static void bit(int x) { if (bits == 8) { at = used; out[used++] = 0; bits = 0; } out[at] |= x << bits++; }
int prs_pack(const u8 *d, int n, u8 *o) {
    int *cost = malloc((n + 1) * 4), *len = malloc(n * 4), *dist = malloc(n * 4), *prev = malloc(n * 4), *head = malloc(65536 * 4), i, k;
    /* prev[i] = last place before i with the same two bytes */
    memset(head, 255, 65536 * 4);
    for (i = 0; i + 1 < n; i++) { int h = d[i] | d[i + 1] << 8; prev[i] = head[h]; head[h] = i; }
    if (n) prev[n - 1] = -1;
    cost[n] = 0;
    for (i = n - 1; i >= 0; i--) {
        int best = 0, j; cost[i] = cost[i + 1] + 9; len[i] = 1; dist[i] = 0;
        for (j = prev[i]; j >= 0 && i - j <= 8191; j = prev[j]) {
            int s = i - j, m = 2; if (best && i + best < n && d[j + best] != d[i + best]) { if (s > 256 || best >= 5) continue; }
            while (m < 256 && i + m < n && d[j + m] == d[i + m]) m++;
            if (s <= 256) for (k = 2; k <= m && k <= 5; k++) if (cost[i + k] + 12 < cost[i]) { cost[i] = cost[i + k] + 12; len[i] = k; dist[i] = s; }
            if (m > best) {
                for (k = best > 2 ? best + 1 : 3; k <= m; k++) { int c = cost[i + k] + (k <= 9 ? 18 : 26); if (c < cost[i]) { cost[i] = c; len[i] = k; dist[i] = s; } }
                best = m;
            }
            if (best == 256) break;
        }
    }
    out = o; used = 0; bits = 8;
    for (i = 0; i < n; i += len[i]) {
        k = len[i];
        if (k == 1) { bit(1); out[used++] = d[i]; }
        else if (k <= 5 && dist[i] <= 256) { bit(0); bit(0); bit((k - 2) >> 1); bit((k - 2) & 1); out[used++] = 256 - dist[i]; }
        else { int w = (0x2000 - dist[i]) << 3; bit(0); bit(1); if (k <= 9) w |= k - 2; out[used++] = w; out[used++] = w >> 8; if (k > 9) out[used++] = k - 1; }
    }
    bit(0); bit(1); out[used++] = 0; out[used++] = 0;
    free(cost); free(len); free(dist); free(prev); free(head); return used;
}
