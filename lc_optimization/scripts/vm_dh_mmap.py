import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

src = open(r"E:\precious_speed\BEST_20260913\DIV HEX.CPP", encoding="utf-8").read()
if "#include <sys/stat.h>" not in src:
    src = src.replace("#include <sys/mman.h>", "#include <sys/mman.h>\n#include <sys/stat.h>", 1)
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
assert old in src
new = """    int len = 0;
    const char* p = inbuf;
#if defined(__linux__)
    { struct stat stx;
      if (fstat(0, &stx) == 0 && S_ISREG(stx.st_mode) && stx.st_size > 0) {
        size_t nn = (size_t)stx.st_size; long pg = sysconf(_SC_PAGESIZE);
        char* res = (char*)mmap(nullptr, nn + 2 * (size_t)pg, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (res != MAP_FAILED) {
            void* mm = mmap(res + pg, nn, PROT_READ, MAP_PRIVATE | MAP_FIXED, 0, 0);
            if (mm != MAP_FAILED) { std::memcpy(res + pg - 128, res + pg, 128); p = res + pg; len = (int)nn; }
            else munmap(res, nn + 2 * (size_t)pg);
        }
      } }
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
src = src.replace(old, new)
open(r"D:\lc_bench\divhex_mmap.cpp", "w", encoding="utf-8").write(src)
print("written")

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp(); sftp.put(r"D:\lc_bench\divhex_mmap.cpp", f"{R}/src/divhex_mmap.cpp"); sftp.close()
rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/divhex_mmap src/divhex_mmap.cpp 2>/dev/null; ls bin/divhex_mmap 2>/dev/null || echo NOBIN", timeout=900)
print(out.strip())
bad = []
for case in ["length_ratio_integer_00", "a_max_b_random_02", "burnikel_ziegler_bound_02", "max_00", "small_00", "example_00"]:
    rc, o, e = run(c, f"cd {R} && ./bin/divhex_mmap < cases_dh/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dh/{case}.out && echo OK || echo BAD", timeout=900)
    if o.strip().splitlines()[-1] != "OK":
        bad.append(case)
print("BAD:", bad)
for n in ["divhex_orig", "divhex_mmap"]:
    best = {}
    for case in ["length_ratio_integer_00", "length_ratio_integer_01"]:
        for i in range(3):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{n} < cases_dh/{case}.in > /dev/null", timeout=900)
            for line in e.splitlines():
                pp = line.split(",")
                if len(pp) >= 3 and pp[0].isdigit():
                    best[case] = min(best.get(case, 1 << 62), int(pp[0]))
    print(f"{n:14s} lri00={best.get('length_ratio_integer_00',0):>12,d} lri01={best.get('length_ratio_integer_01',0):>12,d}", flush=True)
c.close()
