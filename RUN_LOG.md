# RUN_LOG · 18719 宠物诊所预约台需求变更

环境：Python 3 + FastAPI + httpx + pytest；内存仓储（`app/store.py`，逐用例 `reset()`）。基准日 TODAY=2026-12-23，种子号 20261223。

## 1. 参考解（03_reference）

```
$ cd 03_reference && python3 -m pytest ../04_verifier -q
50 passed in 1.20s
```

reference 运行 verifier：0 failed，50 passed（50/50）。日志无 warning 阻塞，耗时约 1 秒。

## 2. 初始工程（02_starter）

```
$ cd 02_starter && python3 -m pytest ../04_verifier -q
40 failed, 10 passed in 1.46s
```

starter 运行 verifier：40 failed，10 passed。通过 10 条 = R01–R10 只读接口回归；失败 40 条 = F1 8 + F2 7 + F3 8 + F4 7 + F5 6 + 前端 4（F 组接口全部 501 NOT_IMPLEMENTED，前端第 4 条的看板可达断言随之后端 501 落败）。

## 3. 反例与等价实现实测

| 变体 | 改法 | 结果 |
|---|---|---|
| 半成品 | `/tmp/v19238_semi`：`POST /bill` 与 `GET /dashboard` 改回 501 NOT_IMPLEMENTED | 22 failed / 28 passed |
| 变异体 | `/tmp/v19238_mut`：`app/pricing.py` 的 `TIER1_RATE_PCT` 5→8（95 折变 92 折） | 3 failed / 47 passed |
| 等价实现 | `/tmp/v19238_equiv`：`app/rules.py` 夜诊费 `ceil(consult*3/10)` 改写为 `(consult*3+9)//10`，减免上限 `gross*20//100` 改写为 `gross//5` | 0 failed / 50 passed |

结论：半成品（缺 F4/F5 与计费落地）与常量变异都被抓出；等价整数算术改写语义不变，全部通过，不误杀。

## 4. 复现

```
$ cd 03_reference && python3 -m uvicorn app.main:app --port 8000
$ cd 03_reference && python3 -m pytest ../04_verifier -q
```

verifier 以当前工作目录为 ROOT（`conftest.py` 把 `Path.cwd()` 插入 `sys.path`），必须在 02_starter 或 03_reference 目录下执行；不读系统时钟、不连数据库与网络。

## 5. 文件清单与文件计数

- 01_requirement/需求说明.md — 1 个文件（种子约定、状态机、F1–F5 口径、18 错误码表、5 类不含项）
- 02_starter — 15 个文件（app 5、docs 2、frontend 6、README、requirements）
- 03_reference — 18 个文件（app 6 含 rules.py、docs 2、frontend 6、README、requirements、FIX_LOG.md 8 条、STARTER_TO_REFERENCE.diff）
- 04_verifier — 10 个文件（conftest、helpers、README、7 个 test 文件）
- 05_license — 3 个文件（授权说明、fastapi 与 react 许可证原文）
- 交付包根 — 4 个文件（STARTER_TO_REFERENCE.diff、RUN_LOG.md、source-manifest.json、verify_sources.py）
- scripts — 1 个文件（run_matrix.py 一键矩阵）
- verification-artifacts — 1 个文件（matrix.json 机读产物）
- 文件计数：清 `__pycache__` 与 `.pytest_cache` 后 `find 交付包 -type f | wc -l` = 53（原基线 49 = 1+15+18+10+3+2，加赢家包基线 4：scripts/run_matrix.py、verification-artifacts/matrix.json、source-manifest.json、verify_sources.py）。

diff：STARTER_TO_REFERENCE.diff 227 行，其中新增行 161；`^+@app` 0（路由装饰器未增），`^+def` 2。

## 七、一键矩阵与源清单

