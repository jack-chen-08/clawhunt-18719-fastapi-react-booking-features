# FIX_LOG · 02_starter → 03_reference（F1–F5 增量）

1. 新增 `app/rules.py`（212 行，纯函数层，不碰状态、不读系统时钟）：日期/时段校验（parse_date、check_date、check_slot、check_type、parse_asof、minutes_until）、冲突判定（slot_conflict 排除自身、duplicate_visit 只排 cancelled、is_late_cancel）、计费（is_night、night_surcharge、package_saving、tier_rate_pct、tier_discount、discount_cap、compute_bill、prior_settled_cents）、看板聚合（appointment_counts、vet_load、revenue_buckets）。
2. `app/pricing.py` 末尾新增 `FEE_FIELDS` 与 `fee_view`（12 行），统一账单视图字段顺序；常量未改。
3. `app/main.py`：`POST /api/appointments` 落地 F1——必填校验、type/date/slot 校验、宠物/医生查找、黑名单（>=3）、SLOT_TAKEN（释放态 cancelled/no-show 不占）、DUPLICATE_VISIT，新建预约号自 013 递增，返回 201。
4. `app/main.py`：`PATCH /api/appointments/{id}` 落地 F2 改约——仅 booked/checked-in 可改，只改 date/startMin，同值幂等，占用与换日同宠互斥校验（排除自身）。
5. `app/main.py`：`POST /api/appointments/{id}/cancel` 落地 F2 取消——仅 booked，`minutes_until < 120` 判 LATE_CANCEL，asOf 非法 422。
6. `app/main.py`：`POST /api/appointments/sweep-no-show` 落地 F2 清扫——`minutes_until <= 0` 的 booked 转 no-show 并给宠物 noShowCount +1，返回 swept/count，重复调用幂等。
7. `app/main.py`：`POST /api/appointments/{id}/bill` 落地 F3/F4 计费——行金额按原价乘 qty、套餐省 1800、挂号费按 type、夜诊加成只作用挂号费（ceil 3/10）、优惠档 5%/10%（prior 为同宠截至当日已结实收）、额外减免超 gross 20% 拒单（409 DISCOUNT_TOO_LARGE），落 settled 流水并把预约置 done。
8. `app/main.py`：`GET /api/dashboard` 落地 F5——当日预约计数（含五状态）、医生接诊数（done + checked-in）、收入分桶、全局黑名单宠物数与当日爽约数；date 缺省 TODAY，非法日期 422 INVALID_DATE。
