import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
sftp=c.open_sftp(); sftp.put(r"E:\precious_speed\BEST_20260913\DIV.CPP", f"{R}/src/DIV_DEC_orig.cpp"); sftp.close()
rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/DIV_DEC_orig src/DIV_DEC_orig.cpp 2>/dev/null; ldd bin/DIV_DEC_orig | wc -l; nm -u bin/DIV_DEC_orig | grep -c 'GLIBCXX\|CXXABI'", timeout=2400)
print("DIV_DEC(原件): libs / cxx_syms ->", o.split())
c.close()
