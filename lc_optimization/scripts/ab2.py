import sys, re, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
PAIRS = [("MUL_HEX","cases_mh"), ("DIV_HEX","cases_dh")]
for name,cdir in PAIRS:
    for tag in ("NEW","OLD"):
        run(c, f"cd {R} && g++ {F} -o bin/{tag}_{name} src/{tag}_{name}.cpp 2>/dev/null; ls bin/{tag}_{name} || echo NOBIN", timeout=2400)
    rc,out,_ = run(c, f"cd {R} && ls {cdir}/*.out", timeout=120)
    cases=[l.split("/")[-1][:-4] for l in out.split() if l.endswith(".out")]
    tot_new=tot_old=0; badn=[]; bado=[]; rows=[]
    for case in cases:
        best={}
        for tag in ("NEW","OLD"):
            b=None
            for rep in range(2):
                rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{tag}_{name} < {cdir}/{case}.in > /tmp/{tag}.out 2>/tmp/perf.txt", timeout=900)
                m=re.search(r"(\d+),,cycles", open(r"E:\lc_boost\work\_tmp_none","w").write("") or run(c, f"cat /tmp/perf.txt", timeout=120)[1])
                if m: b=min(b or 10**18,int(m.group(1)))
            best[tag]=b or 0
            rc,o3,_ = run(c, f"cd {R} && cmp -s /tmp/{tag}.out {cdir}/{case}.out && echo OK || echo BAD", timeout=120)
            if o3.strip()!="OK": (badn if tag=="NEW" else bado).append(case)
        tot_new+=best["NEW"]; tot_old+=best["OLD"]
        rows.append((case,best["OLD"],best["NEW"]))
    rows.sort(key=lambda r:-r[1])
    print(f"\n=== {name} ===")
    print(f"{'case':28s} {'OLD cyc':>10s} {'NEW cyc':>10s} {'delta':>8s}")
    for case,o_,n_ in rows[:5]:
        print(f"{case:28s} {o_/1e6:10.2f}M {n_/1e6:10.2f}M {100*(n_-o_)/o_:7.2f}%")
    print(f"{'TOTAL':28s} {tot_old/1e6:10.2f}M {tot_new/1e6:10.2f}M {100*(tot_new-tot_old)/tot_old:7.2f}%")
    print(f"AC: NEW bad={badn}  OLD bad={bado}")
c.close()
