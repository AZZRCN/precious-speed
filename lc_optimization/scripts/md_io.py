import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print("=== 输出大小 ===")
print(run(c, f"cd {R} && ./bin/deliver_dec_v13 < cases_md/max_max_06.in > /tmp/o6.txt 2>/dev/null; "
             f"ls -l /tmp/o6.txt | awk '{{print $5}} bytes'; "
             f"./bin/deliver_dec_v13 < cases_md/max_max_06.in 2>/dev/null | wc -c")[1].strip()[:200])
print("=== fstat(1) 类型（重定向到文件 vs 管道）===")
code = r'''
#include <sys/stat.h>
#include <cstdio>
int main(){ struct stat st; if (fstat(1,&st)) { perror("fstat"); return 1; }
  printf("S_ISREG=%d S_ISFIFO=%d S_ISCHR=%d size=%lld\n",
    (int)S_ISREG(st.st_mode),(int)S_ISFIFO(st.st_mode),(int)S_ISCHR(st.st_mode),(long long)st.st_size);
  return 0; }
'''
open(r"E:\lc_boost\work\fstat1.cpp", "w", encoding="utf-8").write(code)
from vm import put
put(c, r"E:\lc_boost\work\fstat1.cpp", f"{R}/fstat1.cpp")
run(c, f"cd {R} && g++ -O2 -o bin/fstat1 fstat1.cpp 2>&1|head -2")
print("  重定向到文件:", run(c, f"cd {R} && ./bin/fstat1 > /tmp/x.txt; cat /tmp/x.txt")[1].strip()[:80])
print("  管道(判题机形态):", run(c, f"cd {R} && ./bin/fstat1 | cat")[1].strip()[:80])
print("=== strace -c（write 耗时）===")
o = run(c, f"cd {R} && strace -c -f ./bin/deliver_dec_v13 < cases_md/max_max_06.in > /tmp/o6.txt 2>/tmp/strace.txt; "
           f"grep -E 'write|total|faults' /tmp/strace.txt | head -8; tail -3 /tmp/strace.txt", timeout=600)
print(o.strip()[:900])
print("=== 缺页 ===")
print(run(c, f"cd {R} && perf stat -e page-faults,cycles -x, -- ./bin/deliver_dec_v13 < cases_md/max_max_06.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt")[1].strip()[:300])
c.close()
