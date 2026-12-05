import glob,os,sys
BZ_MIN=160; KD_QMAX=128; BZ_CUTOFF=64; BARRETT_NMIN=512
def lz64(x):
    n=0
    for i in range(63,-1,-1):
        if x>>i&1: return 63-i
    return 64
for f in sorted(glob.glob('/home/azzr/lc/cases_dh/*.in')):
    d=open(f,'rb').read()
    toks=d.split()
    T=int(toks[0]); i=1
    rows=[]
    for k in range(T):
        a=toks[i]; b=toks[i+1]; i+=2
        la=len(a); lb=len(b)
        na=(la+15)//16; nb=(lb+15)//16
        abits=4*la; bbits=4*lb
        # path
        if la<=16 and lb<=16: p='u64'
        elif la<=32 and lb<=16: p='u128'
        elif na==1 and int(a,16)==0: p='zero'
        else:
            qlimb=na-nb+1
            t=(abits-bbits)*10<=bbits*9
            if nb<BZ_MIN or qlimb<=KD_QMAX: p='knuthD'
            elif t: p='newton'
            else: p='bz'
        rows.append((la,lb,na,nb,p))
    from collections import Counter
    cnt=Counter(r[4] for r in rows)
    big=sorted(rows,key=lambda r:-r[0])[:4]
    print(f"{os.path.basename(f)[:-3]:28s} T={T:6d} " + " ".join(f"{k}:{v}" for k,v in cnt.items()), flush=True)
    for r in big:
        print(f"    la={r[0]:7d} lb={r[1]:7d} na={r[2]:6d} nb={r[3]:6d} ratio={r[2]/max(1,r[3]):5.2f} {r[4]}", flush=True)
