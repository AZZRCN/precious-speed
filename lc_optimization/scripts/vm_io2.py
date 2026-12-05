import sys, os, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
import statistics

SRC = {
"mm": r'''
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <cstdio>
#include <cstring>
int main(){ struct stat st; if(fstat(0,&st)) return 1; size_t n=st.st_size;
  long pg=sysconf(_SC_PAGESIZE);
  char* res=(char*)mmap(0,n+2*pg,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(res==(void*)-1) return 2;
  void* m=mmap(res+pg,n,PROT_READ,MAP_PRIVATE|MAP_FIXED,0,0);
  if(m==(void*)-1) return 3;
  memcpy(res+pg-64,res+pg,64);
  long s=0; for(size_t i=0;i<n;i+=64) s+=res[pg+i];
  printf("%zu %ld\n",n,s); return 0; }
''',
"rd_hp": r'''
#include <unistd.h>
#include <sys/mman.h>
#include <cstdio>
int main(){ size_t cap=9u<<20;
  char* buf=(char*)mmap(0,cap+ (2u<<20),PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  if(buf==(void*)-1) return 2;
  madvise(buf, cap+(2u<<20), MADV_HUGEPAGE);
  size_t n=0; for(;;){ ssize_t r=read(0,buf+(1u<<20)+n,cap-n); if(r<=0) break; n+=r; }
  long s=0; for(size_t i=0;i<n;i+=64) s+=buf[(1u<<20)+i];
  printf("%zu %ld\n",n,s); return 0; }
''',
"mm_rd": r'''
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <cstdio>
#include <cstring>
int main(){ struct stat st; if(fstat(0,&st)) return 1; size_t n=st.st_size;
  long pg=sysconf(_SC_PAGESIZE);
  char* res=(char*)mmap(0,n+2*pg,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  madvise(res, n+2*pg, MADV_HUGEPAGE);
  mmap(res+pg,n,PROT_READ,MAP_PRIVATE|MAP_FIXED,0,0);
  memcpy(res+pg-64,res+pg,64);
  long s=0; for(size_t i=0;i<n;i+=64) s+=res[pg+i];
  printf("%zu %ld\n",n,s); return 0; }
''',
}
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for k, v in SRC.items():
    with sftp.open(f"{R}/src/{k}.cpp", "w") as f:
        f.write(v)
    run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{k} src/{k}.cpp 2>&1 | head -3; echo RC=$?")
sftp.close()
for b in ["rd", "mm", "rd_hp", "mm_rd"]:
    vals = []
    for i in range(9):
        rc, out, err = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases/small_00.in > /dev/null", timeout=300)
        m = re.search(r"(\d+),,cycles", err)
        if m: vals.append(int(m.group(1)))
    if vals:
        print(f"{b:6s} min={min(vals):,d}  med={int(statistics.median(vals)):,d}")
    else:
        print(f"{b:6s} FAILED")
c.close()
