#!/usr/bin/env python3
"""Adversarial robustness scan: generate 7 groups for ADD_HEX v31 vs orig_addhex."""
import os
import sys

D = "/tmp/adv"
os.makedirs(D, exist_ok=True)
F = "F"


def Fn(n):
    return F * n


def write_group(name, cases):
    path = "%s/%s.in" % (D, name)
    with open(path, "wb") as f:
        f.write(str(len(cases)).encode() + b"\n")
        for a, b in cases:
            f.write(a.encode() + b" " + b.encode() + b"\n")
    return path, len(cases)


groups = {}

# ---- G1: all-F family (1.6M-digit operands)
groups["g1"] = [
    (Fn(1600000), Fn(1600000)),
    (Fn(1600000), "1"),
    ("1", Fn(1600000)),
]

# ---- G2: carry chains
g2 = []
ks = [1, 2, 3, 15, 16, 17, 18, 31, 32, 33, 63, 64, 65, 100, 255, 256, 257,
      1000, 4095, 4096, 4097, 65535, 65536, 65537]
for k in ks:
    g2.append((Fn(k), "1"))        # (16^k - 1) + 1 = 1 followed by k zeros
    g2.append((Fn(k), Fn(k)))      # 2*16^k - 2
    g2.append(("1" + "0" * k, "-1"))   # 16^k - 1 via subtraction
g2.append((Fn(1600000), "1"))
g2.append((Fn(1600000), Fn(1600000)))
g2.append(("1" + "0" * 800000, "-1"))
groups["g2"] = g2

# ---- G3: signs
A100 = "A" * 100
B99 = "B" * 99
groups["g3"] = [
    (A100, B99),
    (A100, "-" + B99),
    (B99, "-" + A100),
    (A100, "-" + A100),
    ("-" + A100, "-" + B99),
    ("-" + A100, "-" + A100),
    ("-" + B99, "-" + A100),
    ("-" + A100, A100),
    ("-0", "0"),
    ("-0", "5"),
    ("0", "-0"),
    ("-5", "-5"),
    ("-5", "5"),
    ("-1", "1"),
    ("-F", "1"),
    ("-" + Fn(1600000), Fn(1600000)),
    ("-" + Fn(600000), "-" + Fn(600000)),
    ("-" + Fn(600000), "1"),
    ("1", "-" + Fn(600000)),
    ("-" + Fn(600000), "-1"),
    ("-" + Fn(600000), Fn(600000)),
]

# ---- G4: extreme imbalance (1 vs 1.6M)
groups["g4"] = [
    ("1", Fn(1600000)),
    (Fn(1600000), "1"),
    ("1", "1"),
    ("F", Fn(1600000)),
    ("-" + "1", "-" + Fn(1600000)),
    (Fn(400000), "0"),
]

# ---- G5: leading zeros / single zero
groups["g5"] = [
    ("0", "0"),
    ("0", Fn(1000)),
    (Fn(1000), "0"),
    ("00", "0"),
    ("000", "000"),
    ("0000ABC", "000DEF"),
    ("00000000000000000001", "1"),
    ("-" + "0005", "3"),
    ("0", "-" + Fn(1000)),
    ("-" + Fn(1000), "0"),
    ("0" * 100, "0" * 100),
    ("00F", "0000000000000000000000000000F"),
]

# ---- G6: 16/17/18/19 digit boundary
g6 = []
for la in (16, 17, 18, 19):
    for lb in (16, 17, 18, 19):
        g6.append((Fn(la), Fn(lb)))                              # max + max (carry)
        g6.append((Fn(la), "1"))                                 # max + 1
        g6.append(("1" + "0" * (la - 1), "-1"))                  # 16^(la-1) - 1
        g6.append(("8" + "0" * (la - 1), "8" + "0" * (lb - 1)))  # exact doubling
        g6.append((Fn(la - 1) + "0", Fn(lb - 1) + "1"))
groups["g6"] = g6

# ---- G7: mixed state machine (one big T over all families)
g7 = []
g7 += groups["g5"]
g7 += groups["g6"]
g7 += groups["g3"][:10]
g7 += [("1", Fn(500000)), (Fn(500000), "1"), (Fn(300000), Fn(300000))]
g7 += groups["g5"][:4]
g7 += [("-" + "F" * 1600000, "1"), ("1", "-" + "F" * 1600000)]
groups["g7"] = g7

big = 8500000
ok = True
for name in ["g1", "g2", "g3", "g4", "g5", "g6", "g7"]:
    cases = groups[name]
    path, n = write_group(name, cases)
    sz = os.path.getsize(path)
    print("%s: %d cases, %.2f MB" % (name, n, sz / 1048576.0))
    if sz >= big:
        print("  !! too big")
        ok = False
print("GEN OK" if ok else "GEN TOO BIG")

