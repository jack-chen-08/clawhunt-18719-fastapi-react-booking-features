"""口径常量与错误体定义（初始工程只给常量与只读视图，规则待补见 docs/功能缺口.md）。

金额一律用整数分；本文件不读系统时钟，基准日固定 TODAY。
"""

TODAY = "2026-12-23"
SEED = 20261223

# 挂号时段：30 分钟粒度，线上窗口 09:00–18:00（分钟数记法）
SLOT_MINUTES = 30
OPEN_MIN = 540
CLOSE_MIN = 1080
BOOKING_HORIZON_DAYS = 14

# 挂号费（按预约类型）
CONSULT_FEES = {"CONSULT": 2000, "VACCINE": 1500, "SURGERY": 5000}

# 夜诊：emergency 为真，或开始时刻 >= 20:00 或 < 09:00；加成只作用于挂号费，向上取整到分
NIGHT_FROM_MIN = 1200
NIGHT_BEFORE_MIN = 540
NIGHT_RATE_NUM = 3
NIGHT_RATE_DEN = 10

# 套餐 VACCINE-TRIO：三项同时下单按套餐价计
PACKAGE_CODE = "VACCINE-TRIO"
PACKAGE_MEMBERS = ("VACCINE-CORE", "VACCINE-RABIES", "DEWORM")
PACKAGE_PRICE_CENTS = 8000
PACKAGE_LIST_CENTS = 9800
PACKAGE_SAVING_CENTS = 1800

# 优惠档：按该宠物当日已结消费累计（实收合计）
TIER1_THRESHOLD_CENTS = 50000
TIER1_RATE_PCT = 5
TIER2_THRESHOLD_CENTS = 200000
TIER2_RATE_PCT = 10

# 减免上限：应收的 20%（向下取整到分），超上限拒单
DISCOUNT_CAP_PCT = 20

# 改约/取消/爽约
LATE_CANCEL_MINUTES = 120
BLACKLIST_NOSHOW = 3

# 诊疗项目数量上下限
QTY_MIN = 1
QTY_MAX = 3

# 「已释放」时段的状态与「仍在约」状态
RELEASED_STATUSES = ("cancelled", "no-show")
ACTIVE_STATUSES = ("booked", "checked-in")
ALL_STATUSES = ("booked", "checked-in", "done", "cancelled", "no-show")


class ApiError(Exception):
    def __init__(self, code, message, status=422):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def appointment_view(a, fee_rows=()):
    billed = any(f["appointmentId"] == a["id"] for f in fee_rows)
    return {
        "id": a["id"], "petId": a["petId"], "vetId": a["vetId"],
        "date": a["date"], "startMin": a["startMin"], "endMin": a["startMin"] + SLOT_MINUTES,
        "type": a["type"], "consultFeeCents": CONSULT_FEES[a["type"]],
        "status": a["status"], "billed": billed,
    }


def pet_view(p):
    return {
        "id": p["id"], "name": p["name"], "species": p["species"],
        "ownerName": p["ownerName"], "ownerPhone": p["ownerPhone"],
        "noShowCount": p["noShowCount"],
        "blacklisted": p["noShowCount"] >= BLACKLIST_NOSHOW,
    }


FEE_FIELDS = (
    "billId", "appointmentId", "petId", "date", "items", "lineAmountCents",
    "packageUsed", "packageSavingCents", "consultFeeCents", "nightSurchargeCents",
    "grossCents", "tierRatePct", "tierDiscountCents", "extraDiscountCents",
    "discountCents", "netCents", "status", "settledOn",
)


def fee_view(f):
    return {k: f[k] for k in FEE_FIELDS}
