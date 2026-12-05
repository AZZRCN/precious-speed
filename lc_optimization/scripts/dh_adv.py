import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
# adversarial: all-'F' operands maximise every split digit -> maximum cyclic coefficient
specs = []
for L, M in [(1066666, 533333), (1200000, 400000), (1600000, 800000), (333334, 166667),
             (99999, 49999), (40000, 20000), (20000, 10000), (12000, 6000), (6000, 3000),
             (3000, 1500), (1200, 600), (400, 200), (200, 100), (64, 32), (17, 9)]:
    specs.append(("F" * L, "F" * M))
    specs.append(("F" * L, "8" + "0" * (M - 1)))       # power-of-two divisor
    specs.append(("F" * L, "F" * M if M <= 2000 else "1" + "0" * (M - 1)))
buf = [str(len(specs))]
for a, b in specs:
    buf.append(a + " " + b)
data = ("\n".join(buf) + "\n").encode()
open(r"D:\lc_bench\adv.in", "wb").write(data)
print("adv.in bytes:", len(data), "queries:", len(specs))

sftp = c.open_sftp(); sftp.put(r"D:\lc_bench\adv.in", f"{R}/rb/adv.in"); sftp.close()
outs = {}
for b in ["DIV_HEX_v2", "dh_v3c51", "dh_c51l10"]:
    rc, o, e = run(c, f"cd {R} && ./bin/{b} < rb/adv.in > /tmp/adv_{b}.txt 2>/dev/null; wc -c < /tmp/adv_{b}.txt", timeout=1800)
    print(b, "output bytes:", o.strip(), flush=True)
    outs[b] = run(c, f"cd {R} && md5sum /tmp/adv_{b}.txt", timeout=300)[1].split()[0]
print(outs)
print("v3c51 identical to baseline:", outs["DIV_HEX_v2"] == outs["dh_v3c51"])
print("c51l10 identical to baseline:", outs["DIV_HEX_v2"] == outs["dh_c51l10"])
c.close()
