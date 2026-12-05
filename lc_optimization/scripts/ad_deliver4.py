import hashlib
import shutil

src = r"E:\lc_boost\work\adddec_v12.cpp"
dst = r"E:\lc_boost\deliver\ADD_DEC_v4.cpp"
shutil.copyfile(src, dst)
print("delivered", dst, "sha256", hashlib.sha256(open(dst, "rb").read()).hexdigest(),
      "size", len(open(dst, "rb").read()))
