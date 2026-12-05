"""v6 稳健性验证: 6 组对抗输入, 参考实现 = 在榜原版 bin/mulhex_orig, 逐字节比对。"""
import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
OUT = r"E:\lc_boost\work\adv"
os.makedirs(OUT, exist_ok=True)

cases = {}   # name -> list of (a, b)

# 1) 全 F
N = 1_000_000
cases["allF"] = [("F" * N, "F" * N)]
# 2) 全 0 / 单 digit
cases["zero_digit"] = [("0", "0"), ("0", "F" * 1000), ("1", "1"),
                       ("1", "1" + "0" * 999), ("0", "1")]
# 3) 进位边界 16^k / 16^k-1 (同长 & 不同长)
for k in (1000,):
    p16 = "1" + "0" * k
    m1 = "F" * k
    cases["carry"] = [(p16, p16), (m1, p16), (p16, m1), (m1, m1),
                      (p16 + "F" * 7, m1), ("1" + "0" * (k + 5), m1)]
# 4) 符号组合
S = "A" * 5000
cases["signs"] = [(S, S), ("-" + S, S), ("-" + S, "-" + S), (S, "-" + S),
                  ("0", "-" + S), ("-" + S, "0"), ("-" + "1", "1")]
# 5) 极端不平衡
cases["unbalanced"] = [("F", "A" * 1_600_000), ("A" * 1_600_000, "F"),
                       ("1", "1" * 200_000), ("1" * 200_000, "7")]
# 6) 官方 23 点由 cases_mh 覆盖 (单独跑)

names = list(cases)
for nm in names:
    with open(os.path.join(OUT, nm + ".in"), "w") as f:
        f.write(f"{len(cases[nm])}\n")
        for a, b in cases[nm]:
            f.write(f"{a} {b}\n")

c = mh.connect()
run(c, f"mkdir -p {R}/adv")
for nm in names:
    put(c, os.path.join(OUT, nm + ".in"), f"{R}/adv/{nm}.in")

print("=== 对抗输入: v6 vs 在榜原版 (逐字节) ===")
allok = True
for nm in names:
    cmd = (f"cd {R} && ./bin/mulhex_orig < adv/{nm}.in > /tmp/ref.txt 2>/dev/null; "
           f"./bin/deliver_v6 < adv/{nm}.in > /tmp/got.txt 2>/dev/null; "
           f"cmp -s /tmp/got.txt /tmp/ref.txt && echo OK || echo BAD; "
           f"wc -c < /tmp/ref.txt")
    rc, o, e = run(c, cmd, timeout=1200)
    lines = [l for l in o.split() if l]
    st = lines[0] if lines else "ERR"
    sz = lines[1] if len(lines) > 1 else "?"
    print(f"  {nm:12s} {st}   (ref bytes={sz})")
    if st != "OK":
        allok = False
        rc, o2, e2 = run(c, f"cd {R} && cmp -l /tmp/got.txt /tmp/ref.txt | head -3")
        print("     diff:", o2.strip()[:200])

print("=== 官方 23 点 (deliver_v6) ===")
cs = mh.cases(c)
mh.check(c, "deliver_v6", cs)
print("=== 管道模式 ===")
for case in ["fft_killer_00", "max_max_00", "small_00", "example_00", "zero_00"]:
    rc, o, e = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/deliver_v6 > /tmp/p.txt 2>/dev/null; "
                      f"cmp -s /tmp/p.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD")
    print(f"  {case:16s} {o.strip()}")
print("ALL ADV OK" if allok else "**SOME ADV BAD**")
c.close()
