import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_rf")
s = open(r"E:\lc_boost\work\md_v6.cpp", encoding="utf-8").read()
# 全局累加器
s = s.replace("#include <cstdint>",
              "#include <cstdint>\n#include <x86intrin.h>\n"
              "static unsigned long long g_scan=0, g_alloc=0, g_construct=0, g_rfc=0;", 1)
OLD = """    void readFromCursor(UnsignedInteger& value) {
        const char* start = iCursor;"""
NEW = """    void readFromCursor(UnsignedInteger& value) {
        const unsigned long long _t0 = __rdtsc();
        const char* start = iCursor;"""
assert OLD in s
s = s.replace(OLD, NEW, 1)
OLD2 = """                value.construct(start, stringLength), ++iCursor;
                return;"""
NEW2 = """                const unsigned long long _t2 = __rdtsc();
                value.construct(start, stringLength), ++iCursor;
                const unsigned long long _t3 = __rdtsc();
                g_construct += _t3 - _t2; g_rfc += _t3 - _t0;
                return;"""
assert OLD2 in s
s = s.replace(OLD2, NEW2, 1)
OLD3 = """            const std::uint32_t stringLength = std::uint32_t((iCursor += __builtin_ctzll(data) / int(sizeof(std::uint64_t))) - start);"""
NEW3 = """            const unsigned long long _t1 = __rdtsc();
            g_scan += _t1 - _t0;
            const std::uint32_t stringLength = std::uint32_t((iCursor += __builtin_ctzll(data) / int(sizeof(std::uint64_t))) - start);"""
assert OLD3 in s
s = s.replace(OLD3, NEW3, 1)
i = s.rstrip().rfind("return 0;")
s = s[:i] + ('fprintf(stderr, "RFC total=%llu  scan=%llu  construct=%llu  alloc+other=%llu\\n",'
             ' g_rfc, g_scan, g_construct, g_rfc - g_scan - g_construct);\n    ') + s[i:]
open(r"E:\lc_boost\work\md_rf.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_rf.cpp", f"{R}/src/md_rf.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_rf src/md_rf.cpp 2>&1 | grep -E "error" | head -4; ls bin/md_rf 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-120:])
if "BUILD_OK" in o:
    print(run(c, f"cd {R} && for cs in max_max_06 fft_killer_01; do echo -n \"$cs: \"; ./bin/md_rf < cases_md/$cs.in > /dev/null; done 2>&1 | grep -E 'RFC|:' | head -6")[1][:400])
c.close()
