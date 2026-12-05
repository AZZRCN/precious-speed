# precious_speed

Library Checker 楂樼簿搴?(big_integer) 鍏瓙棰樺啿姒滃伐绋?鈥斺€?**鍏鐜拌 #1** 鐨勭粨绠楀綊妗ｃ€?
## 鐩綍缁撴瀯

```
BEST_20260913/   鍏鐜拌鏈€浼樻彁浜ゅ師浠?(鍥界幒)
high_precision/  楂樼簿搴︿富绾? 鏈€浼樺墠韬€乭ex 绾裤€丏EC 瀹舵棌銆丗FT/SoA 瀹為獙銆佹柟娉曡鏂囨。
process/         宸ヤ綔杩囩▼: 浼樺寲鍣ㄣ€佺紪璇戝疄楠屻€乂M 宸ュ叿閾俱€佹祴璇曟暟鎹€佹牴鐩綍鏁ｄ欢
```

## 鐜拌 #1 鎻愪氦缂栧彿 (yosupo Library Checker)

| 瀛愰 | Submission | 鏂囦欢 |
|---|---|---|
| addition_of_big_integers | 390082 | `BEST_20260913/ADD.CPP` |
| addition_of_hex_big_integers | 391745 | `BEST_20260913/ADD HEX.CPP` |
| multiplication_of_big_integers | 389886 | `BEST_20260913/MUL.CPP` |
| multiplication_of_hex_big_integers | 391969 | `BEST_20260913/MUL HEX.CPP` |
| division_of_big_integers | 391180 | `BEST_20260913/DIV.CPP` |
| division_of_hex_big_integers | 395390 | `BEST_20260913/DIV HEX.CPP` |

## 鎴愮哗

鍏崄澶╂殤鏈熷啿鍒?(2026-06 涓棳 ~ 2026-08 涓嬫棳)锛岃法鍏釜妯″瀷鍗忎綔 (GLM 5.1鈫?.3 / HY / DeepSeek / Claude Opus / Haiku)锛?灏?DEC 绾垮姞娉曟彁閫熻嚦 2脳銆佷箻娉曠害 1.4脳銆侀櫎娉曠害 4~8脳锛汬EX 绾夸笁棰樻渶浼?9/17/47ms锛屾妸鍓嶄换 #1 鍏ㄩ儴鎸戣惤銆?
鏂规硶璁烘枃妗ｈ `high_precision/docs/` (ZEN3_CACHE_SIM_ON_INTEL_VM.md銆丷OADMAP_HEX_DIV_LIMIT.md 绛?锛?宸ョ▼鍙蹭笌鍐崇瓥璁板綍瑙?`process/archieve/`銆?
---
*2026-09-13 缁撶畻銆傚笣鍥藉缓鎴愶紝鍓戝凡褰掗灅銆?

---

## Library Checker 六题优化攻坚（2026-12）

见 [`lc_optimization/`](lc_optimization/)：对 Library Checker 六道大整数题（ADD/MUL/DIV × HEX/DEC）的完整优化记录。

**六题全部榜首**：ADD_HEX 0.004s / MUL_HEX 0.015s / DIV_HEX 0.025s / ADD_DEC 0.005s / MUL_DEC 0.025s / DIV_DEC 0.029s。

相对原作者实现的加速：ADD_HEX **-38.7%**、ADD_DEC **-29%**、MUL_HEX **-24.0%**、DIV_HEX -8.4%。

- `lc_optimization/solutions/` — 35 个版本（最终交付件 + 历史）
- `lc_optimization/notes/` — 33 份实测记录（QUEUE.md A-R 节、DEC_NOTES 2249 行、夜间总结）
- `lc_optimization/scripts/` — VM 测量与验证脚本
