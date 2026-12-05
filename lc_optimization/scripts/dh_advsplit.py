import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

c = connect()


def split_one(case, outdir):
    run(c, f"cd {R} && mkdir -p {outdir} && python3 - <<'EOF'\n"
           f"import io\nd=open('cases_dh/{case}.in','rb').read().split()\n"
           f"T=int(d[0])\n"
           f"for i in range(T):\n"
           f"    open('{outdir}/q%03d.in'%i,'wb').write(b'1\\n'+d[1+2*i]+b' '+d[2+2*i]+b'\\n')\n"
           f"print(T)\nEOF", timeout=1200)


for case, od in [("adv", "/tmp/advq")]:
    rc, o, e = run(c, f"cd {R} && rm -rf {od}", timeout=60)
    split_one(case, od)
    rc, o, e = run(c, f"cd {R} && ls {od} | wc -l", timeout=60)
    print("queries:", o.strip())
    for i in range(int(o.strip())):
        row = []
        for b in ["DIV_HEX_v2", "dh_nostl"]:   # dh_nostl == CYCB50, LL11
            rc, o2, e2 = run(c, f"cd {R} && /usr/bin/time -f '%e' timeout 25 ./bin/{b} < {od}/q{i:03d}.in > /tmp/qq.txt 2>/tmp/tt.txt; tail -1 /tmp/tt.txt; md5sum /tmp/qq.txt | cut -c1-8", timeout=120)
            row.append(o2.strip().replace("\n", " "))
        print(f"q{i:03d}: base={row[0]}  ns={row[1]}", flush=True)
c.close()
