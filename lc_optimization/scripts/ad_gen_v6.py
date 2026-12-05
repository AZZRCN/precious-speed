"""v6: keep the input/output cursors in locals (no global load/store per case)."""
base = open(r"E:\lc_boost\work\adddec_pf1024.cpp", encoding="latin-1").read()

# writeI64Fast takes the output cursor by reference
old_sig = """    static inline void writeI64Fast(int64_t val) {"""
assert old_sig in base
v6 = base.replace(old_sig, """    static inline void writeI64Fast(int64_t val, char *&op) {""")
v6 = v6.replace("""        std::memcpy(oCursor, sc + 20 - d - neg, 32);
        oCursor += d + neg + 1;""",
                """        std::memcpy(op, sc + 20 - d - neg, 32);
        op += d + neg + 1;""")

# adSlowLine takes both cursors by reference (no global cursor traffic)
old_slow_sig = """    static void adSlowLine(hint::Integer &a, hint::Integer &b) {
        const char *sa = iCursor;"""
assert old_slow_sig in v6
v6 = v6.replace(old_slow_sig, """    static void adSlowLine(hint::Integer &a, hint::Integer &b, const char *&p, char *&op) {
        iCursor = p;
        const char *sa = iCursor;""")
v6 = v6.replace("""        if (dla > 0 && dla <= 18 && dlb > 0 && dlb <= 18) {
            writeI64Fast(va + vb);
        } else {
            a.fromCharRange(sa, sa + nega + dla);
            b.fromCharRange(sb, sb + negb + dlb);
            a += b;
            writeHint(a);
            *oCursor++ = '\\n';
        }
    }""",
                """        if (dla > 0 && dla <= 18 && dlb > 0 && dlb <= 18) {
            writeI64Fast(va + vb, op);
        } else {
            a.fromCharRange(sa, sa + nega + dla);
            b.fromCharRange(sb, sb + negb + dlb);
            a += b;
            oCursor = op;
            writeHint(a);
            *oCursor++ = '\\n';
            op = oCursor;
        }
        p = iCursor;
    }""")

# main: locals p/op
old_main_head = """    while (t--) {
        const char *p = iCursor;
        __builtin_prefetch(p + 1024, 0, 0);"""
assert old_main_head in v6
v6 = v6.replace(old_main_head, """    const char *p = iCursor;
    char *op = oCursor;
    while (t--) {
        __builtin_prefetch(p + 1024, 0, 0);""")

v6 = v6.replace("""            if (__builtin_expect(m1 == 0, 0)) {
                adSlowLine(a, b);
                continue;
            }""",
                """            if (__builtin_expect(m1 == 0, 0)) {
                adSlowLine(a, b, p, op);
                continue;
            }""")
v6 = v6.replace("""        if (__builtin_expect(isp < 0, 0)) {
            adSlowLine(a, b);
            continue;
        }""",
                """        if (__builtin_expect(isp < 0, 0)) {
            adSlowLine(a, b, p, op);
            continue;
        }""")
v6 = v6.replace("""            iCursor = p + inl + 1;
            writeI64Fast(va + vb);
        } else {
            a.fromCharRange(p, p + isp);
            b.fromCharRange(p + isp + 1, p + inl);
            a += b;
            writeHint(a);
            *oCursor++ = '\\n';
            iCursor = p + inl + 1;
        }
    }
    flushOutput();""",
                """            p += inl + 1;
            writeI64Fast(va + vb, op);
        } else {
            oCursor = op;
            a.fromCharRange(p, p + isp);
            b.fromCharRange(p + isp + 1, p + inl);
            a += b;
            writeHint(a);
            *oCursor++ = '\\n';
            op = oCursor;
            p += inl + 1;
        }
    }
    oCursor = op;
    flushOutput();""")

assert "writeI64Fast(va + vb, op)" in v6 and "const char *p = iCursor;" in v6
open(r"E:\lc_boost\work\adddec_v6.cpp", "w", encoding="latin-1").write(v6)
print("v6 written")
