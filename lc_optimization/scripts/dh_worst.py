import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

# 构�?balanced 表示�?最坏情�?: 每个 k-bit digit 恰为 2^(k-1)
#   => 平衡�?x_j = ±2^(k-1), 卷积系数上界 = d * 2^(2k-2) 被拉�?def worst_hex(nhex, k):
    D = (nhex * 4 + k - 1) // k        # digit �?    # N = sum_j 2^(k-1) * 2^(kj) = 2^(k-1) * (2^(kD) - 1) / (2^k - 1)
    num = (1 << (k * D)) - 1
    N = (num // ((1 << k) - 1)) << (k - 1)
    h = format(N, 'x')
    return h.zfill(nhex)

specs = []
for (la, lb, k) in [(1066666, 533333, 17), (1066666, 533333, 18), (1066666, 533333, 16),
                    (1200000, 400000, 17), (1454540, 145454, 17), (1600000, 824100, 17),
                    (3000, 1500, 14), (40000, 20000, 15)]:
    specs.append((worst_hex(la, k), worst_hex(lb, k)))
    specs.append((worst_hex(la, k), "F" * (lb // 2) + "0" * (lb - lb // 2)))
lines = [str(len(specs))]
for a, b in specs:
    lines.append(a + " " + b)
data = ("\n".join(lines) + "\n").encode()
open(r"D:\lc_bench\worst.in", "wb").write(data)
print("worst.in bytes:", len(data), "queries:", len(specs))

c = connect()
sftp = c.open_sftp(); sftp.put(r"D:\lc_bench\worst.in", f"{R}/rb/worst.in"); sftp.close()
for b in ["final_v3safe", "final_v3", "dh_h51b"]:
    rc, o, e = run(c, f"cd {R} && timeout 240 ./bin/{b} < rb/worst.in > /tmp/w_{b}.txt 2>/dev/null; echo E=$?; wc -c < /tmp/w_{b}.txt; md5sum /tmp/w_{b}.txt | cut -c1-12", timeout=500)
    print(f"{b:14s}", o.strip().replace("\n", " | "), flush=True)
c.close()
