import os, subprocess, sys, time, glob, statistics
D = r"D:\lc-problems\big_integer\addition_of_hex_big_integers"
env = dict(os.environ); env["PATH"] = r"D:\lc_toolchain\mingw64\bin;" + env["PATH"]
bench = sys.argv[1] if len(sys.argv) > 1 else r"E:\lc_boost\work\bench_v3.exe"
K = sys.argv[2] if len(sys.argv) > 2 else "15"
cases = sorted(glob.glob(os.path.join(D, "in", "*.in")))
rows = []
tmpout = r"D:\lc_bench\_tmp.out"
bad = []
for inp in cases:
    name = os.path.basename(inp)[:-3]
    exp = os.path.join(D, "out", name + ".out")
    r = subprocess.run([bench, inp, tmpout, K], capture_output=True, text=True, env=env)
    best = None
    for tok in r.stderr.split():
        if tok.startswith("best="):
            best = float(tok[5:])
    got = open(tmpout, "rb").read()
    want = open(exp, "rb").read()
    ok = got == want
    if not ok:
        bad.append(name)
    rows.append((name, best, ok, r.stderr.strip()))
rows.sort(key=lambda x: -(x[1] or 0))
print(f"{'case':22s} {'best_ms':>9s}  ok")
for n, b, ok, extra in rows:
    print(f"{n:22s} {b:9.3f}  {'OK' if ok else 'DIFF'}   {extra}")
print("FAILED:", bad)
