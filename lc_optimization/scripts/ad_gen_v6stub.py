"""Diagnostic: v6 with emitLong stubbed out (small_00 must not use it)."""
src = open(r"E:\lc_boost\work\adddec_v6.cpp", encoding="latin-1").read()
a = src.index("    __attribute__((noinline)) static char *emitLong(")
b = src.index("    __attribute__((always_inline)) static inline char *adEmitOne(")
stub = """    __attribute__((noinline)) static char *emitLong(
        const char *p, int isp, int inl, int nega, int negb, char *op) {
        (void)p; (void)isp; (void)inl; (void)nega; (void)negb;
        *op++ = '0'; *op++ = '\\n';
        return op;
    }

"""
open(r"E:\lc_boost\work\adddec_v6stub.cpp", "w", encoding="latin-1").write(src[:a] + stub + src[b:])
print("stub written")