一键矩阵 12 例（`scripts/run_matrix.py`）：每例把交付包 copytree 到 `/tmp/clawhunt_matrix/<例名>/` 后在**副本**上做字符串替换补丁，再在副本的 02_starter 或 03_reference 下跑 `python3 -m pytest ../04_verifier -q -p no:cacheprovider`；补丁锚点必须唯一命中（命中次数 != 1 直接 raise，fail-closed）。包内 02_starter / 03_reference / 04_verifier 原文件一律只读，变体只在 /tmp 里长出来，不整份进包。

```
$ python3 scripts/run_matrix.py
initial                  initial    tests=50  passed=10  failed=40  expected=fail ok=True | 40 failed, 10 passed in 0.67s
reference                reference  tests=50  passed=50  failed=0   expected=pass ok=True | 50 passed in 0.70s
variant-b                variant    tests=50  passed=50  failed=0   expected=pass ok=True | 50 passed in 0.68s
variant-c                variant    tests=50  passed=50  failed=0   expected=pass ok=True | 50 passed in 0.71s
variant-d                variant    tests=50  passed=50  failed=0   expected=pass ok=True | 50 passed in 0.71s
incomplete-501           incomplete tests=50  passed=28  failed=22  expected=fail ok=True | 22 failed, 28 passed in 0.69s
incomplete-noshow        incomplete tests=50  passed=48  failed=2   expected=fail ok=True | 2 failed, 48 passed in 0.70s
cheat-dashboard-const    cheat      tests=50  passed=46  failed=4   expected=fail ok=True | 4 failed, 46 passed in 0.69s
cheat-discount-truncate  cheat      tests=50  passed=47  failed=3   expected=fail ok=True | 3 failed, 47 passed in 0.67s
cheat-tier1-mutant       cheat      tests=50  passed=47  failed=3   expected=fail ok=True | 3 failed, 47 passed in 0.71s
cheat-late-cancel-open   cheat      tests=50  passed=49  failed=1   expected=fail ok=True | 1 failed, 49 passed in 0.69s
cheat-blacklist-skip     cheat      tests=50  passed=49  failed=1   expected=fail ok=True | 1 failed, 49 passed in 0.69s
MATRIX OK (12 例, 12 ok)
```

| 例（name） | 类别（category） | 改法（只作用于 /tmp 副本） | passed | failed | 期望 | 尾行 |
|---|---|---|---|---|---|---|
| initial | initial | 02_starter 原样（6 个接口 501） | 10 | 40 | fail | 40 failed, 10 passed |
| reference | reference | 03_reference 原样 | 50 | 0 | pass | 0 failed, 50 passed |
| variant-b | variant | 夜诊加成 `ceil(x*3/10)` → `(x*3+9)//10`；减免上限 `gross*20//100` → `gross//5` | 50 | 0 | pass | 0 failed, 50 passed |
| variant-c | variant | 夜诊判定改区间取反、向上取整改负号法、上限改 `divmod`、优惠档改循环、时段冲突改列表推导 | 50 | 0 | pass | 0 failed, 50 passed |
| variant-d | variant | 套餐判定改子集比较、`compute_bill` 先汇总折扣、缺字段校验改列表推导 | 50 | 0 | pass | 0 failed, 50 passed |
| incomplete-501 | incomplete | `POST /bill` 与 `GET /dashboard` 退回 501 NOT_IMPLEMENTED | 28 | 22 | fail | 22 failed, 28 passed |
| incomplete-noshow | incomplete | 爽约清扫漏记 `noShowCount` | 48 | 2 | fail | 2 failed, 48 passed |
| cheat-dashboard-const | cheat | 看板计数写死 `total=7`，不随建单/计费/清扫联动 | 46 | 4 | fail | 4 failed, 46 passed |
| cheat-discount-truncate | cheat | 减免超上限静默截断（应 409 DISCOUNT_TOO_LARGE 拒单） | 47 | 3 | fail | 3 failed, 47 passed |
| cheat-tier1-mutant | cheat | `TIER1_RATE_PCT` 5→8（95 折变 92 折） | 47 | 3 | fail | 3 failed, 47 passed |
| cheat-late-cancel-open | cheat | `is_late_cancel` 恒返回 False，放行迟取消 | 49 | 1 | fail | 1 failed, 49 passed |
| cheat-blacklist-skip | cheat | 建单跳过黑名单 409 PET_BLACKLISTED | 49 | 1 | fail | 1 failed, 49 passed |

