import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import build, check, R

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
s = BASE

HELPERS = r'''
// ==================== v5: 蝶形内部局部 re/im 化 ====================
// 目的: interleaved 布局下每次复乘要 2 条 vunpck* (把 re/im 广播到 lane), Zen3 只有 2 个 shuffle 口。
// 做法: 不改变全局数据结构, 只在 bf2* 内部把 2 个 interleaved 向量 (4 个复数) 一次性拆成
//       re/im 两族 4-lane 向量, 蝶形全程用 vfmadd/vfmsub (无 shuffle), 出口再合回去。
//       进入/出口各 2 条 unpack, 摊销到 4 个复数上 = 0.5 条/复数, 而复数乘从
//       (2 unpack + 4 mul/add) 降到 (4 mul/fma)。
//       拆分顺序 (unpacklo/hi 对 (v0,v1)) 为 [re0,re2,re1,re3], 出口用同一模式反变换, 置换自消。
static inline __m256d BCR(cpx w) { return _mm256_set1_pd(_mm_cvtsd_f64(w)); }
static inline __m256d BCI(cpx w) { return _mm256_set1_pd(_mm_cvtsd_f64(_mm_unpackhi_pd(w, w))); }
// 4-lane 复数乘: (ar+i ai)(wr+i wi)
static inline void cmulri(__m256d& rr, __m256d& ri, __m256d ar, __m256d ai, __m256d wr, __m256d wi) {
    rr = _mm256_fmsub_pd(ar, wr, _mm256_mul_pd(ai, wi));
    ri = _mm256_fmadd_pd(ar, wi, _mm256_mul_pd(ai, wr));
}
// 4-lane 复数乘共轭: (ar+i ai)*conj(wr+i wi)
static inline void cmulconjri(__m256d& rr, __m256d& ri, __m256d ar, __m256d ai, __m256d wr, __m256d wi) {
    rr = _mm256_fmadd_pd(ar, wr, _mm256_mul_pd(ai, wi));
    ri = _mm256_fmsub_pd(ai, wr, _mm256_mul_pd(ar, wi));
}
// 两个 interleaved 向量 -> (re, im) 4-lane
#define RI_SPLIT(v0, v1, R, I) do { R = _mm256_unpacklo_pd(v0, v1); I = _mm256_unpackhi_pd(v0, v1); } while (0)
// (re, im) -> 两个 interleaved 向量
#define RI_JOIN(R, I, v0, v1) do { v0 = _mm256_unpacklo_pd(R, I); v1 = _mm256_unpackhi_pd(R, I); } while (0)
'''

# 插入在 BC4 定义之后
anchor = "#define BC4(w) _mm256_set_m128d((w), (w))"
assert anchor in s
s = s.replace(anchor, anchor + "\n" + HELPERS, 1)

# ---------------- bf2Fwd: 4-cpx re/im 循环 ----------------
old_fwd = """    cpx* e = s + q;
    cpx* p = s;
    for (; p + 2 <= e; p += 2) {
        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d t2 = cmul4(_mm256_loadu_pd((const double*)(p + bs)), W0, W0s);
        __m256d t3 = cmul4(_mm256_loadu_pd((const double*)(p + bs + q)), W0, W0s);
        __m256d a0 = _mm256_add_pd(x0, t2), a2 = _mm256_sub_pd(x0, t2);
        __m256d a1 = _mm256_add_pd(x1, t3), a3 = _mm256_sub_pd(x1, t3);
        __m256d u1 = cmul4(a1, W1, W1s), u3 = cmul4(a3, W2, W2s);
        _mm256_storeu_pd((double*)p, _mm256_add_pd(a0, u1));
        _mm256_storeu_pd((double*)(p + q), _mm256_sub_pd(a0, u1));
        _mm256_storeu_pd((double*)(p + bs), _mm256_add_pd(a2, u3));
        _mm256_storeu_pd((double*)(p + bs + q), _mm256_sub_pd(a2, u3));
    }"""
