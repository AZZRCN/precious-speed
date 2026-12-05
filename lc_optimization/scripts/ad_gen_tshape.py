# -*- coding: utf-8 -*-
"""Two addLimbs variants written in CORGE's plain carry-loop shape, then feed both."""
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

base = open(r"E:\lc_boost\work\longpath_target.cpp", encoding="latin-1").read()
old = """static int addLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        int mn = na < nb ? na : nb, mx = na > nb ? na : nb;
        const uint32_t *L = (na >= nb) ? a : b;
        uint32_t c = 0;
        int i = 0;
        for (; i < mn; ++i) {
            uint32_t s = a[i] + b[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        for (; i < mx; ++i) {
            uint32_t s = L[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        if (c) r[mx++] = 1;
        return mx;
    }"""
assert old in base, "addLimbs anchor"

VA = """static int addLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        int mx = na > nb ? na : nb;
        unsigned c = 0;
        for (int i = 0; i < mx; i++) {
            unsigned av = (i < na) ? a[i] : 0u;
            unsigned bv = (i < nb) ? b[i] : 0u;
            unsigned s = av + bv + c;
            c = s >= 10000u;
            r[i] = s - c * 10000u;
        }
        if (c) r[mx++] = 1;
        return mx;
    }"""
VB = """static int addLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        int mx = na > nb ? na : nb;
        unsigned c = 0;
        for (int i = 0; i < mx; i++) {
            unsigned av = (i < na) ? a[i] : 0u;
            unsigned bv = (i < nb) ? b[i] : 0u;
            unsigned s = av + bv + c;
            c = (s >= 10000u) ? 1u : 0u;
            r[i] = s - (c ? 10000u : 0u);
        }
        if (c) r[mx++] = 1;
        return mx;
    }"""
for tag, body in [("A", VA), ("B", VB)]:
    open(rf"E:\lc_boost\work\longpath_t{tag}.cpp", "w", encoding="latin-1").write(base.replace(old, body, 1))
    print("variant", tag, "written")

R = "/home/azzr/lc"
c = connect()
F = "-O2 -std=gnu++23 -march=znver3"
for tag in ["A", "B"]:
    put(c, rf"E:\lc_boost\work\longpath_t{tag}.cpp", f"{R}/src/lp_t{tag}.cpp")
    rc, o, e = run(c, f"cd {R} && g++ {F} -o bin/lp_t{tag} src/lp_t{tag}.cpp 2>&1|head -3; ./bin/lp_t{tag} < lp_target.in > /tmp/t{tag}.out; echo rc=$?; wc -c < /tmp/t{tag}.out", timeout=900, quiet=True)
    print(tag, o.replace("\n", " "))
cmd = ("cd " + R + " && python3 - <<'EOF'\n"
       "import sys\n"
       "lines=open('lp_target.in').read().split('\\n')\n"
       "T=int(lines[0]); exp=[str(int(a)+int(b)) for a,b in (l.split() for l in lines[1:1+T])]\n"
       "for tag in 'AB':\n"
       "    got=open('/tmp/t%s.out'%tag).read().split('\\n')[:T]\n"
       "    bad=sum(1 for i in range(T) if got[i]!=exp[i])\n"
       "    print(tag, 'AC' if bad==0 else 'BAD %d'%bad)\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=900, quiet=True)
print(o)
c.close()