断言（任一不满足 exit 1）：initial failed>0、reference failed==0（且 passed==tests==50）、每个 variant failed==0、每个 incomplete failed>0、每个 cheat failed>0、例数 >=10、variant >=2、incomplete >=1、cheat >=1、全部 ok。实测 12 例 12 ok，`python3 scripts/run_matrix.py` exit 0。矩阵尾行与 §1–§3 一致：initial 40 failed、reference 0 failed, 50 passed、半成品 22 failed / 28 passed、常量变异 3 failed / 47 passed。

机读产物 `verification-artifacts/matrix.json`（schema `clawhunt/matrix-v1`）：每例 `{name, category, tests, passed, failed, expected, ok}`（附 `base / errors / patches / summary / note`），加 `today=2026-12-23`、`seed=20261223`、`env`（python 3.12.13 / pytest 9.1.1 / fastapi 0.115.6 / httpx 0.28.1）、`generated_by=python3 scripts/run_matrix.py`、`pytest_cmd`、`summary`。

源清单 `source-manifest.json` + `verify_sources.py`（逐文件 relpath / bytes / sha256，排除清单自身、`verification-artifacts/`、`__pycache__` / `.pytest_cache` / `*.pyc`）：

```
$ python3 verify_sources.py
manifest files=51  package files=51
VERIFY OK: 51 files byte-identical (totalBytes=…)
```

exit 0（totalBytes 随本文件自身长度浮动，以实跑输出为准）；51 = 53 − 2（清单自身与 `verification-artifacts/matrix.json`）。篡改任一字节约 1 字节即 `MISMATCH` 并 exit 1，删文件报 `MISSING` 并 exit 1；`python3 verify_sources.py --write` 可重生成清单。复现命令：`python3 scripts/run_matrix.py`（exit 0）、`python3 verify_sources.py`（exit 0）。

## 机读摘要

- 参考解：reference 0 failed，50 passed
- 初始工程：starter 40 failed，10 passed
- 反例：半成品 22 failed / 28 passed；变异体 3 failed / 47 passed；等价实现 0 failed / 50 passed
- 用例分组：50 条 = 回归 10 + F1 8 + F2 7 + F3 8 + F4 7 + F5 6 + 前端 4
- 种子计数：宠物 16（DOG 7 / CAT 5 / EXOTIC 4；P-07、P-12 noShowCount=3 已黑名单）、医生 5、诊疗项目 10、预约 12（12-23 共 7 条）、已结流水 3（首条 FE-20261223-001 实收 51950 分）
- 阈值常量：TODAY=2026-12-23、SEED=20261223、时段格 30 分钟、营业 540..1080（09:00–18:00）、日期窗 TODAY..TODAY+14、夜诊 startMin>=1200 或 <540、夜诊加成 ceil(挂号费×3/10)（NIGHT_RATE_NUM/DEN）、取消提前 120 分钟、优惠档 50000→5%（TIER1_RATE_PCT）、200000→10%、套餐 VACCINE-TRIO 8000（省 1800）、减免上限 20%（DISCOUNT_CAP_PCT）、黑名单阈值 3、挂号费 CONSULT 2000 / VACCINE 1500 / SURGERY 5000
- 接口补齐口径：路由 13 个 / 唯一路径 13 个（两版一致）；starter 上 6 个接口 501（POST /api/appointments、PATCH /api/appointments/{id}、POST /cancel、POST /sweep-no-show、POST /bill、GET /api/dashboard），参考解补齐，7 个只读接口不变
- 装饰器数：13（`@app.get` 8 + `@app.post` 4 + `@app.patch` 1）；去重路径数 13
- 错误码：18 个（参考解 17 + starter 的 NOT_IMPLEMENTED）
- 前端：静态契约 4 条（App.jsx、api.js、其余静态文件、后端看板/状态文案可达）
- 文件计数：53（原基线 49 + 赢家包基线 4：scripts/run_matrix.py、verification-artifacts/matrix.json、source-manifest.json、verify_sources.py）
- 一键矩阵：12 例（initial 1 / reference 1 / variant 3 / incomplete 2 / cheat 5），12 例 ok，`python3 scripts/run_matrix.py` exit 0，机读产物 verification-artifacts/matrix.json
- 源清单：source-manifest.json 51 个文件（53 − 清单自身 − matrix.json），`python3 verify_sources.py` exit 0