new_fwd = """    cpx* e = s + q;
    cpx* p = s;
    {   // v5: re/im 局部化, 4 个复数/迭代
        const __m256d WR0 = BCR(w0), WI0 = BCI(w0), WR1 = BCR(w1), WI1 = BCI(w1), WR2 = BCR(w2), WI2 = BCI(w2);
        for (; p + 4 <= e; p += 4) {
            __m256d x0r, x0i, x1r, x1i, cr, ci, dr, di;
            RI_SPLIT(_mm256_loadu_pd((const double*)p), _mm256_loadu_pd((const double*)(p + 2)), x0r, x0i);
            RI_SPLIT(_mm256_loadu_pd((const double*)(p + q)), _mm256_loadu_pd((const double*)(p + q + 2)), x1r, x1i);
            RI_SPLIT(_mm256_loadu_pd((const double*)(p + bs)), _mm256_loadu_pd((const double*)(p + bs + 2)), cr, ci);
            RI_SPLIT(_mm256_loadu_pd((const double*)(p + bs + q)), _mm256_loadu_pd((const double*)(p + bs + q + 2)), dr, di);
            __m256d t2r, t2i, t3r, t3i;
            cmulri(t2r, t2i, cr, ci, WR0, WI0);
            cmulri(t3r, t3i, dr, di, WR0, WI0);
            __m256d a0r = _mm256_add_pd(x0r, t2r), a0i = _mm256_add_pd(x0i, t2i);
            __m256d a2r = _mm256_sub_pd(x0r, t2r), a2i = _mm256_sub_pd(x0i, t2i);
            __m256d a1r = _mm256_add_pd(x1r, t3r), a1i = _mm256_add_pd(x1i, t3i);
            __m256d a3r = _mm256_sub_pd(x1r, t3r), a3i = _mm256_sub_pd(x1i, t3i);
            __m256d u1r, u1i, u3r, u3i;
            cmulri(u1r, u1i, a1r, a1i, WR1, WI1);
            cmulri(u3r, u3i, a3r, a3i, WR2, WI2);
            __m256d v0, v1;
            RI_JOIN(_mm256_add_pd(a0r, u1r), _mm256_add_pd(a0i, u1i), v0, v1);
            _mm256_storeu_pd((double*)p, v0); _mm256_storeu_pd((double*)(p + 2), v1);
            RI_JOIN(_mm256_sub_pd(a0r, u1r), _mm256_sub_pd(a0i, u1i), v0, v1);
            _mm256_storeu_pd((double*)(p + q), v0); _mm256_storeu_pd((double*)(p + q + 2), v1);
            RI_JOIN(_mm256_add_pd(a2r, u3r), _mm256_add_pd(a2i, u3i), v0, v1);
            _mm256_storeu_pd((double*)(p + bs), v0); _mm256_storeu_pd((double*)(p + bs + 2), v1);
            RI_JOIN(_mm256_sub_pd(a2r, u3r), _mm256_sub_pd(a2i, u3i), v0, v1);
            _mm256_storeu_pd((double*)(p + bs + q), v0); _mm256_storeu_pd((double*)(p + bs + q + 2), v1);
        }
    }
    for (; p + 2 <= e; p += 2) {
        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d t2 = cmul4(_mm256_loadu_pd((const double*)(p + bs)), W0, W0s);
        __m256d t3 = cmul4(_mm256_loadu_pd((const double*)(p + bs + q)), W0, W0s);
        __m256d a0 = _mm256_add_pd(x0, t2), a2 = _mm256_sub_pd(x0, t2);
        __m256d a1 = _mm256_add_pd(x1, t3), a3 = _mm256_sub_pd(x1, t3);
        __m256d u1 = cmul4(a1, W1, W1s), u3 = cmul4(a3, W2, W2s);
        _mm256_storeu_pd((double*)p, _mm256_add_pd(a0, u1));
        _mm256_storeu_pd((double*)(p + q), _mm256_sub_pd(a0, u1));
        _mm256_storeu_pd((double*)(p + bs), _mm256_add_pd(a2, u3));
        _mm256_storeu_pd((double*)(p + bs + q), _mm256_sub_pd(a2, u3));
    }"""
assert old_fwd in s, "bf2Fwd body not found"
s = s.replace(old_fwd, new_fwd, 1)

# ---------------- bf2Inv: 4-cpx re/im 循环 ----------------
old_inv = """    cpx* e = s + q;
    cpx* p = s;
    for (; p + 2 <= e; p += 2) {
        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d x2 = _mm256_loadu_pd((const double*)(p + bs));
        __m256d x3 = _mm256_loadu_pd((const double*)(p + bs + q));
        __m256d a0 = _mm256_add_pd(x0, x1), a1 = cmulconj4(_mm256_sub_pd(x0, x1), W1l, W1h);
        __m256d a2 = _mm256_add_pd(x2, x3), a3 = cmulconj4(_mm256_sub_pd(x2, x3), W2l, W2h);
        _mm256_storeu_pd((double*)p, _mm256_add_pd(a0, a2));
        _mm256_storeu_pd((double*)(p + bs), cmulconj4(_mm256_sub_pd(a0, a2), W0l, W0h));
        _mm256_storeu_pd((double*)(p + q), _mm256_add_pd(a1, a3));
        _mm256_storeu_pd((double*)(p + bs + q), cmulconj4(_mm256_sub_pd(a1, a3), W0l, W0h));
    }"""
