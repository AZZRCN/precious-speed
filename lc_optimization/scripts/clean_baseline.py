import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run

R = "/home/azzr/lc"
c = mh.connect()

def strays():
    o = run(c, "ps -eo args | grep 'lc/bin/' | grep -v grep | wc -l")[1]
    return o.strip().splitlines()[-1] if o.strip() else "?"

def clean():
    run(c, "pkill -9 -f 'lc/bin/'")
    run(c, "sleep 1")
    return strays()

print("strays before:", strays())
print("strays after pkill:", clean())

# 确保四个二进制都是最新编译（v6/v6b 从交付源码重建）
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
mh.build(c, r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", "bench_v6")
mh.build(c, r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", "bench_v6b")
rc, o, e = run(c, f"cd {R} && ls -la bin/mulhex_orig bin/aus_mulhex_avx 2>&1 | head -3")
print(o.strip())

bins = ["bench_v6", "bench_v6b", "mulhex_orig", "aus_mulhex_avx"]
res = {}
for case in ["fft_killer_00", "max_max_00"]:
    print(f"\n=== {case} (clean, 5 rep min) ===")
    for b in bins:
        st = clean()
        v = mh.measure(c, b, case, 5, ev="cycles,instructions")
        res[(b, case)] = v
        print(f"  {b:16s} cycles={v.get('cycles',0):>12,d}  ins={v.get('instructions',0):>12,d}   strays={st}")

print("\n=== 相对基准 (fft_killer_00) ===")
base = res[("mulhex_orig", "fft_killer_00")].get("cycles", 0)
for b in bins:
    v = res[(b, "fft_killer_00")].get("cycles", 0)
    print(f"  {b:16s} {v/1e6:7.2f}M  vs orig {(v-base)/base*100:+6.2f}%")
print("\n=== max_max_00 ===")
for b in bins:
    v = res[(b, "max_max_00")].get("cycles", 0)
    print(f"  {b:16s} {v/1e6:7.2f}M")
c.close()
