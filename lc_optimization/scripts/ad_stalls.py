import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
ev = "cycles,instructions,ld_blocks.store_forward,ld_blocks.no_sr,stalled-cycles-frontend,stalled-cycles-backend,resource_stalls.sb,resource_stalls.rob"
rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e {ev} -x, -- ./bin/v2final < cases_ad/small_00.in > /dev/null 2>&1 | tail -20", timeout=900)
print("v2final:", o)
ev2 = "cycles,instructions,ld_blocks.store_forward,stalled-cycles-frontend,stalled-cycles-backend"
rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e {ev2} -x, -- ./bin/pnofmt2 < cases_ad/small_00.in > /dev/null 2>&1 | tail -10", timeout=900)
print("pnofmt2:", o2)
c.close()
