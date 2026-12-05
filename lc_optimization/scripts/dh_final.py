import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show, R

BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()
assert "g_cycbudget_log2 = 50;" in BASE and "#define FFT_LEAF_LOG 11" in BASE

# ---- final v3 (fast): THP + no-STL + LL10 + CYCB=51 ----
fast = BASE.replace("#define FFT_LEAF_LOG 11", "#define FFT_LEAF_LOG 10")
fast = fast.replace("g_cycbudget_log2 = e ? atoi(e) : 50;", "g_cycbudget_log2 = e ? atoi(e) : 51;")
fast = fast.replace("static int  g_cycbudget_log2 = 50;", "static int  g_cycbudget_log2 = 51;")
# ---- safe variant: same but CYCB=50 ----
safe = BASE.replace("#define FFT_LEAF_LOG 11", "#define FFT_LEAF_LOG 10")

def hdr(txt, kind):
    return ("// " + "=" * 100 + "\n"
            "// DIV_HEX v3 " + kind + "\n"
            "//  " + txt + "\n"
            "// " + "=" * 100 + "\n")

fast = hdr("v2 + 2MiB-multiple huge-page padding + FMG3/FMG4 madvise + libstdc++ removal + FFT_LEAF_LOG 10 + cyclic precision budget 2^51", "FAST (28/28 AC on official points)") + fast
safe = hdr("v2 + 2MiB-multiple huge-page padding + FMG3/FMG4 madvise + libstdc++ removal + FFT_LEAF_LOG 10 (cyclic budget stays 2^50)", "SAFE (cyclic budget 2^50, no precision cliff)") + safe
open(r"E:\lc_boost\deliver\DIV_HEX_v3.cpp", "w", encoding="utf-8").write(fast)
open(r"E:\lc_boost\deliver\DIV_HEX_v3_safe.cpp", "w", encoding="utf-8").write(safe)

c = connect()
for local, tag in [(r"E:\lc_boost\deliver\DIV_HEX_v3.cpp", "v3"), (r"E:\lc_boost\deliver\DIV_HEX_v3_safe.cpp", "v3safe")]:
    s = open(local, encoding="utf-8").read()
    if not build(c, s, f"final_{tag}"):
        print("BUILD FAIL", tag); continue
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in') and 'adv' not in l)
    bad = check(c, f"final_{tag}", cases)
    print(f"final_{tag}: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
# pipe (stdin not a regular file) robustness
for tag in ["v3", "v3safe"]:
    rc, o, e = run(c, f"cd {R} && cat cases_dh/length_ratio_integer_00.in | ./bin/final_{tag} > /tmp/p.txt 2>/dev/null; cmp -s /tmp/p.txt cases_dh/length_ratio_integer_00.out && echo PIPE_OK || echo PIPE_BAD", timeout=900)
    print(tag, o.strip())
c.close()
