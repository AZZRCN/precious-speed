import hashlib
import shutil

shutil.copyfile(r"E:\lc_boost\work\adddec_v7s.cpp", r"E:\lc_boost\deliver\ADD_DEC_v8.cpp")
h = hashlib.sha256(open(r"E:\lc_boost\deliver\ADD_DEC_v8.cpp", "rb").read()).hexdigest()
n = len(open(r"E:\lc_boost\deliver\ADD_DEC_v8.cpp", "rb").read())
lines = open(r"E:\lc_boost\deliver\ADD_DEC_v8.cpp", encoding="latin-1").read().count("\n")
print("delivered ADD_DEC_v8.cpp sha256", h, "size", n, "lines", lines)
