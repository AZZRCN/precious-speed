#!/usr/bin/env python3
"""ADD_DEC: v2 vs reference binary, both IO modes, + Python big-int oracle."""
import os
import subprocess
import sys

sys.set_int_max_str_digits(0)

R = "/home/azzr/lc"
D = "/tmp/advd"
BINS = ["v2", "adddec_orig"]
GROUPS = ["g1", "g2", "g3", "g4", "g5", "g6", "g7"]


def run_one(binname, path, mode, outp, errp):
    with open(path, "rb") as fin, open(outp, "wb") as fout, open(errp, "wb") as ferr:
        if mode == "file":
            p = subprocess.run([R + "/bin/" + binname], stdin=fin, stdout=fout,
                               stderr=ferr, timeout=1200)
        else:
            cat = subprocess.Popen(["cat", path], stdout=subprocess.PIPE)
            p = subprocess.run([R + "/bin/" + binname], stdin=cat.stdout, stdout=fout,
                               stderr=ferr, timeout=1200)
            cat.stdout.close()
            cat.wait()
    return p.returncode


def oracle(path, out_path):
    with open(path, "rb") as f:
        lines = f.read().split(b"\n")
    T = int(lines[0])
    out = []
    for i in range(1, T + 1):
        a, b = lines[i].split(b" ")
        v = int(a) + int(b)
        out.append("0" if v == 0 else (("-" if v < 0 else "") + str(abs(v))))
    with open(out_path, "wb") as f:
        f.write(("\n".join(out) + "\n").encode())


bad = 0
nrun = 0
for gname in GROUPS:
    inp = "%s/%s.in" % (D, gname)
    oexp = "%s/%s.oracle.out" % (D, gname)
    oracle(inp, oexp)
    exp = open(oexp, "rb").read()
    for b in BINS:
        for mode in ("file", "pipe"):
            outp = "%s/%s.%s.%s.out" % (D, gname, b, mode)
            errp = "%s/%s.%s.%s.err" % (D, gname, b, mode)
            rc = run_one(b, inp, mode, outp, errp)
            got = open(outp, "rb").read()
            nrun += 1
            status = "OK" if (rc == 0 and got == exp) else "MISMATCH"
            if status != "OK":
                bad += 1
                n = min(len(got), len(exp))
                i = next((j for j in range(n) if got[j] != exp[j]), n)
                print("  %s %s %s rc=%d len=%d/%d firstdiff=%d" % (gname, b, mode, rc, len(got), len(exp), i))

# official 22 cases, both modes, both binaries
cases = sorted(x[:-3] for x in os.listdir(R + "/cases_ad") if x.endswith(".in"))
for cse in cases:
    inp = "%s/cases_ad/%s.in" % (R, cse)
    exp = open("%s/cases_ad/%s.out" % (R, cse), "rb").read()
    for b in BINS:
        for mode in ("file", "pipe"):
            outp = "%s/ad_%s.%s.%s.out" % (D, cse, b, mode)
            errp = "%s/ad_%s.%s.%s.err" % (D, cse, b, mode)
            rc = run_one(b, inp, mode, outp, errp)
            got = open(outp, "rb").read()
            nrun += 1
            if not (rc == 0 and got == exp):
                bad += 1
                print("  CASE %s %s %s rc=%d len=%d/%d" % (cse, b, mode, rc, len(got), len(exp)))

print("RUNS %d, BAD %d" % (nrun, bad))
print("ALL PASS (7 groups + 22 official x 2 modes x 2 bins, python oracle)" if bad == 0 else "FAILURES")
sys.exit(0 if bad == 0 else 1)
