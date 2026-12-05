import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect

R = "/home/azzr/lc"
c = connect()
sftp = c.open_sftp()
with sftp.open(f"{R}/src/DIV_DEC_orig.cpp", "r") as f:
    src = f.read().decode("latin-1")
sftp.close()
i = src.index("absDivBasicCore(Span dividend")
print(repr(src[i-200:i+160]))
c.close()
