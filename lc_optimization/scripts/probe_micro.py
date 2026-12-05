"""量点乘 DC/Nyquist 特例 + merge 的总成本 (融合收益上界)。
   探针: (a) 原版 v6; (b) merge 换成 no-op (输出错, 只测速); (c) pointwise 的 F[0]/F[1] 两行去掉 (输出错, 只测速)。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
base = open(r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", encoding="utf-8").read()

# (b) merge no-op
s_b = base.replace("static void merge_b2(u64* f, const double* g, size_t n, int k) {",
                   "static void merge_b2(u64* f, const double* g, size_t n, int k) {\n"
                   "    if (g[0] != -1e308) return;   // probe: skip merge (wrong output, timing only)", 1)
# (c) drop pointwise F[0]/F[1] special lines
s_c = base.replace("    F[0] = cscale(cmulspec(F[0], G[0]), nf);\n", "    // probe: F[0] line removed\n", 1)
s_c = s_c.replace("    F[1] = cscale(cmul(F[1], G[1]), nf);\n", "    // probe: F[1] line removed\n", 1)

variants = {"p_nomerge": s_b, "p_nodc": s_c}
for nm, s in variants.items():
    assert nm == "p_nodc" or "skip merge (wrong output" in s
    assert nm != "p_nodc" or "probe: F[0] line removed" in s
    open(rf"E:\lc_boost\work\{nm}.cpp", "w", encoding="utf-8").write(s)
    put(c, rf"E:\lc_boost\work\{nm}.cpp", f"{R}/src/{nm}.cpp")
    rc, o, e = run(c, f"cd {R} && {CXX} -o bin/{nm} src/{nm}.cpp 2>&1 | grep error | head -3; test -f bin/{nm} && echo OK", timeout=600)
    print(nm, o.strip()[-20:])

print("--- fft_killer_00, 3 rep min ---")
res = {}
for b in ["deliver_v6", "p_nomerge", "p_nodc"]:
    res[b] = mh.measure(c, b, "fft_killer_00", 3).get("cycles", 0)
    print(f"  {b:12s} {res[b]/1e6:7.2f}M")
b0 = res["deliver_v6"]
for b in ["p_nomerge", "p_nodc"]:
    print(f"  {b:12s} delta = {(res[b]-b0)/b0*100:+6.2f}%  (这部分就是可融合的上界)")
c.close()
