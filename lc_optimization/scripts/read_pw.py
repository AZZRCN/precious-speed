import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", encoding="utf-8").read()
L = s.splitlines()

def show(name, cnt=46):
    i = [k for k, l in enumerate(L) if name in l]
    for k in i[:2]:
        print(f"--- {name} @ {k+1} ---")
        for j in range(k, min(len(L), k + cnt)):
            print(f"{j+1:5d}: {L[j][:132]}")

show("static inline void pointwise_scaled", 44)
print()
show("static void ditFlat", 30)
print()
print("FFT_LEAF_LOG =", re.findall(r"#define FFT_LEAF_LOG\s+(\d+)", s))
c.close()
