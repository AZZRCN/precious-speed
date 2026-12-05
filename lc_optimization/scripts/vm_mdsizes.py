import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
script = r"""
import sys
def mg(fn):
    with open(fn,'rb') as f: data=f.read().split()
    T=int(data[0])
    best=(0,0,0)
    ratios=[]
    for i in range(1,2*T+1,2):
        a=data[i].lstrip(b'-').lstrip(b'0') or b'0'
        b=data[i+1].lstrip(b'-').lstrip(b'0') or b'0'
        n=len(a); m=len(b)
        rl=n+m-1
        tl=2<<(rl-1).bit_length()-1 if rl>1 else 2
        # emulate 2u << log2(rl-1): log2 = floor
        lg=max(0,(rl-1).bit_length()-1)
        tl=2<<lg
        if n+m>best[0]: best=(n+m,n,m)
        ratios.append((tl, rl, rl/tl))
    mx=max(ratios,key=lambda x:x[1])
    return T,best,mx
for case in ['large_small_00','max_max_06','max_max_07','fft_killer_01','fft_killer_00','large_00']:
    T,best,mx=mg(f'/home/azzr/lc/cases_md/{case}.in')
    tl,rl,ratio=mx
    print(f'{case:16s} T={T:6d} max(n+m)={best[0]:7d} (n={best[1]}, m={best[2]})  resultLen={rl:7d}  transformLen={tl:8d}  fill={ratio:.3f}')
"""
open(r"E:\lc_boost\work\_md_sizes.py","w").write(script)
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\_md_sizes.py", f"{R}/src/_md_sizes.py"); sftp.close()
print(run(c, f"cd {R} && python3 src/_md_sizes.py", timeout=600)[1])
c.close()
