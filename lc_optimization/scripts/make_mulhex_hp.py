src = open(r"D:\lc_bench\mulhex_mmap.cpp", encoding="utf-8").read()

old_decl = "alignas(HP) static char outbuf[OUTCAP + 256];"
assert old_decl in src
new_decl = ("alignas(64) static char outbuf_arr_[OUTCAP + 256];\n"
            "static char* outbuf = outbuf_arr_;\n"
            "static char* alloc_out(size_t sz) {\n"
            "#if defined(__linux__)\n"
            "    size_t total = sz + (1u << 21) + 4096;\n"
            "    char* q = (char*)mmap(nullptr, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);\n"
            "    if (q == MAP_FAILED) return nullptr;\n"
            "    char* a = (char*)(((uintptr_t)q + (1u << 21) - 1) & ~((uintptr_t)(1u << 21) - 1));\n"
            "    madvise(a, sz, MADV_HUGEPAGE);\n"
            "    return a;\n"
            "#else\n"
            "    return nullptr;\n"
            "#endif\n"
            "}\n")
src = src.replace(old_decl, new_decl)

src = src.replace("    hugify(outbuf, sizeof outbuf);",
                  "    { char* o = alloc_out(OUTCAP + 256); if (o) outbuf = o; }")
open(r"D:\lc_bench\mulhex_hp.cpp", "w", encoding="utf-8").write(src)
print("mulhex_hp written")
