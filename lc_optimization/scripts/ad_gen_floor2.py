# -*- coding: utf-8 -*-
"""Zero-computation I/O floor probe (v2): mmap input (MAP_POPULATE), touch every cache
line, write 2,800,540 bytes from an 8MB hugepage-backed buffer — same I/O shape as v10."""
probe = r'''#include <cstdint>
#include <cstring>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>

int main(int argc, char **argv) {
    int full = (argc > 1);
    struct stat st;
    if (fstat(STDIN_FILENO, &st) != 0) return 1;
    size_t n = size_t(st.st_size);
    long pg = sysconf(_SC_PAGESIZE);
    // output buffer first, exactly like the real program (8MB + MADV_HUGEPAGE)
    void *ob = mmap(nullptr, 8u << 20, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (ob == MAP_FAILED) return 1;
    madvise(ob, 8u << 20, MADV_HUGEPAGE);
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
    std::memset(ob, '1', 2800540);
    size_t left = 2800540, off = 0;
    const char *q = (const char *)ob;
    while (left) {
        size_t k = left < (1u << 22) ? left : (1u << 22);
        ssize_t w = write(STDOUT_FILENO, q + off, k);
        if (w <= 0) break;
        left -= size_t(w);
        off += size_t(w);
    }
    return cnt == 123456789u ? 1 : 0;
}
'''
open(r"E:\lc_boost\work\adddec_floor.cpp", "w", encoding="latin-1").write(probe)
print("floor v2 written")
