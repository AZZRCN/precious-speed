import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, R

BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()
BASE = BASE.replace('g_cycbudget_log2 = e ? atoi(e) : 50;', 'g_cycbudget_log2 = e ? atoi(e) : 51;')
BASE = BASE.replace('static int  g_cycbudget_log2 = 50;', 'static int  g_cycbudget_log2 = 51;')
BASE = BASE.replace('#define FFT_LEAF_LOG 11', '#define FFT_LEAF_LOG 10')
BASE = BASE.replace('#include <cstdlib>', '#include <cstdlib>\n#include <cstdio>', 1)
OLD = "                Lo = L; ko = k; mco = mc; return true;"
assert OLD in BASE
NEW = ('                if (getenv("PCYC")) fprintf(stderr, "PCYC n=%d L=%u k=%d mc=%d d=%zu budget=%d\\n", n, L, k, mc, d, g_cycbudget_log2);\n' + OLD)
BASE = BASE.replace(OLD, NEW, 1)
open(r"D:\lc_bench\dh_pcyc.cpp", "w", encoding="utf-8").write(BASE)

c = connect()
if not build(c, BASE, "dh_pcyc"):
    c.close(); sys.exit(1)
for case in ["length_ratio_integer_00", "a_max_b_random_02"]:
    for budget in ["50", "51"]:
        rc, o, e = run(c, f"cd {R} && PCYC=1 CYCB={budget} ./bin/dh_pcyc < cases_dh/{case}.in > /dev/null 2>/tmp/pc.txt; sort /tmp/pc.txt | uniq -c | sort -rn | head -12", timeout=900)
        print(f"== {case} CYCB={budget}")
        print(o)
c.close()
