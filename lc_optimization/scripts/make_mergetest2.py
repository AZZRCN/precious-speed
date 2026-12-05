src = open(r"E:\lc_boost\work\v3b.cpp", encoding="utf-8").read()
src = src.replace('#include <cstring>', '#include <cstring>\n#include <cstdio>', 1)

# rename merge_b2 (new) -> merge_new, add old implementation, compare on real data
old_impl = """
static void merge_old_ref(u64* f, const double* g, size_t n, int k) {
    size_t i = 0, j = 0; int w = 0; u128 tmp = 0;
    while (i < n) {
        while (w < 64) { tmp += (u128)(u64)(int64_t)(g[j++] + 0.5) << w; w += k; }
        f[i++] = (u64)tmp;
        tmp >>= 64, w -= 64;
    }
}
"""
src = src.replace("static void merge_b2(u64* f, const double* g, size_t n, int k) {",
                  old_impl + "static void merge_b2(u64* f, const double* g, size_t n, int k) {", 1)

anchor = "    merge_b2(c, FB, u, k);"
assert anchor in src
cmp_code = r'''    merge_b2(c, FB, u, k);
    {
        static u64 ref[1 << 18];
        merge_old_ref(ref, FB, u, k);
        size_t bad = 0; size_t first = 0;
        for (size_t z = 0; z < u; ++z) if (ref[z] != c[z]) { if (!bad) first = z; ++bad; }
        fprintf(stderr, "[cmp] k=%d u=%zu bad=%zu first=%zu  new=%016llx ref=%016llx\n",
                k, u, bad, first, (unsigned long long)c[first], (unsigned long long)ref[first]);
    }
'''
src = src.replace(anchor, cmp_code, 1)
open(r"E:\lc_boost\work\mergetest2.cpp", "w", encoding="utf-8").write(src)
print("wrote mergetest2.cpp")
