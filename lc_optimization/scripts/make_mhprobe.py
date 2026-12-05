import re, sys

src = open(r"E:\lc_boost\deliver\MUL_HEX_v2.cpp", encoding="utf-8").read()

# 1) print FFT geometry inside mul_fft
anchor = "    const bool deep = (path == 2) && ts > (1u << FFT_LEAF_LOG);"
assert anchor in src
src = src.replace(anchor, anchor + '''
    fprintf(stderr, "[fft] na=%d nb=%d u=%zu k=%d lm=%u ts=%u path=%d deep=%d\\n",
            na, nb, u, k, lm, ts, path, (int)deep);''', 1)

# 2) after each multiplication, dump peak RSS
anchor2 = "        out = emit(out, Rr, ma + mb, neg);"
assert anchor2 in src
src = src.replace(anchor2, anchor2 + '''
        {
            FILE* f = fopen("/proc/self/status", "r"); char lb[256];
            while (f && fgets(lb, sizeof lb, f)) if (!strncmp(lb, "VmHWM:", 6) || !strncmp(lb, "VmRSS:", 6)) fputs(lb, stderr);
            if (f) fclose(f);
            f = fopen(/proc/self/smaps_rollup, r);
            while (f && fgets(lb, sizeof lb, f)) if (!strncmp(lb, Rss:, 4) || !strncmp(lb, AnonHugePages:, 14) || !strncmp(lb, FilePmdMapped:, 14)) fputs(lb, stderr);
            if (f) fclose(f);
        }''', 1)

# 3) getrusage at exit
anchor3 = "    long off = 0, n = out - outbuf;"
assert anchor3 in src
src = src.replace(anchor3, '''    { struct rusage ru; getrusage(RUSAGE_SELF, &ru);
      fprintf(stderr, "[ru] minflt=%ld majflt=%ld utime=%ldus stime=%ldus\\n",
              ru.ru_minflt, ru.ru_majflt,
              ru.ru_utime.tv_sec * 1000000L + ru.ru_utime.tv_usec,
              ru.ru_stime.tv_sec * 1000000L + ru.ru_stime.tv_usec); }
''' + anchor3, 1)

# need snprintf/strncmp -> cstdio already via cstring; add
src = src.replace('#include <cstring>', '#include <cstring>\n#include <cstdio>\n#include <sys/resource.h>', 1)

open(r"E:\lc_boost\work\mhprobe.cpp", "w", encoding="utf-8").write(src)
print("wrote mhprobe.cpp")
