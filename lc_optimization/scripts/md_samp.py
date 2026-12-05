import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, f'cd {R} && {CXX} -g -o bin/md_g3 src/deliver_dec_v4.cpp 2>&1|grep error|head -2; echo BUILT', timeout=1800)
print("--- 符号级 (cycles:u) ---")
run(c, f'cd {R} && perf record -e cycles:u -c 1500 -o /tmp/md6.data -- ./bin/md_g3 < cases_md/max_max_06.in > /dev/null 2>/dev/null; '
        f'perf report -i /tmp/md6.data --sort=symbol --stdio 2>/dev/null | sed -n "10,22p"')
print("\n--- 指令级 top（采样占比高的具体指令）---")
rc, o, e = run(c, f'cd {R} && perf annotate -i /tmp/md6.data --stdio 2>/dev/null | '
                  f'grep -E "^ +[0-9]+\\.[0-9]+" | sort -rn | head -25')
print(o.strip()[:2500] if o.strip() else "(annotate 无输出)")
c.close()
