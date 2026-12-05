import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print(run(c, "ls -la /home/azzr/gccg/shrinkc /home/azzr/gccg/gccg_test.py /home/azzr/gccg/shrink_cpp/tools/gen_protect.sh 2>&1 | head -5")[1].strip()[:400])
put(c, r"E:\precious_speed\BEST_20260913\DIV.CPP", f"{R}/src/dd_shrink_in.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f"cd {R} && mkdir -p sh && cp src/dd_shrink_in.cpp sh/div.cpp && cd sh && "
                  f"bash /home/azzr/gccg/shrink_cpp/tools/gen_protect.sh div.cpp protect.txt -std=c++23 -march=x86-64-v3 2>&1 | head -5; "
                  f"ls -la protect.txt 2>/dev/null; echo GEN_DONE", timeout=1800)
print("gen_protect:", o.strip()[-400:])
rc, o, e = run(c, f"cd {R}/sh && /home/azzr/gccg/shrinkc div.cpp div_out.cpp --unreadable --protect-file protect.txt 2>&1 | tail -8; ls -la div_out.cpp 2>/dev/null; echo SHRINK_DONE", timeout=1800)
print("shrinkc:", o.strip()[-600:])
c.close()
