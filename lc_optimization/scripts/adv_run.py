#!/usr/bin/env python3
"""Run v31 vs orig_addhex on adversarial groups + official cases, both modes."""
import os
import subprocess
import sys

R = "/home/azzr/lc"
D = "/tmp/adv"
BINS = ["v31", "orig_addhex"]


def run_one(binname, path, mode, outpath, errpath):
    with open(path, "rb") as fin, open(outpath, "wb") as fout, open(errpath, "wb") as ferr:
        if mode == "file":
            p = subprocess.run([R + "/bin/" + binname], stdin=fin, stdout=fout,
                               stderr=ferr, timeout=600)
        else:  # pipe: feed via a pipe (cat-like), so mmap of stdin fails
            cat = subprocess.Popen(["cat", path], stdout=subprocess.PIPE)
            p = subprocess.run([R + "/bin/" + binname], stdin=cat.stdout, stdout=fout,
                               stderr=ferr, timeout=600)
            cat.stdout.close()
            cat.wait()
    return p.returncode


def check(name, path, mode):
    res = []
    for b in BINS:
        o = "%s/%s.%s.%s.out" % (D, name, b, mode)
        e = "%s/%s.%s.%s.err" % (D, name, b, mode)
        rc = run_one(b, path, mode, o, e)
        res.append((b, rc, o))
    (b0, rc0, o0), (b1, rc1, o1) = res
    d0 = open(o0, "rb").read()
    d1 = open(o1, "rb").read()
    ok = (rc0 == rc1 == 0) and (d0 == d1)
    if not ok:
        # locate first diff
        n = min(len(d0), len(d1))
        i = next((j for j in range(n) if d0[j] != d1[j]), n)
        print("FAIL %-10s mode=%-4s rc=%d/%d len=%d/%d firstdiff=%d" %
              (name, mode, rc0, rc1, len(d0), len(d1), i))
        print("   orig: %r" % d0[max(0, i - 40):i + 40])
        print("   v31 : %r" % d1[max(0, i - 40):i + 40])
    return ok


def main():
    tests = []
    for g in ["g1", "g2", "g3", "g4", "g5", "g6", "g7"]:
        p = "%s/%s.in" % (D, g)
        if os.path.exists(p):
            tests.append((g, p))
    cases = sorted(x for x in os.listdir(R + "/cases") if x.endswith(".in"))
    for c in cases:
        tests.append(("case:" + c[:-3], R + "/cases/" + c))

    allok = True
    nrun = 0
    for name, path in tests:
        for mode in ("file", "pipe"):
            ok = check(name, path, mode)
            nrun += 1
            if not ok:
                allok = False
                print("STOP at %s (%s)" % (name, mode))
                return 1
    print("ALL PASS: %d runs (%d inputs x 2 modes)" % (nrun, len(tests)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
