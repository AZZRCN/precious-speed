import subprocess, sys, os, time
env = dict(os.environ); env["PATH"] = r"D:\lc_toolchain\mingw64\bin;" + env["PATH"]
inp = sys.argv[1]
exes = sys.argv[2:]
REPS = int(os.environ.get("REPS", "9"))
best = {e: 1e9 for e in exes}
for r in range(REPS):
    for e in exes:
        t0 = time.perf_counter()
        with open(inp, "rb") as f, open(os.devnull, "wb") as d:
            subprocess.run([e], stdin=f, stdout=d, env=env)
        t = (time.perf_counter() - t0) * 1000
        best[e] = min(best[e], t)
for e in exes:
    print(f"{os.path.basename(e):24s} {best[e]:8.3f} ms")
