# -*- coding: utf-8 -*-
"""v6h: v5 (validated fast path, untouched) + v6's base-1e4 limb long path.
Only adSlowLine's body is replaced; everything else is v5's exact source."""
v5 = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()

# 1) add limb buffers + long-path helpers right before adSlowLine
marker = "    // long / >18-digit line: original token scanning + Integer path"
assert marker in v5
HELPERS = r'''
    // ================= long path: base-1e4 limbs (v6) =================
    static constexpr int MAXL = 500016;
    static uint32_t *LA = nullptr, *LB = nullptr, *LR = nullptr;

    static void initLongBufs() {
        size_t lsz = size_t(MAXL + 4) * 4 * 3;
        void *l = mmap(nullptr, lsz, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (l == MAP_FAILED) {
            static uint32_t fb[(MAXL + 4) * 3];
            l = fb;
        } else {
            madvise(l, lsz, MADV_HUGEPAGE);
        }
        LA = (uint32_t *)l;
        LB = LA + (MAXL + 4);
        LR = LB + (MAXL + 4);
    }

    static int parseLimbs(const char *s, int len, uint32_t *out) {
        const char *end = s + len;
        int n = 0;
        __m128i k0 = _mm_set1_epi8('0');
        __m128i k01 = _mm_set1_epi16(0x010A);
        __m128i k100 = _mm_set1_epi32(0x00010064);
        while (end - s >= 16) {
            end -= 16;
            __m128i d = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)end), k0);
            __m128i t1 = _mm_maddubs_epi16(d, k01);
            __m128i t2 = _mm_madd_epi16(t1, k100);
            t2 = _mm_shuffle_epi32(t2, _MM_SHUFFLE(0, 1, 2, 3));
            _mm_storeu_si128((__m128i *)(out + n), t2);
            n += 4;
        }
        int rem = int(end - s);
        if (rem > 0) {
            int first = rem & 3;
            if (first == 0) first = 4;
            for (int k = rem - 4; k >= first; k -= 4) {
                uint32_t v = 0;
                for (int j = 0; j < 4; j++) v = v * 10 + uint32_t(s[k + j] - '0');
                out[n++] = v;
            }
            uint32_t v = 0;
            for (int j = 0; j < first; j++) v = v * 10 + uint32_t(s[j] - '0');
            out[n++] = v;
        }
        while (n > 1 && out[n - 1] == 0) --n;
        return n;
    }

    static int cmpLimbs(const uint32_t *a, int na, const uint32_t *b, int nb) {
        if (na != nb) return na > nb ? 1 : -1;
        for (int i = na - 1; i >= 0; --i)
            if (a[i] != b[i]) return a[i] > b[i] ? 1 : -1;
        return 0;
    }

    static int addLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        int mn = na < nb ? na : nb, mx = na > nb ? na : nb;
        const uint32_t *L = (na >= nb) ? a : b;
        uint32_t c = 0;
        int i = 0;
        for (; i < mn; ++i) {
            uint32_t s = a[i] + b[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        for (; i < mx; ++i) {
            uint32_t s = L[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        if (c) r[mx++] = 1;
        return mx;
    }

    static int subLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        uint32_t br = 0;
        int i = 0;
        for (; i < nb; ++i) {
            uint32_t bi = b[i] + br;
            uint32_t ai = a[i];
            br = ai < bi;
            r[i] = ai - bi + br * 10000u;
        }
        for (; i < na; ++i) {
            uint32_t ai = a[i];
            uint32_t d1 = ai - br;
            uint32_t nb2 = ai < br;
            r[i] = d1 + nb2 * 10000u;
            br = nb2;
        }
        int n = na;
        while (n > 1 && r[n - 1] == 0) --n;
        return n;
    }

    static char *formatLimbs(const uint32_t *r, int n, int sign, char *op) {
        if (sign && !(n == 1 && r[0] == 0)) *op++ = '-';
        uint32_t top = r[n - 1];
        char buf[4];
        std::memcpy(buf, &hint::outTable.t[top], 4);
        int skip = 0;
        while (skip < 3 && buf[skip] == '0') ++skip;
        std::memcpy(op, buf + skip, size_t(4 - skip));
        op += 4 - skip;
        for (int i = n - 2; i >= 0; --i) {
            std::memcpy(op, &hint::outTable.t[r[i]], 4);
            op += 4;
        }
        *op++ = '\n';
        return op;
    }

    // SIMD scan for the next byte <= ' '
    static inline const char *scanSpace(const char *q, __m256i vsp) {
        for (;;) {
            __m256i vv = _mm256_loadu_si256((const __m256i *)q);
            uint32_t m = uint32_t(_mm256_movemask_epi8(
                _mm256_cmpeq_epi8(_mm256_max_epu8(vv, vsp), vsp)));
            if (m) return q + _tzcnt_u32(m);
            q += 32;
        }
    }

''' + marker
v5 = v5.replace(marker, HELPERS)

