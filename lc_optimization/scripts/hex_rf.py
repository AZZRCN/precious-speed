import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/hex_rf")
s = open(r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", encoding="utf-8").read()
s = s.replace("#include <stdint.h>",
              "#include <stdint.h>\n#include <x86intrin.h>\n"
              "static unsigned long long g_split=0,g_fft=0,g_merge=0,g_emit=0,g_mulfft=0;", 1)
if "#include <x86intrin.h>" not in s:
    s = s.replace("#include <immintrin.h>", "#include <immintrin.h>\n#include <x86intrin.h>", 1)
    s = s.replace("#include <immintrin.h>", "#include <immintrin.h>", 1)
# 全局累加器（保证存在）
if "g_split" not in s:
    s = "#include <x86intrin.h>\nstatic unsigned long long g_split=0,g_fft=0,g_merge=0,g_emit=0,g_mulfft=0;\n" + s

# mul_fft 入口
i = s.index("static void mul_fft(const u64* a, int na")
j = s.index("{", i) + 1
s = s[:j] + "\n    const unsigned long long _mf0 = __rdtsc();" + s[j:]

# split 结束（path==3 之前）
A = "    if (path == 3) {"
assert A in s
s = s.replace(A, "    { const unsigned long long _t = __rdtsc(); g_split += _t - _mf0; g_fft -= _t; }\n" + A, 1)

# FFT 结束（merge_b2 之前）
B = "    merge_b2(c, FB, u, k);"
assert B in s
s = s.replace(B, "    { const unsigned long long _t = __rdtsc(); g_fft += _t; g_merge -= _t; }\n" + B, 1)
# merge 结束（mul_fft 结尾的 }）
s = s.replace("    merge_b2(c, FB, u, k);\n}", "    merge_b2(c, FB, u, k);\n    { const unsigned long long _t = __rdtsc(); g_merge += _t; g_mulfft += _t - _mf0; }\n}", 1)

# main 里的 emit + flush
C = "    if (mb <= 48) { mul_bf(pa, ma, pb, mb, Rr); emit(out, Rr, ma + mb, neg); }"
D = "    else { mul_fft(pa, ma, pb, mb, AB); emit(out, AB, ma + mb, neg); }"
assert C in s and D in s
s = s.replace(C, "    { const unsigned long long _e0 = __rdtsc();\n" + C, 1)
s = s.replace(D, "    else { const unsigned long long _e0 = __rdtsc(); mul_fft(pa, ma, pb, mb, AB); emit(out, AB, ma + mb, neg); g_emit += __rdtsc() - _e0; }", 1)
s = s.replace(C + "\n", "", 1)  # 去掉原行（已并入下面）
# 重新加回 mb<=48 分支
s = s.replace("    { const unsigned long long _e0 = __rdtsc();\n", "    { const unsigned long long _e0 = __rdtsc();\n    if (mb <= 48) { mul_bf(pa, ma, pb, mb, Rr); emit(out, Rr, ma + mb, neg); g_emit += __rdtsc() - _e0; }\n", 1)
E = "    oflush(out);"
assert E in s
s = s.replace(E, "    { const unsigned long long _f0 = __rdtsc(); oflush(out); g_emit += __rdtsc() - _f0; }", 1)
# 结尾打印
k = s.rstrip().rfind("return 0;")
s = s[:k] + ('fprintf(stderr, "PHASE split=%llu fft=%llu merge=%llu emit=%llu mulfft_total=%llu\\n",'
             ' g_split, g_fft, g_merge, g_emit, g_mulfft);\n    ') + s[k:]
open(r"E:\lc_boost\work\hex_rf.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\hex_rf.cpp", f"{R}/src/hex_rf.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/hex_rf src/hex_rf.cpp 2>&1 | grep -E "error" | head -5; ls bin/hex_rf 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-250:])
if "BUILD_OK" in o:
    print(run(c, f"cd {R} && for cs in fft_killer_00 max_max_00; do echo \"== $cs\"; ./bin/hex_rf < cases_mh/$cs.in > /dev/null; done 2>&1 | grep -E 'PHASE|==' | head -8")[1][:500])
c.close()
