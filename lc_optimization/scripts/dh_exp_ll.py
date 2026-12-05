import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect
from dh_lib import build, check, measure, show

BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()
assert "#define FFT_LEAF_LOG 11" in BASE

c = connect()
ref = measure(c, "dh_nostl")
show("nosll LL11", ref)
for ll in [10, 12, 9]:
    s = BASE.replace("#define FFT_LEAF_LOG 11", f"#define FFT_LEAF_LOG {ll}")
    tag = f"dh_ll{ll}_ns"
    if not build(c, s, tag):
        continue
    bad = check(c, tag, ["length_ratio_integer_00", "a_max_b_random_02", "max_00"])
    show(f"LL{ll}", measure(c, tag), ref=ref)
    print("   BAD:", bad, flush=True)
c.close()
