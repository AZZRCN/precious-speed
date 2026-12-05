import sys, random
sys.set_int_max_str_digits(2000000)
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
random.seed(20261205)

# ---- 生成 116 组对抗用例（十进制乘法的边缘）----
cases = []
N = 116
def add(a, b):
    cases.append((str(a), str(b)))

edges = [
    (0, 0), (0, 1), (1, 0), (1, 1), (0, 10**18), (10**18, 0),
    (10**18 - 1, 10**18 - 1), (10**18, 10**18), (10**18 + 1, 10**18 + 1),
    (999999999999999999, 999999999999999999),
    (10**8 - 1, 10**8 - 1), (10**8, 10**8), (10**8 + 1, 10**8 + 1),
    (10**16, 10**16), (2**64, 2**64), (2**64 - 1, 2**64 - 1),
]
for a, b in edges:
    add(a, b)
# 前导零
add("0000001", "0000002")
add("000000000000000000000", "000000000000000000000")
# 位数边界（1..17 位 × 1..17 位）
for la in (1, 2, 3, 7, 8, 9, 15, 16, 17):
    for lb in (1, 8, 9, 16, 17):
        a = random.randrange(10**(la-1) if la > 1 else 1, 10**la)
        b = random.randrange(10**(lb-1) if lb > 1 else 1, 10**lb)
        add(a, b)
# 大数 × 小数、大数 × 大数（触发 FFT 不同路径）
big = 10**199000 - 1
add(big, 1)
add(big, big)
add(10**150000 + 12345, 98765)
add(10**120000 + 7, 10**120000 + 11)
add(2**300000, 2**7)
add(10**90000, 10**90000)
# 全 9 / 全 1 / 交替
add(int("9" * 1000), int("9" * 1000))
add(int("1" * 1000), int("1" * 1000))
add(int("90" * 500), int("09" * 500))
add(int("5" * 4999), int("5" * 5001))
# 1024 位（FFT 边界）
add(int("7" * 1024), int("3" * 1024))
add(int("8" * 1023), int("9" * 1023))
# 随机填充到 116
while len(cases) < N:
    la = random.choice([1, 2, 5, 8, 9, 16, 17, 20, 100, 1000, 5000, 20000])
    lb = random.choice([1, 2, 5, 8, 9, 16, 17, 20, 100, 1000, 5000, 20000])
    a = random.randrange(1, 10**la)
    b = random.randrange(1, 10**lb)
    add(a, b)

lines = [str(len(cases))]
expect = []
for a, b in cases:
    lines.append(f"{a} {b}")
    expect.append(str(int(a) * int(b)))
inp = "\n".join(lines) + "\n"
open(r"E:\lc_boost\work\adv_md.in", "w", encoding="utf-8").write(inp)
open(r"E:\lc_boost\work\adv_md.expected", "w", encoding="utf-8").write("\n".join(expect) + "\n")
print(f"cases={len(cases)} input={len(inp)/1e6:.2f}MB")
put(c, r"E:\lc_boost\work\adv_md.in", f"{R}/adv_md.in")
put(c, r"E:\lc_boost\work\adv_md.expected", f"{R}/adv_md.expected")
for b in ["deliver_dec_v13", "deliver_dec_v6", "dd_base"]:
    rc, o, e = run(c, f"cd {R} && ./bin/{b} < adv_md.in > /tmp/{b}.out 2>/dev/null; echo rc=$?; wc -c < /tmp/{b}.out", timeout=600)
    print(f"  {b}: {o.strip().replace(chr(10),' ')[:60]}")
print("--- 对比 ---")
print(run(c, f"cd {R} && echo -n 'v13 vs 期望(oracle): '; cmp -s /tmp/deliver_dec_v13.out adv_md.expected && echo SAME || echo DIFF; "
             f"echo -n 'v13 vs v6: '; cmp -s /tmp/deliver_dec_v13.out /tmp/deliver_dec_v6.out && echo SAME || echo DIFF; "
             f"echo -n 'v13 vs 原件: '; cmp -s /tmp/deliver_dec_v13.out /tmp/dd_base.out && echo SAME || echo DIFF; "
             f"echo -n 'v6 vs 期望: '; cmp -s /tmp/deliver_dec_v6.out adv_md.expected && echo SAME || echo DIFF")[1].strip()[:400])
c.close()
