# -*- coding: utf-8 -*-
"""v14: skip the newline scan for the last remaining line (T==1) in adSlowLine."""
src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()
old = """    static void adSlowLine() {
        const __m256i vsp = _mm256_set1_epi8(' ');
        const char *p = iCursor;
        const char *q = scanSpace(p, vsp);
        int isp = int(q - p);
        ++q;
        const char *e = scanSpace(q, vsp);
        int inl = int(e - p);
        oCursor = emitLong(p, isp, inl, oCursor);
        iCursor = p + inl + 1;
    }"""
assert old in src, "adSlowLine"
new = """    static void adSlowLine(size_t tleft) {
        const __m256i vsp = _mm256_set1_epi8(' ');
        const char *p = iCursor;
        const char *q = scanSpace(p, vsp);
        int isp = int(q - p);
        ++q;
        int inl;
        if (tleft == 1) {                       // last line: it ends at iEnd
            inl = int(iEnd - p);
            if (inl > 0 && iEnd[-1] == '\\n') --inl;
        } else {
            inl = int(scanSpace(q, vsp) - p);
        }
        oCursor = emitLong(p, isp, inl, oCursor);
        iCursor = p + inl + 1;
    }"""
src = src.replace(old, new, 1)
src = src.replace("                adSlowLine();", "                adSlowLine(t);")
src = src.replace("            adSlowLine();", "            adSlowLine(t);")
open(r"E:\lc_boost\work\adddec_v14.cpp", "w", encoding="latin-1").write(src)
print("v14 written, calls:", src.count("adSlowLine(t)"))
