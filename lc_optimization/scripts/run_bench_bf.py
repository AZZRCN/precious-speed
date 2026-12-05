import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run

R = "/home/azzr/lc"
c = mh.connect()
run(c, "pkill -9 -f 'lc/bin/'")
CXX = "g++ -O2 -std=gnu++23 -march=znver3"
from vm import put
put(c, r"E:\lc_boost\work\bench_bf.cpp", f"{R}/src/bench_bf.cpp")
rc, o, e = run(c, f"cd {R} && rm -f bin/bench_bf && {CXX} -o bin/bench_bf src/bench_bf.cpp 2>&1 | grep error | head -3; ls bin/bench_bf 2>/dev/null || echo NOBIN", timeout=600)
print("BUILD:", o.strip()[:200])

N, Q, PASS = 1 << 14, (1 << 14) // 4, 400
total_complex = N * PASS          # 处理的复点数
def ins(mode):
    best = None
    for _ in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e instructions,cycles -x, -- ./bin/bench_bf {mode} > /dev/null 2>/tmp/b.txt; cat /tmp/b.txt", timeout=600)
        d = {}
        for line in (o + e).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit(): d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
        if "instructions" in d:
            best = d if best is None else {k: min(best[k], d[k]) for k in d}
    return best

il = ins("il")
sp = ins("sep")
for nm, d in (("interleaved", il), ("re/im", sp)):
    print(f"{nm:12s} ins={d['instructions']:>12,d}  cyc={d['cycles']:>12,d}  "
          f"ins/complex={d['instructions']/total_complex:.4f}  cyc/complex={d['cycles']/total_complex:.4f}")
r = sp["instructions"] / il["instructions"]
print(f"\nins/complex 比值 sep/il = {r:.4f}  (降幅 {(1-r)*100:.2f}%)")
print(f"cycles 比值 sep/il = {sp['cycles']/il['cycles']:.4f}  (降幅 {(1-sp['cycles']/il['cycles'])*100:.2f}%)")
c.close()
