#!/usr/bin/env python3
# DIV_HEX v4 稳健性扫描：六组输入，逐字节对比 参考实现(final_v3safe, CYCB=50 非平衡)
import os, sys, random, hashlib, subprocess

R = "/home/azzr/lc"
D = "/home/azzr/lc/rb"
os.makedirs(D, exist_ok=True)
random.seed(20261205)

def hexrand(n):
    return "".join(random.choice("0123456789ABCDEF") for _ in range(n)) if n <= 200000 else \
           "".join(random.choices("0123456789ABCDEF", k=n))

def pw(k):      return "1" + "0" * k                      # 16^k
def pw_m(k):    return "F" * k                            # 16^k - 1
def pw_p(k):    return "1" + "0" * (k - 1) + "1" if k >= 1 else "2"   # 16^k + 1

def dyadic(nhex, k, minus=False):
    Dg = (nhex * 4 + k - 1) // k
    base = (1 << (k * Dg)) - 1
    d = (1 << (k - 1)) - (1 if minus else 0)
    N = (base // ((1 << k) - 1)) * d
    return format(N, "x").zfill(nhex)

cases = []   # (group, name, A, B)
def add(g, name, a, b): cases.append((g, name, a, b))

# ---- G1 全 F 族 ----
add("G1", "F1066666/F533333", "F" * 1066666, "F" * 533333)
add("G1", "F1000000/F_rand400000", "F" * 1000000, hexrand(400000))
add("G1", "F800000/F3", "F" * 800000, "F" * 3)
add("G1", "F500000/F250000", "F" * 500000, "F" * 250000)
add("G1", "F12000/F_rand7777", "F" * 12000, hexrand(7777))

# ---- G2 全 0 / 除数 1 / 被除数 < 除数 ----
add("G2", "0/1", "0", "1")
add("G2", "0/F100", "0", "F" * 100)
add("G2", "0/F1000000", "0", "F" * 1000000)
add("G2", "small/1", hexrand(1000000), "1")
add("G2", "A<B_1v2", "1", "2")
add("G2", "A<B_eq_len", hexrand(500000), None)   # 下面单独构造更大 B
add("G2", "leading_zeros", "0000" + hexrand(300000), "0" * 3 + hexrand(150000))
add("G2", "B_1_A_huge", "F" * 1600000, "7")

# ---- G3 进位边界 ----
for (k, m) in [(1000, 500), (266666, 133333), (100000, 100000)]:
    for an, A in [("16^k", pw(k)), ("16^k-1", pw_m(k)), ("16^k+1", pw_p(k))]:
        for bn, B in [("16^m", pw(m)), ("16^m-1", pw_m(m))]:
            add("G3", f"{an}/{bn}_k{k}_m{m}", A, B)
add("G3", "1/1", "1", "1")
add("G3", "16^k/1_big", pw(1200000), "2")

# ---- G4 符号组合 (题目域: A>=0, B>0; 这里只验证与参考实现行为一致) ----
add("G4", "pos/pos", hexrand(400000), hexrand(200000))
add("G4", "zero/pos", "0", hexrand(200000))
add("G4", "pos/one", hexrand(400000), "1")
add("G4", "neg/pos", "-" + hexrand(300000), hexrand(150000))
add("G4", "pos/neg", hexrand(300000), "-" + hexrand(150000))
add("G4", "neg/neg", "-" + hexrand(300000), "-" + hexrand(150000))
add("G4", "minus_zero", "-0", "1")

# ---- G5 极端不平衡 ----
add("G5", "1600000/1", hexrand(1600000), "3")
add("G5", "1600000/800000", hexrand(1600000), hexrand(800000))
add("G5", "800000/1600000", hexrand(800000), "F" + hexrand(1599999))
add("G5", "1600000/F1600000", hexrand(1600000), "F" * 1600000)

# ---- G6 dyadic worst-case ----
for k in (14, 15, 16, 17, 18):
    for (la, lb) in [(1066666, 533333), (1200000, 400000), (40000, 20000), (3000, 1500)]:
        add("G6", f"plus_k{k}_{la}/{lb}", dyadic(la, k, False), dyadic(lb, k, False))
        add("G6", f"minus_k{k}_{la}/{lb}", dyadic(la, k, True), dyadic(lb, k, True))

# 修掉占位
fx = []
for (g, n, a, b) in cases:
    if b is None:
        b = "F" + hexrand(499999)
        n = "A<B_eq_len"
    fx.append((g, n, a, b))
cases = fx

def w(name, a, b):
    p = os.path.join(D, name + ".in")
    with open(p, "w") as f:
        f.write("1\n" + a + " " + b + "\n")
    return p, os.path.getsize(p)

BINS = ["v4final", "final_v3safe"]
have_orig = os.path.exists(f"{R}/bin/divhex_orig")
if have_orig: BINS.append("divhex_orig")

def run(b, p, out):
    with open(p, "rb") as fi, open(out, "wb") as fo:
        r = subprocess.run([f"{R}/bin/{b}"], stdin=fi, stdout=fo, stderr=subprocess.DEVNULL, timeout=300)
    return r.returncode

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()

fails = []
total_bytes = 0
print(f"reference = final_v3safe ; bins = {BINS}", flush=True)
for (g, name, a, b) in cases:
    p, sz = w("t", a, b)
    total_bytes += sz
    ref = None; row = {}
    ok = True
    for bn in BINS:
        o = f"/tmp/rb_{bn}.out"
        rc = run(bn, p, o)
        m = md5(o)
        row[bn] = (rc, m, os.path.getsize(o))
        if ref is None: ref = (rc, m, os.path.getsize(o))
        elif (rc, m) != (ref[0], ref[1]):
            ok = False
    status = "OK  " if ok else "DIFF"
    if not ok: fails.append((g, name, row))
    print(f"{status} {g:3s} {name:32s} insz={sz:9d} " +
          " ".join(f"{bn}:rc={row[bn][0]},out={row[bn][2]},{row[bn][1][:8]}" for bn in BINS), flush=True)

print()
print("TOTAL cases:", len(cases), " input bytes:", total_bytes)
if fails:
    print("!!! FAILURES:", len(fails))
    for f in fails:
        print("  ", f[0], f[1], f[2])
else:
    print("ALL GROUPS IDENTICAL (byte-exact)")