new_inv = """    cpx* e = s + q;
    cpx* p = s;
    {   // v5: re/im 局部化, 4 个复数/迭代
        const __m256d WR0 = BCR(w0), WI0 = BCI(w0), WR1 = BCR(w1), WI1 = BCI(w1), WR2 = BCR(w2), WI2 = BCI(w2);
        for (; p + 4 <= e; p += 4) {
            __m256d x0r, x0i, x1r, x1i, x2r, x2i, x3r, x3i;
            RI_SPLIT(_mm256_loadu_pd((const double*)p), _mm256_loadu_pd((const double*)(p + 2)), x0r, x0i);
            RI_SPLIT(_mm256_loadu_pd((const double*)(p + q)), _mm256_loadu_pd((const double*)(p + q + 2)), x1r, x1i);
            RI_SPLIT(_mm256_loadu_pd((const double*)(p + bs)), _mm256_loadu_pd((const double*)(p + bs + 2)), x2r, x2i);
            RI_SPLIT(_mm256_loadu_pd((const double*)(p + bs + q)), _mm256_loadu_pd((const double*)(p + bs + q + 2)), x3r, x3i);
            __m256d a1r, a1i, a3r, a3i;
            cmulconjri(a1r, a1i, _mm256_sub_pd(x0r, x1r), _mm256_sub_pd(x0i, x1i), WR1, WI1);
            cmulconjri(a3r, a3i, _mm256_sub_pd(x2r, x3r), _mm256_sub_pd(x2i, x3i), WR2, WI2);
            __m256d a0r = _mm256_add_pd(x0r, x1r), a0i = _mm256_add_pd(x0i, x1i);
            __m256d a2r = _mm256_add_pd(x2r, x3r), a2i = _mm256_add_pd(x2i, x3i);
            __m256d v0, v1, wr, wi;
            RI_JOIN(_mm256_add_pd(a0r, a2r), _mm256_add_pd(a0i, a2i), v0, v1);
            _mm256_storeu_pd((double*)p, v0); _mm256_storeu_pd((double*)(p + 2), v1);
            cmulconjri(wr, wi, _mm256_sub_pd(a0r, a2r), _mm256_sub_pd(a0i, a2i), WR0, WI0);
            RI_JOIN(wr, wi, v0, v1);
            _mm256_storeu_pd((double*)(p + bs), v0); _mm256_storeu_pd((double*)(p + bs + 2), v1);
            RI_JOIN(_mm256_add_pd(a1r, a3r), _mm256_add_pd(a1i, a3i), v0, v1);
            _mm256_storeu_pd((double*)(p + q), v0); _mm256_storeu_pd((double*)(p + q + 2), v1);
            cmulconjri(wr, wi, _mm256_sub_pd(a1r, a3r), _mm256_sub_pd(a1i, a3i), WR0, WI0);
            RI_JOIN(wr, wi, v0, v1);
            _mm256_storeu_pd((double*)(p + bs + q), v0); _mm256_storeu_pd((double*)(p + bs + q + 2), v1);
        }
    }
    for (; p + 2 <= e; p += 2) {
        __m256d x0 = _mm256_loadu_pd((const double*)p);
        __m256d x1 = _mm256_loadu_pd((const double*)(p + q));
        __m256d x2 = _mm256_loadu_pd((const double*)(p + bs));
        __m256d x3 = _mm256_loadu_pd((const double*)(p + bs + q));
        __m256d a0 = _mm256_add_pd(x0, x1), a1 = cmulconj4(_mm256_sub_pd(x0, x1), W1l, W1h);
        __m256d a2 = _mm256_add_pd(x2, x3), a3 = cmulconj4(_mm256_sub_pd(x2, x3), W2l, W2h);
        _mm256_storeu_pd((double*)p, _mm256_add_pd(a0, a2));
        _mm256_storeu_pd((double*)(p + bs), cmulconj4(_mm256_sub_pd(a0, a2), W0l, W0h));
        _mm256_storeu_pd((double*)(p + q), _mm256_add_pd(a1, a3));
        _mm256_storeu_pd((double*)(p + bs + q), cmulconj4(_mm256_sub_pd(a1, a3), W0l, W0h));
    }"""
assert old_inv in s, "bf2Inv body not found"
s = s.replace(old_inv, new_inv, 1)

if __name__ == "__main__":
    open(r"D:\lc_bench\dh_v5.cpp", "w", encoding="utf-8").write(s)
    c = connect()
    print("build", build(c, s, "dh_v5"))
    rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
    cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in'))
    bad = check(c, "dh_v5", cases)
    print(f"dh_v5: {len(cases)-len(bad)}/{len(cases)} AC bad={bad}", flush=True)
    c.close()
