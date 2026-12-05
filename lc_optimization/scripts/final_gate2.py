import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
JOBS = [("ADD_HEX_v31","cases","ADD_HEX"), ("MUL_HEX_v6b","cases_mh","MUL_HEX"),
        ("DIV_HEX_v4","cases_dh","DIV_HEX"), ("ADD_DEC_v10","cases_ad","ADD_DEC"),
        ("MUL_DEC_v6","cases_md","MUL_DEC")]
run(c, "pkill -9 -f 'lc/bin/' 2>/dev/null; echo ok", timeout=120)
sftp=c.open_sftp()
for f,_,_ in JOBS:
    sftp.put(rf"E:\lc_boost\deliver\{f}.cpp", f"{R}/src/FINAL_{f}.cpp")
sftp.close()
for f, cdir, tag in JOBS:
    run(c, f"cd {R} && rm -f bin/FINAL_{f} && g++ {F} -o bin/FINAL_{f} src/FINAL_{f}.cpp 2>/dev/null; ls bin/FINAL_{f} >/dev/null || echo NOBIN", timeout=2400)
    rc,out,_ = run(c, f"cd {R} && ls {cdir}/*.out", timeout=120)
    cases=[l.split("/")[-1][:-4] for l in out.split() if l.endswith(".out")]
    bad=[]; maxmem=0; worst=""
    for case in cases:
        rc,o2,_ = run(c, f"cd {R} && ./bin/FINAL_{f} < {cdir}/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt {cdir}/{case}.out && echo OK || echo BAD", timeout=900)
        if o2.strip().splitlines()[-1]!="OK": bad.append(case)
    # 峰值内存：取最大的几个 case
    for case in cases:
        rc,o3,_ = run(c, f"cd {R} && /usr/bin/time -f '%M' ./bin/FINAL_{f} < {cdir}/{case}.in > /dev/null 2>/tmp/t.txt; tail -1 /tmp/t.txt", timeout=900)
        try:
            m=int(o3.strip().splitlines()[-1])
            if m>maxmem: maxmem=m; worst=case
        except: pass
    print(f"{tag:9s} {len(cases)-len(bad):2d}/{len(cases):2d} AC  peak={maxmem/1024:6.1f} MiB ({worst})  bad={bad}", flush=True)
c.close()