# 2) replace adSlowLine's body
old_body = """    static void adSlowLine(hint::Integer &a, hint::Integer &b) {
        const char *sa = iCursor;
        size_t dla;
        size_t nega = size_t(*sa == '-');
        int64_t va = parseSIMD(sa + nega, dla);
        va = nega ? -va : va;
        iCursor = sa + nega + dla;
        if (iCursor < iEnd && *iCursor < 0x21) iCursor++;

        const char *sb = iCursor;
        size_t dlb;
        size_t negb = size_t(*sb == '-');
        int64_t vb = parseSIMD(sb + negb, dlb);
        vb = negb ? -vb : vb;
        iCursor = sb + negb + dlb;
        if (iCursor < iEnd && *iCursor < 0x21) iCursor++;

        if (dla > 0 && dla <= 18 && dlb > 0 && dlb <= 18) {
            writeI64Fast(va + vb, oCursor);
        } else {
            a.fromCharRange(sa, sa + nega + dla);
            b.fromCharRange(sb, sb + negb + dlb);
            a += b;
            writeHint(a);
            *oCursor++ = '\\n';
        }
    }"""
assert old_body in v5, "adSlowLine body not found"
new_body = """    static void adSlowLine(hint::Integer &a, hint::Integer &b) {
        (void)a; (void)b;
        const __m256i vsp = _mm256_set1_epi8(' ');
        const char *p = iCursor;
        const char *q = scanSpace(p, vsp);
        int isp = int(q - p);
        ++q;
        const char *e = scanSpace(q, vsp);
        int inl = int(e - p);
        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');
        const char *as = p + nega;
        int la = isp - nega;
        const char *bs = p + isp + 1 + negb;
        int lb = inl - isp - 1 - negb;
        int na = parseLimbs(as, la, LA);
        int nb = parseLimbs(bs, lb, LB);
        int nr, sign;
        if (nega == negb) {
            nr = addLimbs(LA, na, LB, nb, LR);
            sign = nega;
        } else {
            int c = cmpLimbs(LA, na, LB, nb);
            if (c == 0) {
                *oCursor++ = '0';
                *oCursor++ = '\\n';
                iCursor = p + inl + 1;
                return;
            }
            if (c > 0) { nr = subLimbs(LA, na, LB, nb, LR); sign = nega; }
            else { nr = subLimbs(LB, nb, LA, na, LR); sign = negb; }
        }
        oCursor = formatLimbs(LR, nr, sign, oCursor);
        iCursor = p + inl + 1;
    }"""
v5 = v5.replace(old_body, new_body)

# 3) call initLongBufs at the start of main
v5 = v5.replace("int main() {\n    initInput();", "int main() {\n    initLongBufs();\n    initInput();")
assert "initLongBufs();" in v5

open(r"E:\lc_boost\work\adddec_v6h.cpp", "w", encoding="latin-1").write(v5)
print("v6h written", len(v5))
