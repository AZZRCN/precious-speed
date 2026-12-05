import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, measure, show

R = "/home/azzr/lc"
BIND = ["length_ratio_integer_00", "length_ratio_integer_01", "a_max_b_random_02"]
BASE = open(r"D:\lc_bench\dh_nostl.cpp", encoding="utf-8").read()
c = connect()


def meas_env(binname, env, cases=BIND, reps=3):
    best = {}
    pre = (" ".join(f"{k}={v}" for k, v in env.items()) + " ") if env else ""
    for case in cases:
        for i in range(reps):
            rc, o, e = run(c, f"cd {R} && {pre}taskset -c 0 perf stat -e cycles -x, -- ./bin/{binname} < cases_dh/{case}.in > /dev/null", timeout=900)
            m = re.search(r"(\d+),,cycles", e)
            if m:
                k = case; best[k] = min(best.get(k, 1 << 62), int(m.group(1)))
    return best


def show2(tag, b, ref=None):
    tot = sum(b.values()); parts = []
    for case in BIND:
        cy = b.get(case); d = ""
        if ref and ref.get(case): d = f"({(cy/ref[case]-1)*100:+.1f}%)"
        parts.append(f"{case[:22]}={cy/1e6:7.2f}M{d}")
    print(f"{tag:16s} " + "  ".join(parts) + f"  SUM={tot/1e6:.2f}M", flush=True)
    return tot


# env knob survey on the current build
ref = meas_env("dh_nostl", {})
show2("default", ref)
for env in [{"CYC": "0"}, {"FMT": "0"}, {"INVCYC": "0"}, {"BZALL": "1"}]:
    show2(str(env), meas_env("dh_nostl", env), ref)

# BZ_CUTOFF scan (compile-time)
for cut in [32, 48, 96, 128]:
    s = BASE.replace("#define BZ_CUTOFF 64", f"#define BZ_CUTOFF {cut}")
    tag = f"dh_cut{cut}"
    if build(c, s, tag):
        bad = check(c, tag, ["length_ratio_integer_00", "a_max_b_random_02"])
        show2(f"BZ_CUTOFF={cut}", meas_env(tag, {}), ref)
        print("   BAD:", bad, flush=True)
c.close()
