import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, f'cd {R} && {CXX} -g -o bin/md_g2 src/md_base.cpp 2>&1|grep error|head -2; echo BUILT', timeout=1800)
# 精确采样
run(c, f'cd {R} && perf record -e cycles:pp -F 9999 -o /tmp/mdpp.data -- ./bin/md_g2 < cases_md/max_max_06.in > /dev/null 2>/dev/null; echo REC', timeout=900)
print("--- perf stat 端口/停顿 ---")
rc, o, e = run(c, f"cd {R} && perf stat -e cycles,instructions,uops_issued.any,uops_retired.retire_slots,"
                  f"resource_stalls.any,resource_stalls.sb -x, -- ./bin/md_g2 < cases_md/max_max_06.in > /dev/null 2>/tmp/st.txt; cat /tmp/st.txt")
print(o.strip()[:600])

for sym in ["difRecursive", "ditRecursive"]:
    print(f"\n===== {sym}: 热指令 (cycles:pp, 按占比) =====")
    rc, o, e = run(c, f"cd {R} && perf annotate -i /tmp/mdpp.data --stdio -s {sym} 2>/dev/null | "
                      f"grep -E '^ *[0-9]+\\.[0-9]+' | sort -rn | head -22")
    print(o.strip()[:1800])
c.close()
