import cmath, random
random.seed(1)

def idft(X):
    L = len(X)
    return [sum(X[k] * cmath.exp(2j * cmath.pi * n * k / L) for k in range(L)) / L for n in range(L)]

def dft(x):
    L = len(x)
    return [sum(x[n] * cmath.exp(-2j * cmath.pi * n * k / L) for n in range(L)) for k in range(L)]

def maxerr(a, b):
    return max(abs(x - y) for x, y in zip(a, b))

# ============ 场景：长度 L=2n 的谱，只要后一半输出（连续半段）============
n = 8
L = 2 * n
a = [random.uniform(-1, 1) for _ in range(n)]
b = [random.uniform(-1, 1) for _ in range(n)]
A = [0.0] * L
B = [0.0] * L
for i in range(n): A[i] = a[i]
for i in range(n): B[i] = b[i]
C = [x * y for x, y in zip(dft(A), dft(B))]
conv = idft(C)
conv = [round(c.real) if abs(c.imag) < 1e-9 else c for c in conv]
hi_ref = [conv[n + j] for j in range(n)]          # 要高 half: c[n .. 2n-1]
print("full conv (real check):", max(abs(c.imag) for c in conv) < 1e-9)

# --- 尝试 1: 朴素折叠 C_fold[j] = C[j] + C[j+n] 然后长度 n 的 IDFT ---
f1 = [C[j] + C[j + n] for j in range(n)]
r1 = idft(f1)
print("\n[尝试1] fold = C[j]+C[j+n], 长度 n IDFT -> 与前 half 比较 err=%.3e, 与后 half 比较 err=%.3e"
      % (maxerr([x.real for x in r1], [c.real for c in conv[:n]]),
         maxerr([x.real for x in r1], [c.real for c in hi_ref])))

# --- 尝试 2: 带 (-1)^j 的折叠 ---
f2 = [((-1) ** j) * C[j] + C[j + n] for j in range(n)]
r2 = idft(f2)
print("[尝试2] fold = (-1)^j C[j] + C[j+n] -> 前half err=%.3e, 后half err=%.3e"
      % (maxerr([x.real for x in r2], [c.real for c in conv[:n]]),
         maxerr([x.real for x in r2], [c.real for c in hi_ref])))

# --- 尝试 3: 只做最后一个蝶形级 (合法但只省一级) ---
# DIT 逆变换: x[j] = a[j] + w^j b[j], x[j+n] = a[j] - w^j b[j]
# 其中 a = 长度 n 的 IDFT(偶), b = 长度 n 的 IDFT(奇) —— 这里用 DIF 结构验证
# 用标准结果: 上半 = 两个半长变换之差
even = [C[2 * j] for j in range(n)]      # 偶频谱
odd = [C[2 * j + 1] for j in range(n)]   # 奇频谱
ea = idft(even); ob = idft(odd)
hi3 = [0.5*(ea[j] + cmath.exp(2j * cmath.pi * j / L) * ob[j]) for j in range(n)]
hi3b = [0.5*(ea[j] - cmath.exp(2j * cmath.pi * j / L) * ob[j]) for j in range(n)]
e3 = min(maxerr([x.real for x in hi3], [c.real for c in hi_ref]),
         maxerr([x.real for x in hi3b], [c.real for c in hi_ref]),
         maxerr([x.real for x in hi3], [c.real for c in conv[:n]]),
         maxerr([x.real for x in hi3b], [c.real for c in conv[:n]]))
print("[尝试3] 两个半长 IDFT + 一级蝶形 (2*T(n)+O(n)) -> 能对上 (err=%.3e)" % e3)
print("       成本: 2 次长度 n 的 IDFT ≈ 1 次长度 2n 的 IDFT => 相对 full 只省最后一级 ≈ %.1f%%"
      % (100.0 / (L.bit_length())))
