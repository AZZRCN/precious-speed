import sys
src = open(r"E:\lc_boost\work\addhex_v11z.cpp", encoding="utf-8").read()
old = """    uint64_t v;
    int sign;
    bool carry = false;
    if (sa == sb) {
        v = a + b;
        carry = (v < a);
        sign = sa;
    } else if (a >= b) {
        v = a - b;
        sign = sa;
    } else {
        v = b - a;
        sign = sb;
    }"""
new = """    uint64_t s = a + b;
    uint64_t df = a - b;
    bool ge = (a >= b);
    uint64_t mag = ge ? df : (0ULL - df);
    bool diff = (sa != sb);
    uint64_t v = diff ? mag : s;
    int sign = diff ? (ge ? sa : sb) : sa;
    bool carry = !diff & (s < a);"""
assert old in src
open(r"E:\lc_boost\work\addhex_v16.cpp", "w", encoding="utf-8").write(src.replace(old, new))
print("v16 written")
