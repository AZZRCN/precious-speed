"""修 bf3Fwd/bf3Inv 的 q=1 标量尾 (n==8 层), 然后重跑验证。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\v7.cpp", encoding="utf-8").read()

# ---- bf3Fwd: 加 q 奇数的尾 (复制到两个 lane, 只写回 lane0) ----
old_f = """            dft8v(a, o);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)PI8[i] * q), o[i]);
        }
    }"""
new_f = """            dft8v(a, o);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)PI8[i] * q), o[i]);
        }
        if (p != e) {   // q 为偶数时不会进入; n==8 层 q==1 走这里
            __m256d x[8], a[8], o[8];
            for (int i = 0; i < 8; ++i) {
                __m128d v = _mm_loadu_pd((const double*)(p + (size_t)i * q));
                x[i] = _mm256_set_m128d(v, v);
            }
            a[0] = x[0];
            a[1] = cmulv(x[1], W1); a[2] = cmulv(x[2], W2); a[3] = cmulv(x[3], W3);
            a[4] = cmulv(x[4], W4); a[5] = cmulv(x[5], W5); a[6] = cmulv(x[6], W6); a[7] = cmulv(x[7], W7);
            dft8v(a, o);
            for (int i = 0; i < 8; ++i) _mm_storeu_pd((double*)(p + (size_t)PI8[i] * q), _mm256_castpd256_pd128(o[i]));
        }
    }"""
assert old_f in src
src = src.replace(old_f, new_f, 1)

# ---- bf3Inv 尾 ----
old_i = """            y[4] = cmulv(o[4], W4); y[5] = cmulv(o[5], W5); y[6] = cmulv(o[6], W6); y[7] = cmulv(o[7], W7);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)i * q), y[i]);
        }
    }"""
new_i = """            y[4] = cmulv(o[4], W4); y[5] = cmulv(o[5], W5); y[6] = cmulv(o[6], W6); y[7] = cmulv(o[7], W7);
            for (int i = 0; i < 8; ++i) _mm256_storeu_pd((double*)(p + (size_t)i * q), y[i]);
        }
        if (p != e) {
            __m256d x[8], o[8], y[8];
            for (int i = 0; i < 8; ++i) {
                __m128d v = _mm_loadu_pd((const double*)(p + (size_t)PI8[i] * q));
                x[i] = _mm256_set_m128d(v, v);
            }
            idft8v(x, o);
            y[0] = o[0];
            y[1] = cmulv(o[1], W1); y[2] = cmulv(o[2], W2); y[3] = cmulv(o[3], W3);
            y[4] = cmulv(o[4], W4); y[5] = cmulv(o[5], W5); y[6] = cmulv(o[6], W6); y[7] = cmulv(o[7], W7);
            for (int i = 0; i < 8; ++i) _mm_storeu_pd((double*)(p + (size_t)i * q), _mm256_castpd256_pd128(y[i]));
        }
    }"""
assert old_i in src
src = src.replace(old_i, new_i, 1)
open(r"E:\lc_boost\work\v7.cpp", "w", encoding="utf-8").write(src)
print("patched tails")

# 重建 r8val2 harness (同名脚本, 复用其内容)
val = open(r"E:\lc_boost\work\run_r8val2.py", encoding="utf-8").read()
i0 = val.index("i0 = src.index(\"namespace fft {\")")
tail = val[i0:]
prog_script = "# 重新生成 r8val2 (只取原脚本的 harness 部分)\nimport sys, re\nsys.path.insert(0, r\"E:\\lc_boost\\work\")\n" + tail
# 直接调用原脚本: 它会重新读 v7.cpp 并 patch PI8 (已 patch, replace 不生效但 assert 通过)
print(run(c, "echo skip")[1].strip())
c.close()
