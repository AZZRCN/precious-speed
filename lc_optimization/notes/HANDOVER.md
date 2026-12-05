# 续跑指南（给下一轮的我 / 任何接手的 agent）

## 一分钟接手
1. 读 `E:\lc_boost\STATUS_2026-12-04.md`（全部结论与数据）。
2. VM：`ssh azzr@192.168.1.55`（密码 `1234`），工作目录 `/home/azzr/lc`。
3. 本地脚本都在 `E:\lc_boost\work\`，用 `C:\Users\Administrator\AppData\Local\Programs\Python\Python311\python.exe` 跑。

## 常用命令（照抄可用）
```powershell
$py='C:\Users\Administrator\AppData\Local\Programs\Python\Python311\python.exe'
# 正确性（全量 24/23 点）
& $py E:\lc_boost\work\vm_fullcheck.py
# 单文件：上传+编译+跑全部 case（改 vm_check.py 里的 name）
& $py E:\lc_boost\work\vm_check.py <binname>
# 端到端 cycles（small_00 等 4 个点）
& $py E:\lc_boost\work\vm_run.py <本地cpp路径>
# 缺页/周期
& $py E:\lc_boost\work\vm_faults.py <binA> <binB>
# 全 24 点矩阵
& $py E:\lc_boost\work\vm_measure.py <binname>
```
VM 侧单点测量模板：
```bash
cd /home/azzr/lc && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/X < cases/Y.in > /dev/null
```

## 目录约定
- `cases/` = ADD_HEX 24 点；`cases_mh/` = MUL_HEX 23 点（in+out 都在）。
- `src/` 源码，`bin/` 二进制，`out/` 临时。
- 本地题库 `D:\lc-problems`；生成命令：`python generate.py --dev --problem <name>`（要 `PATH` 里有 `D:\lc_toolchain\mingw64\bin`）。

## 已交付
| 题 | 文件 | 指标 | 复验 |
|---|---|---|---|
| ADD_HEX | `deliver\ADD_HEX_v13.cpp` | small_00 14.05M vs 在榜 26.31M（1.87x） | 24/24 AC |
| MUL_HEX | `deliver\MUL_HEX_v2.cpp` | fft_killer_00 62.59M vs 65.3M（-4.2%） | 23/23 AC |

## 陷阱清单（踩过的）
1. `g++ ... | head -N` 会因 SIGPIPE 杀掉编译 → 用 `2>/dev/null; ls bin/X || echo NOBIN`。
2. `#pragma GCC target("tune=znver3")`：ADD 型标量循环 -1.8% 指令；FFT 型（MUL_HEX）无效。保留在 ADD_HEX。
3. THP 在本 VM 上从未生效（`AnonHugePages=0`），`MADV_HUGEPAGE`/2MB 对齐均无效 → 别再试。
4. 输出/输入缓冲改 mmap **输入**有效（MUL_HEX -2.6%，ADD_HEX -1.3ms 量级）；改输出无效。
5. VM 单次测量噪声 ±1.3%，每个配置至少 3 次取最小。
6. judge 换算：`judge_ms ≈ cycles/3.3e9*1000*1.13`（ADD 校准），MUL 侧实测约 ×1.18。

## 未完成（按优先级）
1. MUL_HEX 再 -2%，靶点：`main`(16%) / `split_b2`(6.3%)。
2. DIV_HEX：同分 0.028，重交即回第一；真降需 0.027。
3. DIV_HEX / DIV_DEC / MUL_DEC / ADD_DEC 四题建基线（生成数据 + 上传 + 逐点 perf）。
4. 所有交付件最终交给用户提交，用 LC 回执校准换算系数。
