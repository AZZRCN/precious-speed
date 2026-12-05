"""硬件项排查: (1) FTZ/DAZ; (2) 缓冲 4K-aliasing / cache-set 偏移。"""
import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
base = open(r"E:\lc_boost\work\v5.cpp", encoding="utf-8").read()

variants = {}
# (1) FTZ|DAZ
s = base.replace("int main() {\n    hugify(FB, sizeof FB);",
                 "int main() {\n    _mm_setcsr(_mm_getcsr() | 0x8040);   // FTZ|DAZ\n    hugify(FB, sizeof FB);", 1)
assert "_mm_setcsr" in s
variants["ftz"] = s

# (2) 缓冲偏移: FB/GB/Rr/AB 各 +2048 字节 (在 2 MiB 对齐的原始块内部偏移, THP 不受影响)
s = base
s = s.replace("alignas(HP) static double FB[LMMAX], GB[LMMAX];",
              "alignas(HP) static double FBr_[LMMAX + 512], GBr_[LMMAX + 512];\n"
              "static double* const FB = FBr_ + 256;\nstatic double* const GB = GBr_ + 256;", 1)
assert "FBr_" in s
s = s.replace("hugify(FB, sizeof FB);\n    hugify(GB, sizeof GB);",
              "hugify(FBr_, sizeof FBr_);\n    hugify(GBr_, sizeof GBr_);", 1)
variants["off_fbgb2048"] = s

# 只偏移 GB
s2 = base.replace("alignas(HP) static double FB[LMMAX], GB[LMMAX];",
                  "alignas(HP) static double FB[LMMAX];\n"
                  "alignas(HP) static double GBr_[LMMAX + 512];\nstatic double* const GB = GBr_ + 256;", 1)
s2 = s2.replace("hugify(GB, sizeof GB);", "hugify(GBr_, sizeof GBr_);", 1)
variants["off_gb2048"] = s2

# 只偏移 FB
s3 = base.replace("alignas(HP) static double FB[LMMAX], GB[LMMAX];",
                  "alignas(HP) static double GBr_[LMMAX];\nstatic double* const GB = GBr_;\n"
                  "alignas(HP) static double FBr_[LMMAX + 512];\nstatic double* const FB = FBr_ + 256;", 1)
s3 = s3.replace("hugify(FB, sizeof FB);", "hugify(FBr_, sizeof FBr_);", 1)
s3 = s3.replace("hugify(GB, sizeof GB);", "hugify(GBr_, sizeof GBr_);", 1)
variants["off_fb2048"] = s3

for name, src in variants.items():
    open(rf"E:\lc_boost\work\{name}.cpp", "w", encoding="utf-8").write(src)
    put(c, rf"E:\lc_boost\work\{name}.cpp", f"{R}/src/{name}.cpp")
    rc, o, e = run(c, f"cd {R} && {CXX} -o bin/{name} src/{name}.cpp 2>&1 | grep -E 'error' | head -3; "
                      f"test -f bin/{name} && echo OK", timeout=600)
    print(name, o.strip()[-30:])

print("--- 绑定点 3 rep min (基准 deliver_v5) ---")
res = {}
for b in ["deliver_v5", "ftz", "off_fbgb2048", "off_gb2048", "off_fb2048"]:
    res[b] = mh.measure(c, b, "fft_killer_00", 3).get("cycles", 0)
    print(f"  {b:16s} {res[b]/1e6:7.2f}M")
b0 = res["deliver_v5"]
for b in res:
    if b != "deliver_v5":
        print(f"  {b:16s} {(res[b]-b0)/b0*100:+6.2f}%")
print("--- max_max_00 ---")
for b in ["deliver_v5", "ftz", "off_fbgb2048", "off_gb2048"]:
    r = mh.measure(c, b, "max_max_00", 3).get("cycles", 0)
    print(f"  {b:16s} {r/1e6:7.2f}M")
c.close()
