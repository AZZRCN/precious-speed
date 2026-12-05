import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show, R

BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()
BASE = BASE.replace("static int  g_cycbudget_log2 = 50;", "static int  g_cycbudget_log2 = 51;")
assert "g_cycbudget_log2 = 51;" in BASE

c = connect()
for ll in [9, 12]:
    s = BASE.replace("#define FFT_LEAF_LOG 11", f"#define FFT_LEAF_LOG {ll}")
    build(c, s, f"dh_c51l{ll}")

names = ["DIV_HEX_v2", "dh_c51l9", "dh_c51l10", "dh_v3c51", "dh_c51l12", "aus_divhex"]
res = {}
for n in names:
    res[n] = measure(c, n, reps=5)
    show(n, res[n])
c.close()
