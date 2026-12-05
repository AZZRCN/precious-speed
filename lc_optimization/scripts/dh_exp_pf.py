import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect
from dh_lib import build, check, measure, show

BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()


def allrep(s, marker, prefix):
    parts = s.split(marker)
    return (prefix + marker).join(parts)


def variant(pf_prefix):
    s = BASE
    markers = [
        # bf2Fwd
        """        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d t2 = cmul4(_mm256_loadu_pd((const double*)(p + bs)), W0, W0s);""",
        # bf2FwdOne
        """        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d t2 = _mm256_loadu_pd((const double*)(p + bs));""",
        # bf2Inv / bf2InvOne
        """        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d x2 = _mm256_loadu_pd((const double*)(p + bs));""",
    ]
    n = 0
    for m in markers:
        n += s.count(m)
        s = allrep(s, m, pf_prefix)
    print("prefetch inserted at", n, "loops")
    return s


PF = """        __builtin_prefetch((const char*)(p + 32), 1, 3);
        __builtin_prefetch((const char*)(p + bs + 32), 1, 3);
"""

c = connect()
for tag, src in [("dh_pf2", variant(PF))]:
    if build(c, src, tag):
        bad = check(c, tag, ["length_ratio_integer_00", "a_max_b_random_02", "max_00", "medium_02"])
        print(tag, "BAD:", bad)
        ref = measure(c, "dh_nostl")
        show("dh_nostl", ref)
        show(tag, measure(c, tag), ref=ref)
c.close()
