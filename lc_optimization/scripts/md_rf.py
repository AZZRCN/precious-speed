import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
# 多次短进程聚合采样
rc, o, e = run(c, f"cd {R} && rm -f /tmp/rf.data && for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do "
                  f"perf record -q -e cycles:u -c 600 -o /tmp/rf.data --append -- ./bin/md_g3 < cases_md/max_max_06.in > /dev/null 2>/dev/null; done; echo DONE", timeout=1800)
print(o.strip()[-20:])
print("--- readFromCursor 指令级 top ---")
rc, o, e = run(c, f"cd {R} && perf annotate -i /tmp/rf.data --stdio -s readFromCursor 2>/dev/null | grep -E '^ +[0-9]+\\.[0-9]+' | sort -rn | head -18")
print(o.strip()[:1800] if o.strip() else "(annotate 空)")
print("\n--- 符号级 ---")
rc, o, e = run(c, f"cd {R} && perf report -i /tmp/rf.data --sort=symbol --stdio 2>/dev/null | sed -n '10,18p'")
print(o.strip()[:900])
c.close()
