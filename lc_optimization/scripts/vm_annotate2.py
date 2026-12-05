import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R = "/home/azzr/lc"
b = sys.argv[1] if len(sys.argv) > 1 else "addhex_v3"
case = sys.argv[2] if len(sys.argv) > 2 else "small_00"
reps = int(sys.argv[3]) if len(sys.argv) > 3 else 25
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -g -o bin/{b}_g src/{b}.cpp")
run(c, f"cd {R} && taskset -c 0 perf record -q -e cycles -o /tmp/perf.data -- bash -c 'for i in $(seq {reps}); do ./bin/{b}_g < cases/{case}.in > /dev/null; done'", timeout=900)
rc, out, err = run(c, f"cd {R} && perf report -i /tmp/perf.data --stdio --sort=symbol 2>/dev/null | head -12", timeout=600)
print(out)
rc, out, err = run(c, f"cd {R} && perf annotate -i /tmp/perf.data --stdio --percent-limit 0.5 2>/dev/null | head -400", timeout=600)
open(rf"E:\lc_boost\work\annot_{b}_{case}.txt", "w", encoding="utf-8").write(out)
print(out[:200])
print("saved")
c.close()
