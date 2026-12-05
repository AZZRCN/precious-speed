import sys, re, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
run(c, "pkill -9 -f 'lc/bin/' 2>/dev/null; echo ok", timeout=120)

PAIRS = [
  ("ADD_HEX", r"E:\lc_boost\deliver\ADD_HEX_v31.cpp",  r"E:\precious_speed\BEST_20260913\ADD HEX.CPP", "cases"),
  ("MUL_HEX", r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp",  r"E:\precious_speed\BEST_20260913\MUL HEX.CPP", "cases_mh"),
  ("DIV_HEX", r"E:\lc_boost\deliver\DIV_HEX_v4.cpp",   r"E:\precious_speed\BEST_20260913\DIV HEX.CPP", "cases_dh"),
  ("MUL_DEC", r"E:\lc_boost\deliver\MUL_DEC_v3.cpp",   r"E:\precious_speed\BEST_20260913\MUL.CPP",     "cases_md"),
]
sftp = c.open_sftp()
for name, new, orig, cdir in PAIRS:
    sftp.put(new,  f"{R}/src/NEW_{name}.cpp")
    sftp.put(orig, f"{R}/src/OLD_{name}.cpp")
sftp.close()

for name, new, orig, cdir in PAIRS:
    ok = True
    for tag in ("NEW","OLD"):
        rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/{tag}_{name} src/{tag}_{name}.cpp 2>&1 | head -3; ls bin/{tag}_{name} 2>/dev/null || echo NOBIN", timeout=2400)
        if "NOBIN" in o:
            print(f"{name} {tag} BUILD FAIL: {o[:200]}"); ok=False
    if not ok: continue
    rc,out,_ = run(c, f"cd {R} && ls {cdir}/*.out", timeout=120)
    cases=[l.split("/")[-1][:-4] for l in out.split() if l.endswith(".out")]
    tot_new=tot_old=0; badn=bado=[]; rows=[]
    for case in cases:
        best={}
        for tag in ("NEW","OLD"):
            b=None
            for rep in range(2):
                rc,o2,e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{tag}_{name} < {cdir}/{case}.in > /tmp/{tag}.out", timeout=900)
                m=re.search(r"(\d+),,cycles", e2)
                if m: b=min(b or 10**18,int(m.group(1)))
            best[tag]=b
            rc,o3,_ = run(c, f"cd {R} && cmp -s /tmp/{tag}.out {cdir}/{case}.out && echo OK || echo BAD", timeout=120)
            if o3.strip()!="OK":
                (badn if tag=="NEW" else bado).append(case)
        tot_new+=best["NEW"]; tot_old+=best["OLD"]
        rows.append((case,best["OLD"],best["NEW"]))
    rows.sort(key=lambda r:-r[1])
    print(f"\n=== {name}  NEW={os.path.basename(new)}  OLD={os.path.basename(orig)} ===")
    print(f"{'case':28s} {'OLD cyc':>10s} {'NEW cyc':>10s} {'delta':>8s}")
    for case,o_,n_ in rows[:6]:
        print(f"{case:28s} {o_/1e6:10.2f}M {n_/1e6:10.2f}M {100*(n_-o_)/o_:7.2f}%")
    print(f"{'TOTAL (all cases)':28s} {tot_old/1e6:10.2f}M {tot_new/1e6:10.2f}M {100*(tot_new-tot_old)/tot_old:7.2f}%")
    print(f"AC: NEW bad={badn}  OLD bad={bado}")
c.close()
