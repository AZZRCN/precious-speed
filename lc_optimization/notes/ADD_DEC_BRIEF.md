# ADD_DEC 交接简报（给下一个实现者）

> Library Checker `addition_of_big_integers` 的性能攻坚现状。
> 最后更新：2026-12-05，当前榜一 0.006s。

---

## 1. 题目

- URL: `https://judge.yosupo.jp/problem/addition_of_big_integers`
- 输入：第一行 `T`，随后 `T` 行，每行两个十进制整数 `a b`（可带 `-` 号，可能很长，最长约 \(10^6\) 位）
- 输出：每个 `a+b` 一行，十进制，无前导零（`0` 输出 `0`，不是 `-0`）
- 难度：T 可达 20 万，单个数可达 100 万位

## 2. 榜上现状

| | 用时 | 提交 id | 文件 |
|---|---|---|---|
| **我们（榜一）** | **0.006 s** | 421773 | `ADD_DEC_v7.cpp` |
| 原作者 2026-08 | 0.007 s | 390082 | `ADD.CPP`（199KB） |
| Rohan_Kapri 2026-09 | 0.013 s | 406181 | — |

**判题机取单 case 最大值**（不是总和）。当前绑定点是 `small_00` = **6 ms**，其余 21 个点全部 ≤5ms。
**要再进一档（5ms）只需把 `small_00` 再压 17%。**

## 3. 机器与编译

### 判题机
- **AMD EPYC 7B13（Zen 3，Milan）**，只有 AVX2，**没有 AVX-512**
- 内存限制 **1024 MiB**（超了直接 RE，本次已踩过一次）
- 判题编译命令（来自 `library-checker-judge/langs/langs.toml`）：
  ```
  g++ -O2 -std=c++23 -DEVAL -DONLINE_JUDGE -march=native -o main main.cpp -I /opt/ac-library
  ```

### 测量用的 VM（不是判题机！）
- `192.168.1.55`，用户 `azzr`，密码 `1234`，工作目录 `/home/azzr/lc`
- CPU 是 **Intel i7-11370H（4.26 GHz）** —— **所以在 VM 上的测量是 Intel 执行 Zen3 代码**
- 测试数据：`/home/azzr/lc/cases_ad/`（22 个 `.in` / `.out`，就是官方数据）
- **编译铁律（绝不能用 `-march=native`，本机是 Intel）**：
  ```
  g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp
  ```

## 4. 测量工具与方法（重要，踩过很多坑）

### 基本测量
```bash
pkill -9 -f 'lc/bin/'            # 必须！否则残留进程污染 cycles（曾导致基线错 2.1 倍）
rm -f bin/X                       # 必须！否则旧二进制冒充新产物
g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp
taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, -- ./bin/X < cases_ad/small_00.in > /dev/null
```
- **5 次取最小值**（VM 噪声 ±1.5%，撞到残留负载时会假高 15%）
- **不要** `g++ ... | head -3` —— SIGPIPE 会杀掉编译进程
- 同时测**峰值内存**：
  ```bash
  /usr/bin/time -v ./bin/X < cases_ad/medium_00.in 2>&1 >/dev/null | grep 'Maximum resident'
  ```
  VM 内存大不会 OOM，但判题机 1024 MiB 会直接 RE。**只验 AC 不验内存 = 会翻车**（本次已踩）

### 指标选择
- **`instructions` 是确定性的**（同二进制同输入抖动 <0.05%），跨机可比
- **`cycles` 只用于同机同批次比较**，跨批次相减会产生假收益（本次踩过：报 −2.29%，实际 −0.25%）
- **基线必须同批次重测**，不能拿历史数字

### 现有脚本（可复用）
- `E:\lc_boost\work\vm.py` —— `connect()` 返回 paramiko SSH client，`run(c, cmd, timeout=)` 执行命令
- 例子：
  ```python
  import sys; sys.path.insert(0, r"E:\lc_boost\work")
  from vm import connect, run
  c = connect(); rc, out, err = run(c, "cd /home/azzr/lc && ls cases_ad/*.in", timeout=300)
  ```

## 5. 当前最优实现 v7（`E:\lc_boost\deliver\ADD_DEC_v7.cpp`）

**633 行 / 29.3 KB 源码 / 62.5 KB 二进制**，只用 libc（`ldd` = vdso/libc/ld，无 GLIBCXX/CXXABI 符号）。

