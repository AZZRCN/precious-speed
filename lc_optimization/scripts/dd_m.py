import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/dd_m")
s = open(r"E:\precious_speed\BEST_20260913\DIV.CPP", encoding="utf-8", errors="replace").read()
OLD = """                if (len2 >= 2)
                {
                    Limb2 u2 = dividend[len1 - 2];
                    while (rhat < Limb2(BASE) &&
                           qh * Limb2(divisor_high2) > rhat * Limb2(BASE) + u2)
                    {
                        qh--;
                        rhat += divisor_high;
                    }
                }"""
assert OLD in s, "D3 文本未匹配"
NEW = """                if (len2 >= 2)
                {
                    // 无分支化: D3 修正最多 2 次 (Khuth D3 的上界), 展开成 2 次掩码减。
                    // 原 while 的迭代次数由数据决定 (0/1/2), 是本节唯一不可预测的分支。
                    Limb2 u2 = dividend[len1 - 2];
                    for (int rep = 0; rep < 2; ++rep)
                    {
                        const bool ltB = qh > Limb2(BASE - 1);           // rhat < BASE  <=>  需先算 rhat
                        const bool cond = (rhat < Limb2(BASE)) &
                                          (qh * Limb2(divisor_high2) > rhat * Limb2(BASE) + u2);
                        (void)ltB;
                        qh -= Limb2(cond ? 1 : 0);
                        rhat += Limb2(cond ? divisor_high : Limb(0));
                    }
                }"""
s = s.replace(OLD, NEW, 1)
open(r"E:\lc_boost\work\dd_m.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\dd_m.cpp", f"{R}/src/dd_m.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dd_m src/dd_m.cpp 2>&1 | grep -E "error" | head -4; ls bin/dd_m 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-140:])
if "BUILD_OK" not in o:
    sys.exit(1)
names = run(c, f"cd {R}/cases_dd && ls *.in | sed s/.in$//")[1].split()
bad = []
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && ./bin/dd_m < cases_dd/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dd/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")


def stat(b, cs):
    rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, "
                        f"-- ./bin/{b} < cases_dd/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o2 + e2).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit() and p[2] in ("cycles", "instructions", "branch-misses"):
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d


for cs in ["r_nearly_zero_01", "medium_01"]:
    a = stat("dd_base", cs)
    b = stat("dd_m", cs)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    print(f"  {cs:16s} cyc {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M ({(cb-ca)/ca*100:+6.2f}%)  "
          f"IPC {a.get('instructions',0)/ca:.2f} -> {b.get('instructions',0)/cb:.2f}  "
          f"bmiss {a.get('branch-misses',0):,} -> {b.get('branch-misses',0):,}")
c.close()
