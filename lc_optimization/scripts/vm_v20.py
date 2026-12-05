import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
src = open(r"E:\lc_boost\work\addhex_v18.cpp", encoding="utf-8").read()
src = src.replace("static char* emit_general(const char* line, int total, char* out) {",
                  "static __attribute__((noinline)) char* emit_general(const char* line, int total, char* out) {")
open(r"E:\lc_boost\work\addhex_v20.cpp","w",encoding="utf-8").write(src)
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\addhex_v20.cpp", f"{R}/src/addhex_v20.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/v20_z src/addhex_v20.cpp 2>&1|head -4; ls bin/v20_z 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in o: print("FAIL"); raise SystemExit
for case in ["small_00","medium_01"]:
    line=f"  {case:12s}"
    for b in ["o_v13","o_v18","v20_z"]:
        best=None
        for i in range(4):
            rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/{case}.in > /dev/null", timeout=900)
            m=re.search(r"(\d+),,cycles", e2)
            if m: best=min(best or 10**18,int(m.group(1)))
        line += f"  {b}={best/1e6:7.2f}M"
    print(line, flush=True)
c.close()
