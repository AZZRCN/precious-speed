"""v3d = v3c + FFT 内循环软件预取 (距离/流数可调)."""
src = open(r"E:\lc_boost\work\v3c.cpp", encoding="utf-8").read()

# distance macro
src = src.replace("namespace fft {\nusing cpx = __m128d;",
                  """namespace fft {
using cpx = __m128d;
#ifndef PF_DIST
#define PF_DIST 32
#endif
#ifndef PF_STREAMS
#define PF_STREAMS 4
#endif
""", 1)

pf4 = """#define PF4(p, q, bs) do { \\
        _mm_prefetch((const char*)((p) + PF_DIST), _MM_HINT_T0); \\
        if (PF_STREAMS > 1) _mm_prefetch((const char*)((p) + (q) + PF_DIST), _MM_HINT_T0); \\
        if (PF_STREAMS > 2) _mm_prefetch((const char*)((p) + (bs) + PF_DIST), _MM_HINT_T0); \\
        if (PF_STREAMS > 3) _mm_prefetch((const char*)((p) + (bs) + (q) + PF_DIST), _MM_HINT_T0); \\
    } while (0)
"""
src = src.replace("// ---- radix-2^2: 两层融合", pf4 + "\n// ---- radix-2^2: 两层融合", 1)

# insert PF4 into bf2Fwd / bf2FwdOne / bf2Inv / bf2InvOne vector loops
targets = [
    ("static inline void bf2Fwd(cpx* s, u32 q, cpx w0, cpx w1, cpx w2) {", "    for (; p + 2 <= e; p += 2) {"),
    ("static inline void bf2FwdOne(cpx* s, u32 q, cpx w2) {", "    for (; p + 2 <= e; p += 2) {"),
    ("static inline void bf2Inv(cpx* s, u32 q, cpx w0, cpx w1, cpx w2) {", "    for (; p + 2 <= e; p += 2) {"),
    ("static inline void bf2InvOne(cpx* s, u32 q, cpx w2) {", "    for (; p + 2 <= e; p += 2) {"),
]
for sig, loop in targets:
    assert sig in src, sig
    i = src.index(sig)
    j = src.index(loop, i)
    src = src[:j + len(loop)] + "\n        PF4(p, q, bs);" + src[j + len(loop):]

open(r"E:\lc_boost\work\v3d.cpp", "w", encoding="utf-8").write(src)
print("wrote v3d.cpp")
