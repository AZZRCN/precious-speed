src = open(r"E:\lc_boost\work\addhex_v4.cpp", encoding="utf-8").read()
V = {}

# exp1: no H3 store (assume ndh==0)
v = src.replace(
"""    uint32_t hs = H3.v[(int)rh] >> (8 * (3 - ndh));
    __builtin_memcpy(dst, &hs, 4);
    hex16_store(rl << (4 * (16 - (d - ndh))), dst + ndh);""",
"""    hex16_store(rl << (4 * (16 - d)), dst);""")
assert v != src
V["e1"] = v

# exp2: branchless add/sub
v = src.replace(
"""    uint64_t rh, rl;
    int sign;
    if (sa == sb) {
        rl = al + bl;
        rh = ah + bh + (rl < al);
        sign = sa;
    } else {
        bool age = (ah != bh) ? (ah > bh) : (al >= bl);
        if (age) {
            rl = al - bl;
            rh = ah - bh - (al < bl);
            sign = sa;
        } else {
            rl = bl - al;
            rh = bh - ah - (bl < al);
            sign = sb;
        }
    }""",
"""    uint64_t s_lo = al + bl, s_hi = ah + bh + (al + bl < al);
    uint64_t d_lo = al - bl, d_hi = ah - bh - (al < bl);
    bool ge = (ah != bh) ? (ah > bh) : (al >= bl);
    uint64_t n_lo = ~d_lo + 1, n_hi = ~d_hi + (n_lo == 0);
    uint64_t m_lo = ge ? d_lo : n_lo, m_hi = ge ? d_hi : n_hi;
    int sgn_m = ge ? sa : sb;
    bool diff = (sa != sb);
    uint64_t rh = diff ? m_hi : s_hi;
    uint64_t rl = diff ? m_lo : s_lo;
    int sign = diff ? sgn_m : sa;""")
assert v != src
V["e2"] = v

# exp3: 64-bit path when both <= 16 (branch), else current
v = src.replace("""    // ---- fast u128 path ----""",
"""    if (la <= 16 && lb <= 16) {
        uint64_t a64 = hexpart(line + isp, la);
        uint64_t b64 = hexpart(line + total, lb);
        uint64_t r;
        int sign;
        if (sa == sb) { r = a64 + b64; sign = sa; }
        else if (a64 >= b64) { r = a64 - b64; sign = sa; }
        else { r = b64 - a64; sign = sb; }
        int bits = r ? 64 - (int)_lzcnt_u64(r) : 0;
        int d = (bits + 3) >> 2;
        d += (d == 0);
        int neg = sign & (bits != 0);
        char* dst = out;
        *dst = '-';
        dst += neg;
        hex16_store(r << (4 * (16 - d)), dst);
        out = dst + d;
        *out++ = '\\n';
        return out;
    }

    // ---- fast u128 path ----""")
assert v != src
V["e3"] = v

for k, s in V.items():
    open(rf"E:\lc_boost\work\{k}.cpp", "w", encoding="utf-8").write(s)
    print("wrote", k)
