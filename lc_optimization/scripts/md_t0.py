import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print("=== 二进制尺寸与段 ===")
o = run(c, f"cd {R} && size bin/deliver_dec_v13; ls -l bin/deliver_dec_v13 | awk '{{print $5}}'; "
           f"readelf -lW bin/deliver_dec_v13 | grep -E 'LOAD' | head -5")[1]
print(o.strip()[:800])
print("=== 全局构造器 ===")
print(run(c, f"cd {R} && nm bin/deliver_dec_v13 | grep -c '_GLOBAL__sub_I'; nm bin/deliver_dec_v13 | grep '_GLOBAL__sub_I' | head -5")[1].strip()[:300])
# 探针: hugePagesOk 硬编码 true（不探测）
s = open(r"E:\lc_boost\work\md_v13.cpp", encoding="utf-8").read()
OLD = re.search(r"    static const bool hugePagesOk = \[\][\s\S]*?\}\(\);", s)
if OLD:
    s2 = s.replace(OLD.group(0), "    static const bool hugePagesOk = true;   // PROBE: 跳过探测", 1)
    open(r"E:\lc_boost\work\md_np.cpp", "w", encoding="utf-8").write(s2)
    put(c, r"E:\lc_boost\work\md_np.cpp", f"{R}/src/md_np.cpp")
    CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
    rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_np src/md_np.cpp 2>&1|grep error|head -3; ls bin/md_np 2>/dev/null && echo BUILD_OK', timeout=1800)
    print("probe build:", o.strip()[-80:])
    if "BUILD_OK" in o:
        for b in ["deliver_dec_v13", "md_np"]:
            rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < /tmp/t0.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=300)
            cy = min(int(l.split(",")[0]) for l in (o2 + e2).splitlines() if len(l.split(",")) >= 3 and l.split(",")[0].isdigit())
            print(f"  {b:20s} T=0 = {cy:,}")
else:
    print("hugePagesOk 未找到")
c.close()