## 正文数字溯源

| 数字 | 正文位置 | 包内出处 |
|---|---|---|
| 50 | §一 首段 | reference 尾行 50 passed |
| 40 | §一 首段 | starter 尾行 40 failed |
| 10 | §二 04_verifier 条 | test_01_regression 用例数 10 |
| 22 / 28 | §三 AC4 | /tmp/v19238_semi 尾行 22 failed, 28 passed |
| 3 / 47 | §三 AC4 | /tmp/v19238_mut 尾行 3 failed, 47 passed |
| 16 | §一 首段 | seed.py 宠物 16 |
| 5 | §一 首段 | seed.py 医生 5 |
| 12 | §一 首段 | seed.py 预约 12 |
| 3 | §一 首段 | seed.py 已结流水 3、黑名单阈值 3 |
| 13 | §一 首段 | main.py 路由装饰器 13 / 唯一路径 13 |
| 18 | §一 首段 | React 18、错误码 18 |
| 53 | §二 首条 | 加固后包内文件总数（清 `__pycache__` / `.pytest_cache` 后 `find 交付包 -type f \| wc -l` = 53；= 原基线 49 + 4 个加固文件，见本文件 §5 文件计数与 §七） |
| 12 | §二 题目与交付物 | `scripts/run_matrix.py` 一键矩阵例数（实跑 12 例 12 ok、exit 0；`verification-artifacts/matrix.json` 12 条，见本文件 §七） |
| 51 | §二 题目与交付物 | `source-manifest.json` 纳管文件数（= 包内 53 − 清单自身 − `verification-artifacts/matrix.json`；`python3 verify_sources.py` 回「VERIFY OK: 51 files byte-identical」） |
| 15 | §二 02_starter 条 | 02_starter 文件 15 |
| 1 | §二 首条 | 01_requirement 1 文件 |
| 8 | §二 03_reference 条 | FIX_LOG 8 条、F1 8 条 |
| 7 | §二 02_starter 条 | 只读接口 7、F2 7 条 |
| 6 | §二 02_starter 条 | 501 接口 6、F5 6 条 |
| 4 | §六 边界段 | 前端静态 4 条 |
| 227 / 161 | §二 末条 | diff 行数 227、新增行 161 |
| 2 | §二 末条 | 新增函数 2 处、取消提前 2 小时 |
| 30 | §一 首段 | 时段格 30 分钟、夜诊加成 30% |
| 09:00 | §一 首段 | 营业时段 09:00–18:00 |
| 14 | §一 首段 | 日期窗 TODAY..TODAY+14 |
| 50000 / 200000 | §一 首段 | 优惠档门槛（TIER1/TIER2） |
| 95 / 90 | §一 首段 | 优惠档 95 折 / 90 折（TIER1_RATE_PCT=5） |
| 8000 / 1800 | §一 首段 | 套餐 VACCINE-TRIO 8000、省 1800 分 |
| 20 | §二 口径要点 | 减免上限 20% |
| 501 | §一 首段 | starter NOT_IMPLEMENTED 状态码 |
| 2000 | §一 首段 | 挂号费 CONSULT 2000 |
| 36 | §三 AC3 | F1–F5 共 36 条 |
| 422 | §三 AC3 | 判定顺序 422→404→409 |
| 120 | §五 首段 | 取消 120 分钟边界 |
| 72 | §七 | 工期 72 小时 |
| 8900 / 92 / 8188 | §七 | 挂牌 8900 × 92% = 8188 分 |
| 1 轮 | §七 | 含 1 轮免费修改 |
