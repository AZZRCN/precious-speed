import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show, R

BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()
assert "static int  g_cycbudget_log2 = 50;" in BASE

c = connect()
for tag, ll, cycb in [("dh_v3c51", 11, 51), ("dh_c51l10", 10, 51)]:
    s = BASE.replace("static int  g_cycbudget_log2 = 50;", f"static int  g_cycbudget_log2 = {cycb};")
    if ll != 11:
        s = s.replace("#define FFT_LEAF_LOG 11", f"#define FFT_LEAF_LOG {ll}")
    if not build(c, s, tag):
        continue
    # full 28-point byte-exact check
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in'))
    bad = check(c, tag, cases)
    print(f"{tag}: {len(cases)-len(bad)}/{len(cases)} AC  bad={bad}", flush=True)
c.close()
