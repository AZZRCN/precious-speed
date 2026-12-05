import cmath, random

def idft(X):
    L = len(X)
    return [sum(X[k] * cmath.exp(2j * cmath.pi * n * k / L) for k in range(L)) / L for n in range(L)]

def dft(x):
    L = len(x)
    return [sum(x[n] * cmath.exp(-2j * cmath.pi * n * k / L) for n in range(L)) for k in range(L)]

def maxerr(a, b):
    return max(abs(x - y) for x, y in zip(a, b))

def trial(n, seed=1):
    random.seed(seed)
    L = 2 * n
    a = [random.uniform(-1, 1) for _ in range(n)]
    b = [random.uniform(-1, 1) for _ in range(n)]
    A = [0.0] * L; B = [0.0] * L
    for i in range(n): A[i] = a[i]; B[i] = b[i]
    C = [x * y for x, y in zip(dft(A), dft(B))]
    conv = [c.real for c in idft(C)]
    hi = [conv[n + j] for j in range(n)]        # 想要的后半段
    lo = [conv[j] for j in range(n)]

    # (1) 朴素折叠 + 半长 IDFT
    f1 = [C[j] + C[j + n] for j in range(n)]
    r1 = [c.real for c in idft(f1)]
    e1 = min(maxerr(r1, hi), maxerr(r1, lo))
    # (2) 交替符号折叠
    f2 = [((-1) ** j) * C[j] + C[j + n] for j in range(n)]
    r2 = [c.real for c in idft(f2)]
    e2 = min(maxerr(r2, hi), maxerr(r2, lo))
    # (3) 合法剪枝: 奇偶频谱各一个半长 IDFT + 一级蝶形
    ea = idft([C[2 * j] for j in range(n)])
    ob = idft([C[2 * j + 1] for j in range(n)])
    lo3 = [0.5 * (ea[j] + cmath.exp(2j * cmath.pi * j / L) * ob[j]) for j in range(n)]
    hi3 = [0.5 * (ea[j] - cmath.exp(2j * cmath.pi * j / L) * ob[j]) for j in range(n)]
    e3hi = maxerr([x.real for x in hi3], hi)
    e3lo = maxerr([x.real for x in lo3], lo)
    print(f"n={n:3d} L={L:3d} | fold+halfIDFT err={e1:.2e} | signed-fold err={e2:.2e} | "
          f"legal-prune: hi err={e3hi:.2e} lo err={e3lo:.2e}")

print("=== 折叠+半长IDFT 是否成立（成立则 err 应为 ~1e-15）===")
for n in (8, 16, 32):
    trial(n, seed=n)
print()
print("结论: 前两种(fold / signed-fold)误差 O(1) => 不成立;")
print("      第三种(两个半长 IDFT + 一级蝶形)误差 ~1e-15 => 成立, 但成本 2*T(L/2) ≈ T(L), 只省最后一级 ~1/log2(L)")
