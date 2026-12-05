import re
src = open(r"E:\lc_boost\work\addhex_v11.cpp", encoding="utf-8").read()

# output buffer as pointer + mmap allocator
src = src.replace(
"alignas(1 << 21) static char outbuf_[OUTCAP + PAD];",
"alignas(64) static char outbuf_arr_[OUTCAP + PAD];\nstatic char* outbuf_ = outbuf_arr_;")

alloc = r'''
static char* alloc_out(size_t sz) {
#ifdef __linux__
    size_t total = sz + (1u << 21) + 4096;
    char* p = (char*)mmap(nullptr, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED) return nullptr;
    char* a = (char*)(((uintptr_t)p + (1u << 21) - 1) & ~((uintptr_t)(1u << 21) - 1));
    madvise(a, sz, MADV_HUGEPAGE);
    return a;
#endif
    return nullptr;
}
'''
src = src.replace("int main() {", alloc + "\nint main() {", 1)
src = src.replace(
"""#ifdef __linux__
    madvise(inbuf_, sizeof(inbuf_), MADV_HUGEPAGE);
    madvise(outbuf_, sizeof(outbuf_), MADV_HUGEPAGE);
#endif""",
"""#ifdef __linux__
    madvise(inbuf_, sizeof(inbuf_), MADV_HUGEPAGE);
    { char* o = alloc_out(OUTCAP + PAD); if (o) outbuf_ = o; }
#endif""")
open(r"E:\lc_boost\work\addhex_v12.cpp", "w", encoding="utf-8").write(src)
print("v12 written")
