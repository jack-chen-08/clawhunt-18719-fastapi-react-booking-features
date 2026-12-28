# 04_verifier · pytest 验收程序（50 条）

## 重跑方式

verifier 以 **当前工作目录为 ROOT**（`conftest.py`：`ROOT = Path.cwd()` 并插入 `sys.path`，再 `from app.main import app`），因此必须在被测工程目录下执行：

```
cd 交付包/03_reference && python3 -m pytest ../04_verifier -q    # 50 passed
cd 交付包/02_starter   && python3 -m pytest ../04_verifier -q    # 40 failed, 10 passed
```

每条用例前 autouse fixture 调 `store.reset()` 复位内存种子（宠物 16 / 医生 5 / 项目 10 / 预约 12 / 流水 3）；不读系统时钟、不连网络。依赖 `requirements.txt`（fastapi / uvicorn / httpx / pytest）。

## 分组表

| 文件 | 用例 | 条数 | 内容 |
|---|---|---|---|
| `test_01_regression.py` | R01–R10 | 10 | 只读接口回归：health、宠物列表/详情/物种筛选、医生、项目、预约列表/详情/按 date/status/vetId/petId 筛选、404 错误码 |
| `test_02_f1.py` | F1-01..08 | 8 | 挂号建单与挂号费定档、缺字段、非法类型/日期格式、日期窗 TODAY..+14、时段格与窗口、黑名单阈值、时段占用与释放复用、同宠当日互斥与 404 |
| `test_03_f2.py` | F2-01..07 | 7 | 改约成功/幂等、改约占用与同宠互斥、改约状态校验、checked-in 可改、取消 2 小时边界、取消状态与 asOf 校验、爽约清扫与累计/幂等 |
| `test_04_f3.py` | F3-01..08 | 8 | 计费落账与视图、行金额乘 qty、非法 items/qty/字段、夜诊按时钟、emergency 夜诊、SURGERY 挂号费、95 折/90 折、同日累计跨档与已结/状态守卫 |
| `test_05_f4.py` | F4-01..07 | 7 | VACCINE-TRIO 套餐、三项不齐不优惠、超量按原价、减免正好等于上限、超上限拒单不落账、上限基于含套餐夜诊的应收、档折与额外减免叠加 |
| `test_06_f5.py` | F5-01..06 | 6 | 当日计数与五状态、医生接诊数、收入分桶、黑名单与爽约数、date 参数与非法日期、建单/计费/清扫后的看板联动 |
| `test_07_frontend.py` | FE-01..04 | 4 | 前端静态契约：以 `Path(__file__).resolve().parents[1]` 定位 03_reference 与 02_starter 的 `frontend/src/App.jsx`、`api.js`、`index.html`、`main.jsx`、`package.json`，并核对所调后端接口在当前 cwd 工程可达 |

合计 50 条。初始工程上 10 条回归全过、40 条 F 组（含前端 4 条的后端可达断言）全挂；参考解 50 条全过。

## 辅助文件

- `conftest.py`：ROOT=cwd 注入、`store.reset()` 自动复位、`client` fixture（TestClient）。
- `helpers.py`：`post_json`、`patch_json`、`ok_data`（断言 <400 取 `data`）、`err_code`（取 `error.code`）。
