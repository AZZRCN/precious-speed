import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
tests = [("addhex_v13","cases","small_00"),("mulhex_mmap","cases_mh","large_small_00"),("dh_ll11","cases_dh","length_ratio_integer_00")]
for b, cdir, case in tests:
    rc,o,e = run(c, f"cd {R} && cat {cdir}/{case}.in | ./bin/{b} > /tmp/pipe.txt 2>/dev/null; cmp -s /tmp/pipe.txt {cdir}/{case}.out && echo PIPE_OK || echo PIPE_FAIL", timeout=900)
    print(f"{b:14s} {o.strip().splitlines()[-1]}")
c.close()
