import sys, os, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

SRC = {
"rd": r'''
#include <unistd.h>
#include <cstdio>
#include <cstring>
static char buf[9<<20];
int main(){ size_t n=0; for(;;){ ssize_t r=read(0,buf+n,sizeof(buf)-n); if(r<=0) break; n+=r; } printf("%zu\n",n); return 0; }
''',
"mm": r'''
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <cstdio>
int main(){ struct stat st; if(fstat(0,&st)) return 1; size_t n=st.st_size;
  long pg=sysconf(_SC_PAGESIZE);
  char* res=(char*)mmap(0,n+2*pg,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(res==MAP_FAILED) return 2;
  void* m=mmap(res+pg,n,PROT_READ,MAP_PRIVATE|MAP_FIXED,0,0);
  if(m==MAP_FAILED) return 3;
  memcpy(res+pg-64,res+pg,64);
  long s=0; for(size_t i=0;i<n;i+=64) s+=res[pg+i];
  printf("%zu %ld\n",n,s); return 0; }
''',
"nullp": r'''
#include <cstdio>
int main(){ return 0; }
''',
}

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for k, v in SRC.items():
    p = f"{R}/src/{k}.cpp"
    with sftp.open(p, "w") as f:
        f.write(v)
    run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{k} src/{k}.cpp; echo RC=$?")
sftp.close()

import statistics
for b in ["nullp", "rd", "mm"]:
    vals = []
    for i in range(7):
        rc, out, err = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=300)
        m = re.search(r"(\d+),,cycles", err)
        if m: vals.append(int(m.group(1)))
    print(f"{b:6s} min={min(vals):,d} cycles  med={int(statistics.median(vals)):,d}")
c.close()
