import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\longpath_target.cpp", f"{R}/src/lp_target.cpp")
put(c, r"E:\lc_boost\work\longpath_target.in", f"{R}/lp_target.in")
rc, o, e = run(c, f"cd {R} && g++ {F} -o bin/lp_target src/lp_target.cpp 2>&1|head -6; ls bin/lp_target", timeout=900, quiet=True)
print(o, e[:300])
rc, o, e = run(c, f"cd {R} && ./bin/lp_target < lp_target.in > /tmp/lp.out; echo rc=$?; wc -c < /tmp/lp.out", timeout=600, quiet=True)
print(o)
# python oracle check
cmd = ("cd " + R + " && python3 - <<'EOF'\n"
       "import sys\n"
       "sys.set_int_max_str_digits(0)\n"
       "lines=open('lp_target.in').read().split('\\n')\n"
       "T=int(lines[0]); exp=[]\n"
       "for l in lines[1:1+T]:\n"
       "    a,b=l.split()\n"
       "    exp.append(str(int(a)+int(b)))\n"
       "got=open('/tmp/lp.out').read().split('\\n')[:T]\n"
       "bad=sum(1 for i in range(T) if got[i]!=exp[i])\n"
       "print('AC', T-bad, '/', T)\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=900, quiet=True)
print(o)
c.close()
