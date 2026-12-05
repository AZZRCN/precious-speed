import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
OUT = r"E:\lc_boost\work\advd"
os.makedirs(OUT, exist_ok=True)
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print("格式确认:", run(c, f"cd {R} && head -c 160 cases_md/example_00.in; echo; echo ---; head -c 120 cases_md/zero_00.in")[1][:340])

# 生成七组
G = {}
def mk(name, pairs):
    G[name] = pairs

BIG = 10**6
mk("g1_allF", [("9" * BIG, "9" * BIG)])
mk("g2_zero_digit", [("0", "0"), ("0", "9" * 1000), ("1", "1"), ("1", "1" + "0" * (BIG - 1)), ("7", "0")])
pairs3 = []
for k in (1, 8, 64, 1000):
    p10 = "1" + "0" * k
    m1 = "9" * k
    p1 = "1" + "0" * (k - 1) + "1" if k > 0 else "2"
    pairs3 += [(p10, p10), (m1, p10), (p10, m1), (m1, m1), (p1, m1), (p1, p10)]
mk("g3_boundary", pairs3)
S = "9" * 5000
mk("g4_signs", [(S, S), ("-" + S, S), ("-" + S, "-" + S), (S, "-" + S), ("0", "-" + S), ("-" + S, "0"), ("-1", "1")])
TWO = 2 * 10**6
mk("g5_unbalanced", [("9", "1" * TWO), ("1" * TWO, "9"), ("1", "1" + "0" * 200000), ("3" * 200000, "7")])
mk("g6_maxdigit", [("9" * 100000, "9" * 100000), ("9" * 99999 + "8", "9" * 100000),
                   ("1" + "0" * 524288, "1" + "0" * 524288), ("9" * 524289, "9" * 524288)])
g7 = [("9" * n, "9" * m) for n, m in [(1, 1), (2, 3), (15, 16), (16, 17), (1000, 1), (1, 1000), (9999, 9999)]]
mk("g7_multicase", g7)

for nm, prs in G.items():
    with open(os.path.join(OUT, nm + ".in"), "w") as f:
        f.write(f"{len(prs)}\n")
        for a, b in prs:
            f.write(f"{a} {b}\n")
for nm in G:
    put(c, os.path.join(OUT, nm + ".in"), f"{R}/advd/{nm}.in")

REFS = ["md_base"]      # 在榜原版（重编译原件）
CAND = "deliver_dec_v2"
run(c, f"mkdir -p {R}/advd")
print("\n=== 七组对抗 (v2 vs 在榜原版) ===")
allok = True
for nm in G:
    rc, o, e = run(c, f"cd {R} && ./bin/md_base < advd/{nm}.in > /tmp/r.txt 2>/dev/null; echo rc_ref=$?; "
                      f"./bin/{CAND} < advd/{nm}.in > /tmp/g.txt 2>/dev/null; echo rc_cand=$?; "
                      f"cmp -s /tmp/g.txt /tmp/r.txt && echo SAME || echo DIFF; wc -c < /tmp/r.txt", timeout=1800)
    lines = [x.strip() for x in o.splitlines() if x.strip()]
    st = "SAME" if "SAME" in lines else "DIFF"
    rcs = [x for x in lines if x.startswith("rc_")]
    sz = lines[-1] if lines else "?"
    print(f"  {nm:16s} {st:5s} {rcs} bytes={sz}")
    if st != "SAME":
        allok = False
        rc, o2, e2 = run(c, f"cd {R} && cmp -l /tmp/g.txt /tmp/r.txt | head -3")
        print("     diff:", o2.strip()[:150])
print("\n=== 官方 21 点 ===")
names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#\\.in$##'")[1].split()
bad = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/{CAND} < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"  AC {len(names)-len(bad)}/{len(names)}  bad={bad}")
print("\nALL ADV OK" if allok else "**SOME ADV DIFF**")
c.close()
