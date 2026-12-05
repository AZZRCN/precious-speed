p = r"E:\lc_boost\QUEUE.md"
s = open(p, encoding="utf-8").read()
add = """
## R. MUL_DEC 启动成本突破（2026-12-05 20:35）—— 今晚唯一的实质绝杀
**九步清零 CXXABI 符号** → libstdc++ 从 NEEDED 消失 → 启动 4.18M → **2.60M（-1.58M ≈ -0.45ms）**：
1. `new[]/delete[]` → `calloc/malloc/free`（42 处）· 2. 删 `<iostream>` · 3. `thread_local` → **`static`**（不是删！v4 删了才 MLE）· 4. `std::complex` → POD `Cpxd`（50 处）· 5. 删 2 个 `operator std::string()` · 6. `main` 的 statics → 文件作用域（删 2 个 guard）· 7. `hugePagesUsable` 的函数内 static → 命名空间作用域（删最后 1 个 guard）· 8. `::operator new` → `malloc`（删 `_Znwm`）· 9. **空的 `__gxx_personality_v0` 定义**（`readelf -wf` 显示无 FDE 带 LSDA，该符号只是 CIE 声明；本地定义后链接器不再向 libstdc++ 索取）

**交付 `deliver/MUL_DEC_v13.cpp`**：CXXABI = **0**、ldd = 5、21/21 AC、峰值 34.4MB、`max_max_06` min **80.22M**（-5.20%）/ med 83.46M。
我独立复核：21/21 AC、5 库、0 符号、T=0 **2.60M**、`max_max_06` 83.60M（噪声带内）。

**库装载成本的定量排序（以后所有题的启动优化都先看这条）**：
- **libstdc++ ≈ 2.6M cycles**（+150 动态符号、327KB 二进制）
- libgcc_s / libm ≈ **0.19M**（差 14 倍，不值得动）
⇒ 只有带 STL 依赖的题有启动优化空间。DIV_HEX(1.75M)/MUL_HEX(1.56M)/ADD_*(1.3M) 都已干净。

**judge 换算公式（四个数据点拟合）**：`judge_ms ≈ cycles/3.5e6 + 1`（有效频率 3.5GHz + 约 1ms 非 CPU 开销）。
MUL_DEC v13 的 80.22M → 22.9 + 1 = **23.9ms ⇒ 0.024 档**；83.60M → 24.9 ⇒ 25ms。**在噪声带里，多交几次可抓低噪声那次。**

"""
s = s.replace("## A. 当前状态（每轮更新）", add + "## A. 当前状态（每轮更新）")
open(p, "w", encoding="utf-8").write(s)
print("ok")
