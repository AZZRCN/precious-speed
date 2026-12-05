import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
# T 与平均位数
for name, cdir, case in (("ADD_HEX","cases","small_00"), ("ADD_DEC","cases_ad","small_00")):
    rc,o,e = run(c, f"cd {R} && head -1 {cdir}/{case}.in; awk 'NR>1{{n+=length($1)+length($2); k++}} END{{print k, n/k}}' {cdir}/{case}.in", timeout=300)
    print(f"{name}/{case}: T={o.split()[0]}  cases={o.split()[1]}  avg_digits={float(o.split()[2]):.1f}")
c.close()
