import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/dd_cnt")
s = open(r"E:\precious_speed\BEST_20260913\DIV.CPP", encoding="utf-8", errors="replace").read()
# 计数: absSubMul1 的 16-limb 主循环 + 标量尾
OLD = "            for (; i + 15 < n; i += 16)"
if OLD not in s:
    # 找实际的循环头
    import re
    for m in re.finditer(r"for \([^)]*i \+ 15[^)]*\)", s):
        print("候选循环头:", m.group(0)[:80])
    sys.exit("循环头未匹配")
s = s.replace(OLD, "            for (; i + 15 < n; i += 16, ++g_blk16)", 1)
add = "static unsigned long long g_blk16 = 0;\nstatic unsigned long long g_tail = 0;\n"
s = s.replace("namespace detail {", add + "namespace detail {", 1)
# 打印: 在 main 末尾
i = s.rstrip().rfind("return 0;")
s = s[:i] + 'fprintf(stderr, "BLK16=%llu\\n", g_blk16);\n    ' + s[i:]
open(r"E:\lc_boost\work\dd_cnt.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\dd_cnt.cpp", f"{R}/src/dd_cnt.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_cnt src/dd_cnt.cpp 2>&1 | grep -E "error" | head -4; ls bin/dd_cnt 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-120:])
if "BUILD_OK" not in o:
    sys.exit(1)
rc, o, e = run(c, f"cd {R} && for cs in r_nearly_zero_01 medium_01; do echo -n \"$cs \"; ./bin/dd_cnt < cases_dd/$cs.in > /dev/null; done 2>&1 | grep -E 'BLK16|^[a-z]'")
print(o.strip()[:400])

def stat(b, cs):
    rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3; do taskset -c 0 perf stat -e instructions -x, "
                        f"-- ./bin/{b} < cases_dd/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o2 + e2).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit() and p[2] == "instructions":
            d["instructions"] = min(d.get("instructions", 1 << 62), int(p[0]))
    return d


for cs in ["r_nearly_zero_01", "medium_01"]:
    d = stat("dd_base", cs)
    print(f"  {cs:16s} instructions={d.get('instructions',0):,}")
c.close()
