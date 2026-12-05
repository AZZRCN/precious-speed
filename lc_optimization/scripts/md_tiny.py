import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
R = "/home/azzr/lc"
print("测试：小输入（原件 vs v3 vs v6 vs v13）")
for inp in ["1 1", "0 0", "12 34", "9 9", "12345 6789", "100 100"]:
    res = []
    for b in ["dd_base", "deliver_dec_v3", "deliver_dec_v6", "deliver_dec_v13"]:
        rc, o, e = run(c, f"cd {R} && printf '1\\n{inp}\\n' > /tmp/one.in; ./bin/{b} < /tmp/one.in > /tmp/one.out 2>/dev/null; "
                          f"echo -n \"rc=$? out=\"; head -c 40 /tmp/one.out")
        res.append(o.strip().replace("\n", " ")[:44])
    print(f"  {inp:14s} " + " || ".join(res))
c.close()
