# 接口（初始工程现状）

统一信封：单对象 `{"data": {...}}`；列表 `{"items": [...], "total": n}`；错误 `{"error": {"code", "message"}}`。
金额一律整数分；日期 `YYYY-MM-DD`；`startMin` 为当日分钟数（540 = 09:00）。

## 已可用（只读查询）

- `GET /api/health` → `{"data": {"status": "ok", "service": "vetcare-clinic"}}`
- `GET /api/pets?species=` → 宠物列表（16 只），含 `noShowCount` / `blacklisted`
- `GET /api/pets/{pet_id}` → 单只宠物（404 `PET_NOT_FOUND`）
- `GET /api/vets` → 医生列表（5 名）
- `GET /api/items` → 诊疗项目（10 项，含 `priceCents`）
- `GET /api/appointments?date=&vetId=&petId=&status=` → 预约列表（12 条种子；按 date, startMin, id 排序）
- `GET /api/appointments/{appointment_id}` → 预约详情（404 `APPOINTMENT_NOT_FOUND`）

预约视图字段：`id`、`petId`、`vetId`、`date`、`startMin`、`endMin`、`type`、`consultFeeCents`、`status`、`billed`。

## 待实现（当前一律 501 `NOT_IMPLEMENTED`）

- `POST /api/appointments`（F1 挂号）
- `PATCH /api/appointments/{appointment_id}`（F2 改约）
- `POST /api/appointments/{appointment_id}/cancel`（F2 取消）
- `POST /api/appointments/sweep-no-show`（F2 爽约清扫）
- `POST /api/appointments/{appointment_id}/bill`（F3/F4 计费结算）
- `GET /api/dashboard?date=`（F5 看板）

## 错误体

`{"error": {"code": "...", "message": "..."}}`；错误码表见 `01_requirement/需求说明.md`。
