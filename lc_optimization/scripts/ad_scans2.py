import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
src = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read()
# combined: synthetic isp (drop ' ' mask) + no '-' mask
a = """        uint32_t s0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP)));
        uint32_t s1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP)));"""
b = src.replace(a, "        uint32_t s0 = 0, s1 = 0; (void)VSP;")
b = b.replace("""                int isp1 = int(_tzcnt_u64(sp & lowmask));
                int isp2 = int(_tzcnt_u64(sp & ~lowmask));""",
              """                int isp1 = inl1 >> 1;
                int isp2 = inl1 + 1 + ((inl2 - inl1 - 1) >> 1);""")
b = b.replace("""            inl = int(_tzcnt_u32(n0));
            isp = s0 ? int(_tzcnt_u32(s0)) : -1;""",
              """            inl = int(_tzcnt_u32(n0));
            isp = inl >> 1;""")
b = b.replace("""            inl = 32 + int(_tzcnt_u32(n1));
            isp = s0 ? int(_tzcnt_u32(s0)) : 32 + int(_tzcnt_u32(s1));""",
              """            inl = 32 + int(_tzcnt_u32(n1));
            isp = inl >> 1;""")
open(r"E:\lc_boost\work\adddec_v7nmask.cpp", "w", encoding="latin-1").write(b)


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


put(c, r"E:\lc_boost\work\adddec_v7nmask.cpp", f"{R}/src/v7nmask.cpp")
o = sh(f"cd {R} && rm -f bin/v7nmask; g++ {F} -o bin/v7nmask src/v7nmask.cpp 2>&1|head -3; ls bin/v7nmask")
print(o.strip()[-40:])
for b in ["v7", "v7nmask"]:
    best = {}
    for i in range(5):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases_ad/small_00.in > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-10s cyc=%7.3fM ins=%6.2fM" % (b, best.get('cycles', 0) / 1e6, best.get('instructions', 0) / 1e6), flush=True)

# 3-line batch hit rate
cmd = ("cd " + R + " && python3 - <<'EOF'\n"
       "lines=open('cases_ad/small_00.in','rb').read().split(b'\\n')\n"
       "T=int(lines[0]); L=[len(x)+1 for x in lines[1:1+T]]\n"
       "ok3=0; n3=0; ok2=0; n2=0\n"
       "for i in range(T-2):\n"
       "    n3+=1\n"
       "    if L[i]+L[i+1]+L[i+2] <= 64: ok3+=1\n"
       "for i in range(T-1):\n"
       "    n2+=1\n"
       "    if L[i]+L[i+1] <= 64: ok2+=1\n"
       "print('2-line hit %.3f' % (ok2/n2), ' 3-line(<=64B) hit %.3f' % (ok3/n3))\n"
       "import statistics\n"
       "print('mean line', statistics.mean(L), 'max', max(L))\n"
       "ok3b=0\n"
       "for i in range(T-3):\n"
       "    if L[i]+L[i+1]+L[i+2] <= 96: ok3b+=1\n"
       "print('3-line(<=96B) hit %.3f' % (ok3b/(T-3)))\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=600)
print(o)
c.close()
