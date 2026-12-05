import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
print(run(c, "which objdump python3 gawk 2>/dev/null; echo ---")[1].strip()[:200])
rc, o, e = run(c, f'cd {R} && {CXX} -S -o /tmp/md.s src/md_v3.cpp 2>&1 | grep error | head -3; '
                  f'ls -la /tmp/md.s; grep -c "difRecursive" /tmp/md.s; grep -n "^_ZN6detail15TransformHelper12difRecursive\\|^_ZN6detail15TransformHelper12ditRecursive" /tmp/md.s | head', timeout=1800)
print(o.strip()[:600])
c.close()
