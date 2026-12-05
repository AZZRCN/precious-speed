"""v9 = v8 + k=14 时把 parse_limbs 与 split_b2 融合 (十六进制直接 -> 14-bit digit)
       省掉 A/B 两个 2MiB 块的清零 + 1.6MB 写 + 1.6MB 读。"""
src = open(r"E:\lc_boost\work\v8.cpp", encoding="utf-8").read()

# 1) 融合函数: 放在 split_b2 之后, merge14 之前
anchor = "// k=14: 32 个 digit"
assert anchor in src
fused = r'''// k==14 时直接把十六进制 token 变成 14-bit digit 流, 跳过 u64 limb 数组:
// 每个 64-bit limb (16 个 hex 字符) 压进 u128 位库, 每次吐出 14 bit。
// digit 序列与 parse_limbs+split_b2 逐位一致 (高位 limb 的未用位补 0)。
static size_t parse_split14(const char* s, int n, double* g, size_t zlim) {
    const int na = (n + 15) >> 4;
    u128 acc = 0;
    int nbits = 0;
    size_t j = 0;
    for (int c = 0; c < na; ++c) {
        const int rem = n - (c << 4);
        const u64 w = (rem >= 16) ? hexfull(s + n - ((size_t)c << 4)) : hexpart(s + rem, rem);
        acc |= (u128)w << nbits;
        nbits += 64;
        while (nbits >= 14) { g[j++] = (double)(u64)(acc & 0x3FFF); acc >>= 14; nbits -= 14; }
    }
    if (nbits) g[j++] = (double)(u64)(acc & 0x3FFF);
    const size_t total = j;
    if (zlim > total) std::memset(g + total, 0, (zlim - total) * 8);
    return total;
}

'''
src = src.replace(anchor, fused + anchor, 1)

# 2) mul_fft 增加可选的 hex 入参
old = "static void mul_fft(const u64* a, int na, const u64* b, int nb, u64* c) {"
assert old in src
src = src.replace(old, "static void mul_fft(const u64* a, int na, const u64* b, int nb, u64* c,\n"
                       "                    const char* sa = nullptr, int la = 0, const char* sb = nullptr, int lb = 0) {", 1)

old = "    const bool same = (a == b) && (na == nb);"
assert old in src
src = src.replace(old, "    const bool same = a && b && (a == b) && (na == nb);\n"
                       "    const bool fuse = (k == 14) && sa && sb;", 1)

old = "    const size_t ta = split_b2(a, FB, na, k, deep ? half : lm);"
assert old in src
src = src.replace(old, "    const size_t ta = fuse ? parse_split14(sa, la, FB, deep ? half : lm)\n"
                       "                           : split_b2(a, FB, na, k, deep ? half : lm);", 1)

old = "        tb = split_b2(b, GB, nb, k, deep ? half : lm);"
assert old in src
src = src.replace(old, "        tb = fuse ? parse_split14(sb, lb, GB, deep ? half : lm)\n"
                       "                   : split_b2(b, GB, nb, k, deep ? half : lm);", 1)

# 3) main 通用路径: 先按 trim 后的 hex 长度算 na/nb/u/k; k==14 时走融合分支
old = """        int na = parse_limbs(a0, la, A);
        int nb = parse_limbs(b0, lb, B);
        while (na > 1 && A[na - 1] == 0) --na;
        while (nb > 1 && B[nb - 1] == 0) --nb;
        if ((na == 1 && A[0] == 0) || (nb == 1 && B[0] == 0)) { char* o = ores(out, 2); *o++ = '0'; *o++ = '\\n'; out = o; continue; }

        const u64 *pa = A, *pb = B;
        int ma = na, mb = nb;
        if (ma < mb) { const u64* t2 = pa; pa = pb; pb = t2; int t3 = ma; ma = mb; mb = t3; }
        if (mb <= 48) mul_bf(pa, ma, pb, mb, Rr);
        else mul_fft(pa, ma, pb, mb, Rr);
        emit(out, Rr, ma + mb, neg);"""
assert old in src, "main block"
new = """        // 先按去掉前导零后的 hex 长度求出 limb 数, 免去为了拿 u/k 而解析两遍
        const char* ha = a0; int l1 = la;
        while (l1 > 1 && *ha == '0') { ++sa; --l1; }
        const char* hb = b0; int l2 = lb;
        while (l2 > 1 && *hb == '0') { ++sb; --l2; }
        if ((l1 == 1 && *ha == '0') || (l2 == 1 && *hb == '0')) { char* o = ores(out, 2); *o++ = '0'; *o++ = '\\n'; out = o; continue; }
        int ma = (l1 + 15) >> 4, mb = (l2 + 15) >> 4;
        if (ma < mb) { const char* ts = ha; ha = hb; hb = ts; int tl = l1; l1 = l2; l2 = tl; int tm = ma; ma = mb; mb = tm; }
        const u32 uu = (u32)ma + (u32)mb;
        if (pick_k(uu) == 14) {
            // 融合路径: 不碰 A/B (省 4 MiB 清零 + 3.2 MB 往返)
            mul_fft(nullptr, ma, nullptr, mb, Rr, ha, l1, hb, l2);
        } else {
            const int na = parse_limbs(ha, l1, A);
            const int nb = parse_limbs(hb, l2, B);
            if (mb <= 48) mul_bf(A, ma, B, mb, Rr);
            else mul_fft(A, ma, B, mb, Rr);
            (void)na; (void)nb;
        }
        emit(out, Rr, ma + mb, neg);"""
src = src.replace(old, new, 1)

open(r"E:\lc_boost\work\v9.cpp", "w", encoding="utf-8").write(src)
print("wrote v9.cpp")
