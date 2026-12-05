import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
for case in ["medium_01"]:
    for b in ["orig_addhex","addhex_v13"]:
        for mode in ["file","pipe"]:
            if mode=="file":
                cmd = f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/{case}.in > /dev/null"
            else:
                cmd = f"cd {R} && cat cases/{case}.in | taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} > /dev/null"
            rc,o,e = run(c, cmd, timeout=900)
            m=re.search(r"(\d+),,cycles", e)
            print(f"{b:14s} {mode:5s} {case} cycles={int(m.group(1)):,d}" if m else f"{b} {mode} FAIL", flush=True)
c.close()
