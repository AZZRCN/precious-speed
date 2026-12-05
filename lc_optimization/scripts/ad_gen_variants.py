"""Generate ADD_DEC fast-path variants from the v2 generator with knobs."""
import subprocess
import sys

make = r"E:\lc_boost\work\make_ad_v2.py"
py = r"C:\Users\Administrator\AppData\Local\Programs\Python\Python311\python.exe"


def gen(name, pfd):
    out = r"E:\lc_boost\work\adddec_%s.cpp" % name
    subprocess.run([py, make, out, str(pfd)], check=True)
    return out


if __name__ == "__main__":
    specs = [("pf0", 0), ("pf256", 256), ("pf512", 512), ("pf1024", 1024), ("pf2048", 2048)]
    for n, p in specs:
        gen(n, p)
