src = open(r"E:\lc_boost\work\addhex_v3.cpp", encoding="utf-8").read()

variants = {}

# fmtC: compute d, no stores
a = "                utf8placeholder"
v = src.replace(
    "                char* dst = out;\n                *dst = '-';\n                dst += neg;\n"
    "                uint32_t hs = H3.v[(int)rh] >> (8 * (3 - ndh));\n"
    "                __builtin_memcpy(dst, &hs, 4);\n"
    "                hex16_store(rl << (4 * (16 - (d - ndh))), dst + ndh);\n"
    "                out = dst + d;\n                *out++ = '\\n';",
    "                out += d; *out++ = '\\n';")
variants["fmtC"] = v

# fmtA: fixed 16B store instead of hex16_store
v2 = src.replace("hex16_store(rl << (4 * (16 - (d - ndh))), dst + ndh);",
                 "_mm_storeu_si128((__m128i*)(dst + ndh), _mm_set1_epi8('a'));")
variants["fmtA"] = v2

# fmtB: no H3 store
v3 = src.replace("uint32_t hs = H3.v[(int)rh] >> (8 * (3 - ndh));\n                __builtin_memcpy(dst, &hs, 4);",
                 "")
variants["fmtB"] = v3

# fmtD: hex16_store but no variable shift (use rl directly)
v4 = src.replace("hex16_store(rl << (4 * (16 - (d - ndh))), dst + ndh);", "hex16_store(rl, dst + ndh);")
v4 = v4.replace("int d = (int)((bits + 3) >> 2);", "int d = 19;")
variants["fmtD"] = v4

for k, s in variants.items():
    assert s != src, k
    open(rf"E:\lc_boost\work\{k}.cpp", "w", encoding="utf-8").write(s)
    print("wrote", k)
