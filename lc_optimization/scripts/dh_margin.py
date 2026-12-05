import sys, math
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, R

SRC = open(r"D:\lc_bench\dh_h51b.cpp", encoding="utf-8").read()
s = SRC
s = s.replace('#include <cstdlib>', '#include <cstdlib>\n#include <cstdio>', 1)
s = s.replace("using u128 = __uint128_t;",
              "using u128 = __uint128_t;\n"
              "static double g_cycworst = 0, g_linworst = 0;\n"
              "struct MarginRep { ~MarginRep() { fprintf(stderr, \"MARGIN cyc_bound_log2=%.2f lin_bound_log2=%.2f\\n\", g_cycworst, g_linworst); } } g_mrep;", 1)
# cyclic: bound = d * 2^(2k-2)
old = "                Lo = L; ko = k; mco = mc; return true;"
new = ("                { double b = (double)(d ? d : 1); b = log2(b) + (double)(2 * k - 2);\n"
       "                  if (b > g_cycworst) g_cycworst = b; }\n" + old)
assert old in s
s = s.replace(old, new, 1)
# linear: bound = lm * 2^(2k)   (linear path stays unbalanced)
old2 = "    F.ts = F.lm >> 1;"
new2 = ("    { double b = log2((double)F.lm) + 2.0 * (double)F.k; if (b > g_linworst) g_linworst = b; }\n" + old2)
assert old2 in s
s = s.replace(old2, new2, 1)
old3 = "    const u32 lm = fft_len_for(u, k);"
if old3 in s:
    s = s.replace(old3, old3 + "\n    { double b = log2((double)lm) + 2.0 * (double)k; if (b > g_linworst) g_linworst = b; }", 1)
else:
    old3 = "    const u32 lm = fft_len_for(u, k);"
    # mul_fft uses fft_len_for directly on next line
    s = s.replace("    const u32 lm = fft_len_for(u, k);", "    const u32 lm = fft_len_for(u, k);\n    { double b = log2((double)lm) + 2.0 * (double)k; if (b > g_linworst) g_linworst = b; }", 1)
s = s.replace("    const u32 lm = fft_len_for(u, F.k);", "    const u32 lm = fft_len_for(u, F.k);\n    { double b = log2((double)lm) + 2.0 * (double)F.k; if (b > g_linworst) g_linworst = b; }")

open(r"D:\lc_bench\dh_margin.cpp", "w", encoding="utf-8").write(s)
c = connect()
print("build", build(c, s, "dh_margin"))
for case in ["length_ratio_integer_00", "length_ratio_integer_01", "length_ratio_integer_03", "length_ratio_integer_04", "a_max_b_random_02", "max_00"]:
    rc, o, e = run(c, f"cd {R} && taskset -c 0 ./bin/dh_margin < cases_dh/{case}.in > /dev/null", timeout=900)
    m = [l for l in e.splitlines() if "MARGIN" in l]
    print(f"{case:28s}", m[0] if m else "?", flush=True)
print()
print("2^53 = 9007199254740992  (double 可精确表示整数的上界)")
print("余量 = 53 - bound_log2  (bit)")
c.close()
