# -*- coding: utf-8 -*-
"""Instrument DIV_DEC's outer division loop (iterations, path mix, absSubMul1 calls,
qhat corrections).  Prints DIVSTAT at exit to stderr."""
import re
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect

R = "/home/azzr/lc"
c = connect()
sftp = c.open_sftp()
with sftp.open(f"{R}/src/DIV_DEC_orig.cpp", "r") as f:
    src = f.read().decode("latin-1")
sftp.close()
src = src.replace("\r\n", "\n")

STATS = r'''
// ================= instrumentation (temporary) =================
namespace {
struct DivStats {
    unsigned long long iter = 0, sub = 0, retry = 0, d3 = 0, hi_ge = 0;
    unsigned long long basic = 0, basic16 = 0, newton = 0, mu = 0, calls = 0;
    unsigned long long maxlen1 = 0, maxlen2 = 0, sumlen1 = 0, sumlen2 = 0;
    ~DivStats() {
        std::fprintf(stderr,
            "DIVSTAT calls=%llu basic=%llu basic16=%llu newton=%llu mu=%llu | "
            "iter=%llu sub=%llu retry=%llu d3=%llu hi_ge=%llu | "
            "maxlen1=%llu maxlen2=%llu avglen1=%.1f avglen2=%.1f\n",
            calls, basic, basic16, newton, mu, iter, sub, retry, d3, hi_ge,
            maxlen1, maxlen2,
            calls ? double(sumlen1) / calls : 0.0, calls ? double(sumlen2) / calls : 0.0);
    }
} g_stats;
}
'''

anchor = "namespace hint"
assert anchor in src, "hint anchor"
if "#include <cstdio>" not in src:
    src = "#include <cstdio>\n" + src
src = src.replace(anchor, STATS + "\n" + anchor, 1)

pairs = [
("""            while (quot_idx > 0)
            {
                quot_idx--;""",
 """            while (quot_idx > 0)
            {
                g_stats.iter++;
                quot_idx--;"""),
("""                bool bf = absSubMul1<PADDED>(dividend_span, divisor, qhat);
                while (bf)
                {
                    qhat--;""",
 """                g_stats.sub++;
                bool bf = absSubMul1<PADDED>(dividend_span, divisor, qhat);
                while (bf)
                {
                    g_stats.retry++;
                    qhat--;"""),
("""                    while (rhat < Limb2(BASE) &&
                           qh * Limb2(divisor_high2) > rhat * Limb2(BASE) + u2)
                    {
                        qh--;""",
 """                    while (rhat < Limb2(BASE) &&
                           qh * Limb2(divisor_high2) > rhat * Limb2(BASE) + u2)
                    {
                        g_stats.d3++;
                        qh--;"""),
("""                if (high1 >= divisor_high)
                {
                    qh = BASE - 1;""",
 """                if (high1 >= divisor_high)
                {
                    g_stats.hi_ge++;
                    qh = BASE - 1;"""),
]
for a, b in pairs:
    assert a in src, a[:50]
    src = src.replace(a, b, 1)

a = """        void absDivRem(const Integer &divisor, Integer &quotient, Integer &remainder) const
        {
            size_t len1 = this->length(), len2 = divisor.length();"""
assert a in src
src = src.replace(a, """        void absDivRem(const Integer &divisor, Integer &quotient, Integer &remainder) const
        {
            size_t len1 = this->length(), len2 = divisor.length();
            g_stats.calls++;
            g_stats.sumlen1 += len1; g_stats.sumlen2 += len2;
            if (len1 > g_stats.maxlen1) g_stats.maxlen1 = len1;
            if (len2 > g_stats.maxlen2) g_stats.maxlen2 = len2;""", 1)

for name, tag in [("absDivBasicCore<true>(dividend_span, divisor_span, quot_span);", "basic16"),
                  ("absDivBasicCore<false>(dividend_span, divisor_span, quot_span);", "basic"),
                  ("absDivNewtonCore1(dividend_span, divisor_span, quot_span);", "newton")]:
    assert name in src, name
    src = src.replace(name, "g_stats.%s++;\n                        %s" % (tag, name), 1)

m = re.search(r"\n(\s*)(muDiv\w*\([^;\n]*\);)", src)
if m:
    src = src[:m.start()] + "\n" + m.group(1) + "g_stats.mu++;" + src[m.start():]
    print("mu instrumented:", m.group(2)[:70])
else:
    print("WARNING: mu call site not found")

sftp = c.open_sftp()
with sftp.open(f"{R}/src/div_instr.cpp", "w") as f:
    f.write(src.encode("latin-1"))
sftp.close()
print("div_instr.cpp written", len(src))
c.close()
