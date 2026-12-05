# -*- coding: utf-8 -*-
"""Zero-computation I/O floor probe: mmap the input, touch every cache line, write the
same number of output bytes as the real run.  Nothing is parsed or computed."""
probe = r'''#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>

static char obuf[1 << 22];

int main(int argc, char **argv) {
    int full = (argc > 1);              // full byte scan vs 64B stride
    struct stat st;
    if (fstat(STDIN_FILENO, &st) != 0) return 1;
    size_t n = size_t(st.st_size);
    long pg = sysconf(_SC_PAGESIZE);
    char *res = (char *)mmap(nullptr, n + 2 * size_t(pg), PROT_READ | PROT_WRITE,
                             MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (res == MAP_FAILED) return 1;
    void *fm = mmap(res + pg, n, PROT_READ, MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, STDIN_FILENO, 0);
    if (fm == MAP_FAILED) return 1;
    const char *p = res + pg;
    size_t cnt = 0;
    if (full) {
        for (size_t i = 0; i < n; ++i) cnt += (p[i] == '\n');
    } else {
        for (size_t i = 0; i < n; i += 64) cnt += (p[i] == '\n');
    }
    std::memset(obuf, '1', sizeof obuf);
    size_t left = size_t(2800540), off = 0;      // small_00 real output size
    while (left) {
        size_t k = left < sizeof obuf ? left : sizeof obuf;
        ssize_t w = write(STDOUT_FILENO, obuf, k);
        if (w <= 0) break;
        left -= size_t(w);
        off += size_t(w);
    }
    return cnt == 123456789u ? 1 : 0;
}
'''
open(r"E:\lc_boost\work\adddec_floor.cpp", "w", encoding="latin-1").write(probe)
print("floor probe written")
