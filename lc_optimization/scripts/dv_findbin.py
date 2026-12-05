import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh("cd " + R + " && ls bin | grep -i -E 'divdec|ddec|div_dec|dd_' | head -10", timeout=600))
# find the reference binary and measure
for b in ["divdec_orig", "DIV_DEC_orig", "divdec"]:
    o = sh(f"cd {R} && test -x bin/{b} && echo FOUND {b}")
    if "FOUND" in o:
        print(o.strip())
c.close()
