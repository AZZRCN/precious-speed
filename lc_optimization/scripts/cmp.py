import subprocess, sys, os, re
env = dict(os.environ); env["PATH"] = r"D:\lc_toolchain\mingw64\bin;" + env["PATH"]
inp = sys.argv[1]
variants = sys.argv[2:]
REPS = 5
K = "8"
best = {v: 1e9 for v in variants}
for r in range(REPS):
    for v in variants:
        p = subprocess.run([v, inp, "NUL", K], capture_output=True, text=True, env=env)
        m = re.search(r"best=([0-9.]+)", p.stderr)
        if m:
            t = float(m.group(1))
            best[v] = min(best[v], t)
for v in variants:
    print(f"{os.path.basename(v):24s} {best[v]:8.3f} ms")
