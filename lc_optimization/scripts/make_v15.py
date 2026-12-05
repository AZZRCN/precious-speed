src = open(r"E:\lc_boost\work\addhex_v11z.cpp", encoding="utf-8").read()
old = """    uint32_t bits = v ? (uint32_t)(64 - _lzcnt_u64(v)) : 0u;
    uint32_t d = (bits + 3) >> 2;
    d += (d == 0);
    char* dst = out;
    *dst = '-';
    dst += sign & (bits != 0);
    hex16_store(v << (4 * (16 - d)), dst);
    out = dst + d;
    *out++ = '\\n';
    return out;
}"""
new = """    uint32_t bits = 63 - (uint32_t)_lzcnt_u64(v | 1);
    uint32_t d = (bits + 3) >> 2;
    uint32_t sh = (uint32_t)(-bits) & 60u;
    char* dst = out;
    *dst = '-';
    dst += sign & (v != 0);
    hex16_store(v << sh, dst);
    out = dst + d;
    *out++ = '\\n';
    return out;
}"""
assert old in src
src = src.replace(old, new)
open(r"E:\lc_boost\work\addhex_v15.cpp", "w", encoding="utf-8").write(src)
print("v15 written")
