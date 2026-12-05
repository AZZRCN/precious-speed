// ADD_HEX FLOOR PROBE -- intentionally WRONG output.
// Purpose: measure judge-side floor = process start + read 3.5MB + write ~2.24MB,
// with zero parsing / formatting. Will be WA; only its TIME is meaningful.
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>

static char out_[9u << 20];

int main() {
    struct stat st;
    const char* in = nullptr;
    size_t len = 0;
    long pg = 4096;
    if (fstat(0, &st) == 0 && S_ISREG(st.st_mode) && st.st_size > 0) {
        len = (size_t)st.st_size;
        pg = sysconf(_SC_PAGESIZE);
        char* res = (char*)mmap(nullptr, len + 2 * (size_t)pg, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (res != (char*)-1) {
            void* m = mmap(res + pg, len, PROT_READ, MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, 0, 0);
            if (m != (void*)-1) in = res + pg;
        }
    }
    if (!in) {  // fallback: pipe
        size_t n = 0;
        for (;;) { ssize_t r = read(0, out_ + n, sizeof(out_) - n); if (r <= 0) break; n += (size_t)r; }
        len = n;
    }
    // touch the whole input (page-in cost is part of the floor)
    volatile uint64_t acc = 0;
    if (in) for (size_t i = 0; i < len; i += 64) acc += (unsigned char)in[i];
    // produce roughly the same number of output bytes as the real program (~2/3 of input)
    size_t on = len / 3 * 2;
    if (on > sizeof(out_)) on = sizeof(out_);
    memset(out_, '0', on);
    size_t off = 0;
    while (off < on) { ssize_t w = write(1, out_ + off, on - off); if (w <= 0) break; off += (size_t)w; }
    return (int)(acc & 1);
}