结构：

```
mmap 输入 + 128B prologue（前置填充，允许 token 前越界读）
  ↓
循环：双窗口扫描（32B load 同时取 '\n' / ' ' / '-' 三个掩码）
      · 两例一批（命中率 94.6%）
      · >64B 的行用 vpmaxub 32B SIMD 扫描找行尾
  ↓
快路径 (1..18 位, 覆盖 small_00 的 100%)：
      decParse2 —— 两个 token 合一条 256-bit madd 链
      符号折叠进值：va = (pa ^ ma) - ma   (int64)
      一条 add：v = va + vb                ← 同号/异号/相等/零全由补码处理
      无分支 17-18 位高位补偿（cmov + 掩码）
      writeI64Fast —— 4 位查表 + 3 次除法
  ↓
长路径 (19 位以上)：
      base-10^4 limb（uint32）+ 进位链
      输出每个 limb 一次 4 位查表，零除法
```

### 关键设计决策（都是实测出来的，别推翻）

1. **18 位以内用 signed int64 直接相加**：\(10^{18} < 2^{63}\)，且 \(2 \times 10^{18} < 9.22 \times 10^{18}\)，不溢出。**一条 `add` 覆盖所有符号组合** —— 没有比较、没有 cmov 选结果。这是 u64 方案能赢过 limb 方案的根本原因。
2. **长路径用 base-10^4 limb**，输出零除法。
3. **缓冲区必须 `mmap` + `MADV_HUGEPAGE`**，静态 BSS 会退化成 4KB 页（small_00 缺页 64→746，慢 9%）。
4. **SIMD 符号掩码不能退化成 `cmpb`**（实测 +13%）。
5. **无条件 `prefetchnta p+1024`**（不加 +7.1 cyc/例；512≈1024 最优，2048 差 3.5%）。

## 6. 性能分解（`small_00`，200,000 例）

```
总计 89.4 cycles/例  =  197.2 uops/例  (IPC 2.21)

  scan + loop       ~35 cyc   ← 最大块
  格式化合计          30 cyc
      └ 除法链（uv/1e8 再两次 /1e4）  19.2 cyc  ← 串行延迟链，结构性
      └ 5 次 4 位查表                  5.8 cyc
      └ 拼装 + 32B 拷贝 + 换行         4.7 cyc
  解析（含 2 token 合成一条 madd 链） ~17 cyc
  符号处理                           ~2 cyc
```

判题机口径：`small_00` 6ms / 其余 ≤5ms。换算 judge ≈ VM cycles × 0.00034 ms（粗略）。

## 7. 已经实测证否的方向（不要重复）

### 格式化（30 cyc）
| 尝试 | 结果 |
|---|---|
| 4 次除法降 2 次 | 公共路径只有 3 次；"和 <10^10" 只覆盖 **30.8%** 的例（11-19 位占 69.2%），加分支不值 |
| 除法并行重结合（`a=uv/1e4`、`b=uv/1e8` 并行） | 中性（多一次 64 位除法抵消） |
| `vpmuludq` 定点乘替代 imul | **+3.8%**（SIMD 乘延迟 5 > imul 3） |
| 40KB 表压到 4KB | L1 miss 327k→204k，**cycles 完全不变**（OOO 全盖住） |
| 32B 拷贝改 16B | 无变化（store-forward 不是瓶颈） |
| 表驱动 SIMD 变长移位（去 scratch） | 慢 |
| 独立 scratch 缓冲（消除假依赖） | 噪声内（±0.2M） |

### 结构级
| 尝试 | 结果 |
|---|---|
| **base-10^4 limb 全程**（消除除法） | 符号分布实测 **same 99988 / mixed 100012 = 50/50**；limb 域加减是两条路径 → 分支 +17 cyc 或 cmov ~25 cyc，**比它要替代的 19.2 cyc 还贵** |
| **4 例批处理**（重叠 4 条除法链） | 命中率只 70-75%（平均行长 22B、最长 39B），且 4 例约 400 条指令 **超过 Zen3 ROB(256)**；上限 ≈16.3M，够不到判据 |
| 常量提到循环外 + 跳 q2 查表 | 指令 −3.4M 但 **cycles +0.3M**（寄存器压力） |
| 2 位数字表（200B 全 L1） | L1 miss −34% 但指令 +12M，**慢 19%** |
| 游标改局部变量 | 噪声内 |
| 各种 `-falign-*` / padding / `.text.unlikely` / `cold` | 全部无效或更差 |
| 手写无分支补偿链 | 18.42M，比 v5 的 17.7M 更差（GCC 的 cmov 版本补偿序列更便宜） |

