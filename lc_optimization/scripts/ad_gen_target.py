# -*- coding: utf-8 -*-
"""Build a standalone CORGE target that exercises ADD_DEC's long path only:
parseLimbs (ASCII -> base-1e4 limbs) + limb add/sub + 4-digit table output."""
import re

src = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()


def grab(name, text):
    i = text.index(name)
    # find the matching closing brace of the function body
    j = text.index("{", i)
    depth = 0
    k = j
    while k < len(text):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return text[i:k + 1]
        k += 1
    raise RuntimeError


parts = []
for fn in ["static int parseLimbs(", "static int cmpLimbs(", "static int addLimbs(",
           "static int subLimbs(", "static char *formatLimbs("]:
    parts.append(grab(fn, src))

TABLE = r'''
struct OutTable {
    uint32_t t[10000];
    constexpr OutTable() : t() {
        for (int i = 0; i < 10000; i++)
            t[i] = uint32_t(i / 1000 + '0') | (uint32_t(i / 100 % 10 + '0') << 8) |
                   (uint32_t(i / 10 % 10 + '0') << 16) | (uint32_t(i % 10 + '0') << 24);
    }
};
constexpr OutTable outTable{};
static constexpr int MAXL = 500016;
static uint32_t LA[MAXL + 4], LB[MAXL + 4], LR[MAXL + 4];
'''

MAIN = r'''
int main() {
    static char in[1 << 22];
    static char out[1 << 22];
    size_t n = fread(in, 1, sizeof in, stdin);
    if (n == 0) return 0;
    char *ip = in, *ie = in + n;
    size_t t = 0;
    while (ip < ie && *ip >= '0' && *ip <= '9') t = t * 10 + size_t(*ip++ - '0');
    if (ip < ie && *ip < 0x21) ++ip;
    char *op = out;
    while (t--) {
        char *line = ip;
        char *e = line;
        while (*e != '\n') ++e;
        int inl = int(e - line);
        char *sp = line;
        while (*sp != ' ') ++sp;
        int isp = int(sp - line);
        int nega = (line[0] == '-'), negb = (line[isp + 1] == '-');
        int na = parseLimbs(line + nega, isp - nega, LA);
        int nb = parseLimbs(line + isp + 1 + negb, inl - isp - 1 - negb, LB);
        int nr, sign;
        if (nega == negb) { nr = addLimbs(LA, na, LB, nb, LR); sign = nega; }
        else {
            int c = cmpLimbs(LA, na, LB, nb);
            if (c == 0) { *op++ = '0'; *op++ = '\n'; ip = e + 1; continue; }
            if (c > 0) { nr = subLimbs(LA, na, LB, nb, LR); sign = nega; }
            else { nr = subLimbs(LB, nb, LA, na, LR); sign = negb; }
        }
        op = formatLimbs(LR, nr, sign, op);
        ip = e + 1;
    }
    fwrite(out, 1, size_t(op - out), stdout);
    return 0;
}
'''

out = ("#include <cstdint>\n#include <cstring>\n#include <cstdio>\n#include <immintrin.h>\n\n"
       "namespace {\n" + TABLE + "\n" + "\n".join(parts) + "\n}\n" + MAIN)
open(r"E:\lc_boost\work\longpath_target.cpp", "w", encoding="latin-1").write(out)
print("target written", len(out))
