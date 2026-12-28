# vetcare 宠物诊所预约挂号与诊疗收费台账（初始工程）

```bash
cd 02_starter && python3 -m uvicorn app.main:app --port 8000
cd 02_starter && python3 -m pytest ../04_verifier -q
```

- 后端：FastAPI 0.115（`app/main.py`、`app/pricing.py`、`app/store.py` 内存仓储），只读查询可用，F1–F5 写入与聚合接口一律 501
- 前端：React 18 + Vite 5（`frontend/src/App.jsx` 预约列表 + 挂号表单），`npm install && npm run dev`
- 数据：内存，进程启动即载入固定种子，`store.reset()` 可复位；基准日 2026-12-23，种子号 20261223，不读系统时钟
- 种子规模：宠物 16（DOG/CAT/EXOTIC）、医生 5、诊疗项目 10、预约 12、已结流水 3
- 依赖：`requirements.txt`（fastapi / uvicorn / httpx / pytest）；本机实测 python3.12 + fastapi 0.115.6 + httpx 0.28.1 + pytest 9.1.1
