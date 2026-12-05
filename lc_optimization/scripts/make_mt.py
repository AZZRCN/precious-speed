import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
src = open(r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", encoding="utf-8").read()

# 1) include <thread>
src = src.replace("#include <sys/mman.h>", "#include <sys/mman.h>\n#include <thread>", 1)
assert "<thread>" in src

# 2) ditRecTop: 顶层 4 个 quarter 分给 2 线程
anchor = "static void pointwise_scaled(cpx* F, cpx* G, u32 n, double nf) {"
assert anchor in src
DIT_TOP = r'''// 逆变换顶层并行: 4 个 quarter 中 1,3 交给辅助线程, 0,2 留主线程; 之后顶层蝶形串行。
static void ditRecTop(cpx* d, u32 n, u32 bb) {
    const u32 q = n >> 2, b4 = bb << 2;
    std::thread th([&] { ditRec(d + q, q, b4 | 1); ditRec(d + 3 * q, q, b4 | 3); });
    ditRec(d, q, b4);
    ditRec(d + 2 * q, q, b4 | 2);
    th.join();
    if (bb == 0) bf2InvOne(d, q, twg(1));
    else { const cpx w1 = twg(bb << 1); bf2Inv(d, q, twg(bb), w1, mulI(w1)); }
}

'''
src = src.replace(anchor, DIT_TOP + anchor, 1)

# 4) 两次前向 FFT 并行 + 逆变换用 ditRecTop
OLD_FWD = """        if (hiA) fft::difRecZeroHi((fft::cpx*)FB, ts); else fft::difRec((fft::cpx*)FB, ts, 0);
        if (same) {
            fft::pointwiseSq((fft::cpx*)FB, ts);
        } else {
            if (hiB) fft::difRecZeroHi((fft::cpx*)GB, ts); else fft::difRec((fft::cpx*)GB, ts, 0);
            fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, ts);
        }
        fft::ditRec((fft::cpx*)FB, ts, 0);"""
assert OLD_FWD in src
NEW_FWD = """        // 两次前向 FFT 完全独立 -> 并行 (b 走辅助线程, a 留主线程)
        if (!same) {
            std::thread th([&] {
                if (hiB) fft::difRecZeroHi((fft::cpx*)GB, ts); else fft::difRec((fft::cpx*)GB, ts, 0);
            });
            if (hiA) fft::difRecZeroHi((fft::cpx*)FB, ts); else fft::difRec((fft::cpx*)FB, ts, 0);
            th.join();
            fft::pointwise((fft::cpx*)FB, (fft::cpx*)GB, ts);
        } else {
            if (hiA) fft::difRecZeroHi((fft::cpx*)FB, ts); else fft::difRec((fft::cpx*)FB, ts, 0);
            fft::pointwiseSq((fft::cpx*)FB, ts);
        }
        fft::ditRecTop((fft::cpx*)FB, ts, 0);"""
src = src.replace(OLD_FWD, NEW_FWD, 1)
assert "ditRecTop((fft::cpx*)FB" in src

open(r"E:\lc_boost\work\mt.cpp", "w", encoding="utf-8").write(src)
mh = sys.modules.get("mh")
import mh as mhmod
mhmod.build(c, r"E:\lc_boost\work\mt.cpp", "mt")
mhmod.check(c, "mt")
for case in ["fft_killer_00", "max_max_00", "small_00"]:
    rc, o, e = run(c, f"cd {R} && cat cases_mh/{case}.in | ./bin/mt > /tmp/p.txt 2>/dev/null; cmp -s /tmp/p.txt cases_mh/{case}.out && echo PIPE_OK || echo PIPE_BAD")
    print(case, o.strip())
c.close()
