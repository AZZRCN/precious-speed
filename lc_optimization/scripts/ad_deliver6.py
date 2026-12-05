import hashlib
import shutil

shutil.copyfile(r"E:\lc_boost\work\adddec_v6h.cpp", r"E:\lc_boost\deliver\ADD_DEC_v6.cpp")
h = hashlib.sha256(open(r"E:\lc_boost\deliver\ADD_DEC_v6.cpp", "rb").read()).hexdigest()
print("delivered ADD_DEC_v6.cpp sha256", h)
