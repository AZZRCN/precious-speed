import sys, hashlib
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
from dh_lib import R

c = connect()
LOCAL = r"E:\lc_boost\deliver\DIV_HEX_v4.cpp"
sftp = c.open_sftp(); sftp.put(LOCAL, f"{R}/src/DIV_HEX_v4.cpp"); sftp.close()
local_md5 = hashlib.md5(open(LOCAL, "rb").read()).hexdigest()

FLAGS = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
print("=== 1) 重编译交付件 ===")
rc, o, e = run(c, f"cd {R} && {('g++ ' + FLAGS)} -o bin/DIV_HEX_v4_verify src/DIV_HEX_v4.cpp 2>&1 | grep -E 'error' | head; ls -l bin/DIV_HEX_v4_verify bin/v4final | awk '{{print $5, $9}}'", timeout=1800)
print(o)
print("md5(交付源):", local_md5)
print(run(c, f"cd {R} && md5sum bin/DIV_HEX_v4_verify bin/v4final src/DIV_HEX_v4.cpp", timeout=120)[1])

print("=== 2) 28 点逐字节 AC（用重编译出来的二进制）===")
rc, out, err = run(c, f"cd {R} && ls cases_dh/*.in", timeout=120)
cases = sorted(l.split('/')[-1][:-3] for l in out.split() if l.endswith('.in'))
bad = []
for case in cases:
    rc, o, e = run(c, f"cd {R} && ./bin/DIV_HEX_v4_verify < cases_dh/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dh/{case}.out && echo OK || echo BAD", timeout=900)
    if o.strip().splitlines()[-1:] != ["OK"]:
        bad.append(case)
print(f"  28点: {len(cases)-len(bad)}/{len(cases)} AC  bad={bad}")

print("=== 3) 对抗族 + 管道（用重编译出来的二进制）===")
for f, ref in [("rb/adv.in", "0c2df4a45c"), ("rb/worst.in", "2785fa5a968b")]:
    rc, o, e = run(c, f"cd {R} && timeout 300 ./bin/DIV_HEX_v4_verify < {f} > /tmp/v.txt 2>/dev/null; md5sum /tmp/v.txt | cut -c1-12", timeout=600)
    got = o.strip()
    print(f"  {f}: {got}  expect {ref}  -> {'OK' if got == ref else 'MISMATCH'}")
rc, o, e = run(c, f"cd {R} && cat cases_dh/length_ratio_integer_00.in | ./bin/DIV_HEX_v4_verify > /tmp/p.txt 2>/dev/null; cmp -s /tmp/p.txt cases_dh/length_ratio_integer_00.out && echo PIPE_OK || echo PIPE_BAD", timeout=900)
print("  管道:", o.strip())
print("  ldd:", run(c, f"cd {R} && ldd bin/DIV_HEX_v4_verify | wc -l", timeout=60)[1].strip(), "行(无 libstdc++)")
c.close()
