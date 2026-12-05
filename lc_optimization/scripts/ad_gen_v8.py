"""v8 = v7 + single combined length check (replaces 2 separate range checks)."""
base = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read()

old = """        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa, pb;
            if (__builtin_expect((diga | digb) <= 16, 1)) {"""
assert old in base
new = """        unsigned ulen = (unsigned(diga) - 1) | (unsigned(digb) - 1);
        if (__builtin_expect(ulen < 18, 1)) {
            uint64_t pa, pb;
            if (__builtin_expect(ulen < 16, 1)) {"""
v8 = base.replace(old, new)
open(r"E:\lc_boost\work\adddec_v8.cpp", "w", encoding="latin-1").write(v8)
print("v8 written")
