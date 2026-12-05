"""v6bf: pure v6 + branchless 17-18 digit fixup (removes the mispredicting branch)."""
src = open(r"E:\lc_boost\work\adddec_v6.cpp", encoding="latin-1").read()
old = """        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa, pb;
            if (__builtin_expect((diga | digb) <= 16, 1)) {
                decParse2(p + isp, diga, p + inl, digb, pa, pb);
            } else {
                pa = (diga <= 16) ? decParse16(p + isp, diga) : decParse18(p + isp, diga);
                pb = (digb <= 16) ? decParse16(p + inl, digb) : decParse18(p + inl, digb);
            }"""
assert old in src, "anchor"
new = """        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa, pb;
            {
                uint32_t la16 = (diga > 16) ? 16u : uint32_t(diga);
                uint32_t lb16 = (digb > 16) ? 16u : uint32_t(digb);
                decParse2(p + isp, int(la16), p + inl, int(lb16), pa, pb);
                uint32_t sA = *(const uint16_t *)(p + nega);
                uint32_t sB = *(const uint16_t *)(p + isp + 1 + negb);
                uint64_t a0 = uint64_t((sA & 0xFFu) - '0'), a1 = uint64_t(((sA >> 8) & 0xFFu) - '0');
                uint64_t b0 = uint64_t((sB & 0xFFu) - '0'), b1 = uint64_t(((sB >> 8) & 0xFFu) - '0');
                uint64_t hA = (diga == 18) ? (a0 * 10 + a1) : a0;
                uint64_t hB = (digb == 18) ? (b0 * 10 + b1) : b0;
                hA &= uint64_t(-int64_t(diga > 16));
                hB &= uint64_t(-int64_t(digb > 16));
                pa += hA * 10000000000000000ULL;
                pb += hB * 10000000000000000ULL;
            }"""
src = src.replace(old, new)
open(r"E:\lc_boost\work\adddec_v6bf.cpp", "w", encoding="latin-1").write(src)
print("v6bf written")
