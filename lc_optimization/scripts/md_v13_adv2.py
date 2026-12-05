import sys, random
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put
sys.set_int_max_str_digits(2000000)

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
random.seed(20261205)

pairs = []
def add(a, b):
    pairs.append((str(a), str(b)))
edges = [(0,0),(0,1),(1,0),(1,1),(0,10**18),(10**18,0),(10**18-1,10**18-1),
         (10**18,10**18),(10**18+1,10**18+1),(999999999999999999,999999999999999999),
         (10**8-1,10**8-1),(10**8,10**8),(10**8+1,10**8+1),(10**16,10**16),
         (2**64,2**64),(2**64-1,2**64-1)]
for a,b in edges: add(a,b)
add("0000001","0000002"); add("000000000000000000000","000000000000000000000")
for la in (1,2,3,7,8,9,15,16,17):
    for lb in (1,8,9,16,17):
        a=random.randrange(10**(la-1) if la>1 else 1,10**la)
        b=random.randrange(10**(lb-1) if lb>1 else 1,10**lb)
        add(a,b)
big = 10**150000 - 1
add(big,1); add(big,big); add(10**100000+12345,98765); add(10**80000+7,10**80000+11)
add(2**200000,2**7); add(10**60000,10**60000)
add(int("9"*1000),int("9"*1000)); add(int("1"*1000),int("1"*1000))
add(int("90"*500),int("09"*500)); add(int("5"*4999),int("5"*5001))
add(int("7"*1024),int("3"*1024)); add(int("8"*1023),int("9"*1023))
while len(pairs) < 116:
    la=random.choice([1,2,5,8,9,16,17,20,100,1000,5000,20000])
    lb=random.choice([1,2,5,8,9,16,17,20,100,1000,5000,20000])
    add(random.randrange(1,10**la), random.randrange(1,10**lb))

# 逐例验证：原件 vs v13 vs oracle
bad = []
crash_orig = []
for idx, (a, b) in enumerate(pairs):
    inp = f"1\n{a} {b}\n"
    open(r"E:\lc_boost\work\adv1.in", "w", encoding="utf-8").write(inp)
    put(c, r"E:\lc_boost\work\adv1.in", f"{R}/adv1.in")
    rc, o, e = run(c, f"cd {R} && ./bin/dd_base < adv1.in > /tmp/a.out 2>/dev/null; echo rc=$?; "
                      f"./bin/deliver_dec_v13 < adv1.in > /tmp/b.out 2>/dev/null; echo rc=$?; "
                      f"./bin/deliver_dec_v6 < adv1.in > /tmp/c.out 2>/dev/null; echo rc=$?; "
                      f"cmp -s /tmp/a.out /tmp/b.out && echo AB_SAME || echo AB_DIFF; "
                      f"cmp -s /tmp/b.out /tmp/c.out && echo BC_SAME || echo BC_DIFF; cat /tmp/b.out")
    lines = o.strip().splitlines()
    rcs = [l.split("=")[1] for l in lines if l.startswith("rc=")]
    same_ab = "AB_SAME" in o
    same_bc = "BC_SAME" in o
    got = ""
    for l in lines:
        if not l.startswith("rc=") and l not in ("AB_SAME", "AB_DIFF", "BC_SAME", "BC_DIFF"):
            got = l.strip()
    exp = str(int(a) * int(b))
    if rcs[:1] != ["0"]:
        crash_orig.append(idx)
        continue
    if not same_ab or not same_bc or got != exp:
        bad.append((idx, len(a), len(b), rcs, same_ab, same_bc, got[:20] == exp[:20]))
print(f"总用例 {len(pairs)}  原件崩溃 {len(crash_orig)}  {crash_orig[:8]}")
print(f"不一致 {len(bad)}  {bad[:6]}")
c.close()
