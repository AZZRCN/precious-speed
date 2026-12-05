import hashlib
import shutil

src = r"E:\lc_boost\work\adddec_pf1024.cpp"
dst = r"E:\lc_boost\deliver\ADD_DEC_v2.cpp"
shutil.copyfile(src, dst)
h = hashlib.sha256(open(dst, "rb").read()).hexdigest()
print("delivered", dst, "sha256", h)