### 已定位的两个"假问题"
- **分支预测器别名**：padding 扫描 17 个点全部无效 —— `-O2` 把循环对齐到 16B，插的 nop 被对齐填充吸收了
- **纯重写版 small_00 +8% 的真因**：GCC 的 if-conversion 差异。v5 的上下文让分派变成 `cmovle`，纯 v6 保留了 `jg` 真分支。**正确方向是调代码形状诱导 if-conversion，不是手写 cmov 链**

## 8. 还剩什么可能（未证否的空间）

1. **`scan + loop` 35 cyc —— 最大的单块，从未被成功攻击**
   - 已测：指针链 3.4 cyc、`decDigits` 1.8 cyc、预取收益 7.1 cyc
   - 剩下 ~23 cyc 是"分散的纯吞吐"，没有人把它逐条拆过
   - **建议做法**：有限差分（逐段删掉、输出故意错、纯计时）把 35 cyc 分段量化，找出真正的 stall 点。格式化那 30 cyc 就是这么拆出来的（除法链 19.2 / 查表 5.8 / 拼装 4.7），scan 这边还没做过同样的事
2. **19.2 cyc 除法链**：已证是"两次串行除法"的结构性延迟（`mulx(5)+shr(1)+imul(3)+sub(1)+imul(3)+shr(1)+imul(3)+sub(1) ≈ 18`）。三种替代（并行重结合、vpmuludq、limb 化）全部实测否决。**除非找到"完全无 64 位除法"的十进制转换算法，否则别再碰**
3. **两例一批 → 三例一批**（4 例超 ROB，2 例命中 94.6%，3 例命中率未测）

## 9. 交付与验证清单

改动后必须全过：

```bash
# 1. 编译
rm -f bin/X && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/X src/X.cpp

# 2. 22 点逐字节 AC（文件重定向 + 管道两种模式）
for f in cases_ad/*.in; do ./bin/X < $f > /tmp/o.txt; cmp -s /tmp/o.txt ${f%.in}.out || echo "BAD $f"; done
cat cases_ad/small_00.in | ./bin/X > /tmp/o2.txt; cmp -s /tmp/o2.txt cases_ad/small_00.out

# 3. 峰值内存（每个 case 都要 <100 MiB）
/usr/bin/time -v ./bin/X < cases_ad/medium_00.in 2>&1 >/dev/null | grep 'Maximum resident'

# 4. 对抗输入（七组：全 9 / 全 0 / 进位链 / 符号组合 / 极端不平衡 / 前导零 / 多 case 混合）
#    参考实现用原件 bin/adddec_orig，另有 Python oracle: int(a)+int(b) -> str
```

## 10. 文件位置速查

| 内容 | 路径 |
|---|---|
| **当前最优源码** | `E:\lc_boost\deliver\ADD_DEC_v7.cpp` |
| 上一版（v5，137KB） | `E:\lc_boost\deliver\ADD_DEC_v5.cpp` |
| 原作者原件（199KB） | `E:\precious_speed\BEST_20260913\ADD.CPP` |
| 实验记录（含所有否决项） | `E:\lc_boost\ADD_DEC_NOTES.md` / `ADD_DEC_NOTES_V6.md` / `ADD_DEC_NOTES_V7.md` |
| 总战况与通用教训 | `E:\lc_boost\QUEUE.md`（A–L 节） |
| VM 连接脚本 | `E:\lc_boost\work\vm.py` |

## 11. 一句话总结

**v7 = 633 行 / 62.5KB 二进制 / 89.4 cyc/例 / 相对原作者 −32.5%。**
瓶颈已被彻底分解：格式化 30 cyc（其中除法链 19.2 是结构性）、scan+loop 35 cyc（**未拆解，剩余唯一有希望的空间**）、解析 17 cyc。
九类替代方案全部实测证否，剩下的空间在 `scan+loop` 那 35 cyc 里。
