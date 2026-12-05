src = open(r"D:\lc_bench\mulhex_ll10.cpp", encoding="utf-8").read()

# add includes
assert "#include <sys/mman.h>" in src or "madvise" in src
if "#include <sys/stat.h>" not in src:
    src = src.replace("#include <unistd.h>", "#include <unistd.h>\n#include <sys/stat.h>\n#include <sys/mman.h>", 1)

old = """    int len = 0;
    for (;;) {
        long r = read(0, inbuf + len, INCAP - len);
        if (r <= 0) break;
        len += (int)r;
    }
    std::memset(inbuf + len, 0, 96);
    inbuf[len] = '\\n';

    const char* p = inbuf;
    while (*p < '0') ++p;"""
new = """    int len = 0;
    const char* p = inbuf;
#if defined(__linux__)
    {
        struct stat stx;
        if (fstat(0, &stx) == 0 && S_ISREG(stx.st_mode) && stx.st_size > 0) {
            size_t nn = (size_t)stx.st_size;
            long pg = sysconf(_SC_PAGESIZE);
            char* res = (char*)mmap(nullptr, nn + 2 * (size_t)pg, PROT_READ | PROT_WRITE,
                                    MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (res != MAP_FAILED) {
                void* mm = mmap(res + pg, nn, PROT_READ, MAP_PRIVATE | MAP_FIXED, 0, 0);
                if (mm != MAP_FAILED) {
                    std::memcpy(res + pg - 128, res + pg, 128);
                    p = res + pg;
                    len = (int)nn;
                } else {
                    munmap(res, nn + 2 * (size_t)pg);
                }
            }
        }
    }
#endif
    if (p == inbuf) {
        for (;;) {
            long r = read(0, inbuf + len, INCAP - len);
            if (r <= 0) break;
            len += (int)r;
        }
        std::memset(inbuf + len, 0, 96);
        inbuf[len] = '\\n';
    }
    while (*p < '0') ++p;"""
assert old in src, "read loop not found"
src = src.replace(old, new)
open(r"D:\lc_bench\mulhex_mmap.cpp", "w", encoding="utf-8").write(src)
print("mulhex_mmap written")
