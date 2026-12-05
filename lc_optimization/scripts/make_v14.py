src = open(r"E:\lc_boost\work\addhex_v11z.cpp", encoding="utf-8").read()
start = src.index("    if (la > 16 || lb > 16) {")
end = src.index("    // 64-bit fast path (<=16 digits each)")
new = r'''    if (la > 16 || lb > 16) {
        if (la > 18 || lb > 18) return emit_general(line, total, out);
        uint64_t al = hexpart(ae, la > 16 ? 16 : la);
        uint64_t ah = la > 16 ? hexpart(ae - 16, la - 16) : 0;
        uint64_t bl = hexpart(be, lb > 16 ? 16 : lb);
        uint64_t bh = lb > 16 ? hexpart(be - 16, lb - 16) : 0;
        uint64_t rh, rl;
        int sign;
        if (sa == sb) {
            rl = al + bl;
            rh = ah + bh + (rl < al);
            sign = sa;
        } else {
            bool ge = (ah != bh) ? (ah > bh) : (al >= bl);
            if (ge) {
                rl = al - bl;
                rh = ah - bh - (al < bl);
                sign = sa;
            } else {
                rl = bl - al;
                rh = bh - ah - (bl < al);
                sign = sb;
            }
        }
        if (rh == 0) {
            uint32_t bits = rl ? (uint32_t)(64 - _lzcnt_u64(rl)) : 0u;
            uint32_t d = (bits + 3) >> 2;
            d += (d == 0);
            char* dst = out;
            *dst = '-';
            dst += sign & (bits != 0);
            hex16_store(rl << (4 * (16 - d)), dst);
            out = dst + d;
            *out++ = '\n';
            return out;
        }
        int dh = 64 - (int)_lzcnt_u64(rh);
        int d = (64 + dh + 3) >> 2;
        int ndh = d - 16;
        char* dst = out;
        *dst = '-';
        dst += sign;
        uint32_t hs = H3.v[(int)rh] >> (8 * (3 - ndh));
        __builtin_memcpy(dst, &hs, 4);
        hex16_store(rl << (4 * (16 - (d - ndh))), dst + ndh);
        out = dst + d;
        *out++ = '\n';
        return out;
    }

'''
src = src[:start] + new + src[end:]
open(r"E:\lc_boost\work\addhex_v14.cpp", "w", encoding="utf-8").write(src)
print("v14 written")
