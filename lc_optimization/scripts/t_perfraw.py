import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, REMOTE
c=connect()
run(c, f'cd {REMOTE} && perf stat -e instructions,cycles -x, -o out/perf.txt ./bin/adddec_v8dec < cases_ad/small_00.in > /dev/null; cat out/perf.txt')
c.close()
