import hashlib
import shutil

shutil.copyfile(r"E:\lc_boost\work\adddec_v7.cpp", r"E:\lc_boost\deliver\ADD_DEC_v7.cpp")
h = hashlib.sha256(open(r"E:\lc_boost\deliver\ADD_DEC_v7.cpp", "rb").read()).hexdigest()
n = len(open(r"E:\lc_boost\deliver\ADD_DEC_v7.cpp", "rb").read())
lines = open(r"E:\lc_boost\deliver\ADD_DEC_v7.cpp", encoding="latin-1").read().count("\n")
print("delivered ADD_DEC_v7.cpp sha256", h, "size", n, "lines", lines)
