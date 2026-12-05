#!/usr/bin/env python3
"""Independent Python big-int oracle for the adversarial groups + output size audit."""
import os
import sys

D = "/tmp/adv"
groups = ["g1", "g2", "g3", "g4", "g5", "g6", "g7"]


def oracle(path):
    with open(path, "rb") as f:
        lines = f.read().split(b"\n")
    T = int(lines[0])
    out = []
    for i in range(1, T + 1):
        a, b = lines[i].split(b" ")
        v = int(a, 16) + int(b, 16)
        if v == 0:
            out.append("0")
        else:
            s = format(v, "X")
            if v < 0:
                s = "-" + format(-v, "X")
            out.append(s)
    return ("\n".join(out) + "\n").encode()


bad = 0
for g in groups:
    inp = "%s/%s.in" % (D, g)
    exp = oracle(inp)
    row = [g, "oracle=%d" % len(exp)]
    for b in ("v31", "orig_addhex"):
        for mode in ("file", "pipe"):
            p = "%s/%s.%s.%s.out" % (D, g, b, mode)
            if not os.path.exists(p):
                row.append("%s/%s MISSING" % (b, mode))
                bad += 1
                continue
            got = open(p, "rb").read()
            row.append("%s/%s %s" % (b, mode, "OK" if got == exp else "DIFF"))
            if got != exp:
                bad += 1
                n = min(len(got), len(exp))
                i = next((j for j in range(n) if got[j] != exp[j]), n)
                print("  %s %s firstdiff@%d (len %d vs %d)" % (b, mode, i, len(got), len(exp)))
                print("   exp: %r" % exp[max(0, i - 30):i + 30])
                print("   got: %r" % got[max(0, i - 30):i + 30])
    print("  ".join(row))

print("ORACLE ALL OK" if bad == 0 else "ORACLE FAILURES: %d" % bad)
sys.exit(0 if bad == 0 else 1)
