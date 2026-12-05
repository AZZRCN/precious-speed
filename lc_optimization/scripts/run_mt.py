import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")

def wall(binary, cores, case="fft_killer_00", reps=5):
    best = 1e9
    cmd = (f"cd {R} && for i in 1 2 3 4 5; do "
           f"TIMEFORMAT=%R; {{ time taskset -c {cores} ./bin/{binary} < cases_mh/{case}.in > /dev/null; }} 2>&1; done")
    rc, o, e = run(c, cmd, timeout=900)
    vals = []
    for line in o.splitlines():
        try:
            vals.append(float(line.strip()))
        except ValueError:
            pass
    vals = [v for v in vals if 0 < v < 60]
    return (min(vals), sorted(vals)[len(vals)//2]) if vals else (0, 0)

print("=== fft_killer_00 墙钟 (秒, 5 rep) ===")
rows = []
for binary, cores, label in [
    ("deliver_v6b", "0", "v6b  1 核"),
    ("mt", "0", "mt   1 核"),
    ("mt", "0,1", "mt   2 核"),
    ("mt", "0,1,2", "mt   3 核"),
]:
    mn, md = wall(binary, cores)
    rows.append((label, mn, md))
    print(f"  {label:12s} min={mn:.3f}s  med={md:.3f}s")
base = rows[0][1]
print()
for label, mn, md in rows:
    print(f"  {label:12s} vs v6b-1核: min 加速 {base/mn:.2f}x")
c.close()
