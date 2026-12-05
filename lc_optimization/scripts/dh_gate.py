import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

def worst_hex(nhex, k, minus=False):
    Dg = (nhex * 4 + k - 1) // k
    base = (1 << (k * Dg)) - 1
    d = (1 << (k - 1)) - (1 if minus else 0)
    N = (base // ((1 << k) - 1)) * d
    return format(N, "x").zfill(nhex)

specs = []
for k in (14, 15, 16, 17, 18):
    for (la, lb) in [(1066666, 533333), (1200000, 400000), (40000, 20000), (3000, 1500)]:
        specs.append((worst_hex(la, k, False), worst_hex(lb, k, False)))
        specs.append((worst_hex(la, k, True), worst_hex(lb, k, True)))
lines = [str(len(specs))] + [a + " " + b for a, b in specs]
open(r"D:\lc_bench\worst2.in", "w").write("\n".join(lines) + "\n")
print("worst2.in queries:", len(specs))

c = connect()
run(c, f"cd {R} && mkdir -p rb", timeout=60)
sftp = c.open_sftp(); sftp.put(r"D:\lc_bench\worst2.in", f"{R}/rb/worst2.in"); sftp.close()
outs = {}
for b in ["DIV_HEX_v4", "final_v3safe", "divhex_orig"]:
    rc, o, e = run(c, f"cd {R} && timeout 300 ./bin/{b} < rb/worst2.in > /tmp/w_{b}.txt 2>/dev/null; md5sum /tmp/w_{b}.txt | cut -c1-12; wc -c < /tmp/w_{b}.txt", timeout=600)
    print(f"  {b:14s}", o.strip().replace("\n", " | "))
    outs[b] = o.split()[0] if o.split() else "?"
print("  -> v4 vs v3safe :", "PASS" if outs.get("DIV_HEX_v4") == outs.get("final_v3safe") else "FAIL")
print("  -> v4 vs orig   :", "PASS" if outs.get("DIV_HEX_v4") == outs.get("divhex_orig") else "FAIL")
c.close()
