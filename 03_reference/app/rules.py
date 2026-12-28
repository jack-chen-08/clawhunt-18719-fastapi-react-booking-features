"""纯函数层：F1–F5 的全部判定口径（不碰状态、不读系统时钟、不做 IO）。

上游把请求体解析成 Python 值后交给本层，本层只做校验与算术，抛 ApiError 表达拒绝。
"""
from datetime import date as _date, timedelta
from math import ceil

from . import pricing as P
from .pricing import ApiError

_BASE = _date.fromisoformat(P.TODAY)


# ── 日期与时段 ────────────────────────────────────────────────────────────

def parse_date(value):
    """严格 YYYY-MM-DD；格式不对或不是真实日期 → 422 INVALID_DATE。"""
    if not isinstance(value, str) or len(value) != 10:
        raise ApiError("INVALID_DATE", "date must be YYYY-MM-DD", 422)
    try:
        return _date.fromisoformat(value)
    except ValueError:
        raise ApiError("INVALID_DATE", "date must be YYYY-MM-DD", 422)


def check_date(value):
    """挂号窗口：TODAY .. TODAY+14（含两端），越界或非法 → 422 INVALID_DATE。"""
    day = parse_date(value)
    if not (_BASE <= day <= _BASE + timedelta(days=P.BOOKING_HORIZON_DAYS)):
        raise ApiError("INVALID_DATE",
                       "date must be within %s .. +%d days" % (P.TODAY, P.BOOKING_HORIZON_DAYS), 422)
    return value


def check_slot(start_min):
    """时段粒度 30 分钟，线上窗口 09:00–18:00（540..1080）。"""
    if isinstance(start_min, bool) or not isinstance(start_min, int):
        raise ApiError("INVALID_SLOT", "startMin must be an integer minute offset", 422)
    if start_min % P.SLOT_MINUTES != 0 or not (P.OPEN_MIN <= start_min <= P.CLOSE_MIN):
        raise ApiError("INVALID_SLOT",
                       "startMin must be a multiple of %d within %d..%d"
                       % (P.SLOT_MINUTES, P.OPEN_MIN, P.CLOSE_MIN), 422)
    return start_min


def check_type(atype):
    if atype not in P.CONSULT_FEES:
        raise ApiError("INVALID_TYPE", "type must be one of CONSULT / VACCINE / SURGERY", 422)
    return atype


def parse_asof(value):
    """asOf 形如 2026-12-23T14:30 → (date_str, minute_of_day)。"""
    if not isinstance(value, str) or "T" not in value:
        raise ApiError("INVALID_ASOF", "asOf must look like YYYY-MM-DDTHH:MM", 422)
    day_part, _, time_part = value.partition("T")
    parse_date(day_part)
    bits = time_part.split(":")
    if len(bits) != 2 or not all(b.isdigit() and len(b) == 2 for b in bits):
        raise ApiError("INVALID_ASOF", "asOf must look like YYYY-MM-DDTHH:MM", 422)
    hh, mm = int(bits[0]), int(bits[1])
    if hh > 23 or mm > 59:
        raise ApiError("INVALID_ASOF", "asOf hour/minute out of range", 422)
    return day_part, hh * 60 + mm


def minutes_until(day, start_min, asof_day, asof_min):
    """asOf 距预约开始的分钟数（已过则为负）。"""
    delta_days = (_date.fromisoformat(day) - _date.fromisoformat(asof_day)).days
    return delta_days * 1440 + start_min - asof_min


# ── 冲突判定 ──────────────────────────────────────────────────────────────

def slot_conflict(appointments, vet_id, day, start_min, exclude_id=None):
    """同一医生同一 date+startMin 已被占用（status 不在 cancelled/no-show）→ 返回占用的预约。"""
    for a in appointments:
        if a["id"] == exclude_id:
            continue
        if (a["vetId"] == vet_id and a["date"] == day and a["startMin"] == start_min
                and a["status"] not in P.RELEASED_STATUSES):
            return a
    return None


def duplicate_visit(appointments, pet_id, day, exclude_id=None):
    """同一宠物同一 date 已有非 cancelled 的预约 → 返回该预约。"""
    for a in appointments:
        if a["id"] == exclude_id:
            continue
        if a["petId"] == pet_id and a["date"] == day and a["status"] != "cancelled":
            return a
    return None


def is_late_cancel(day, start_min, asof_day, asof_min):
    """距开始不足 2 小时即为迟取消。"""
    return minutes_until(day, start_min, asof_day, asof_min) < P.LATE_CANCEL_MINUTES


# ── 计费 ──────────────────────────────────────────────────────────────────

def is_night(start_min, emergency):
    """夜诊：emergency 为真，或开始时刻 >= 20:00，或 < 09:00。"""
    return bool(emergency) or start_min >= P.NIGHT_FROM_MIN or start_min < P.NIGHT_BEFORE_MIN


def night_surcharge(consult_fee_cents, start_min, emergency):
    """夜诊加成只作用于挂号费：ceil(挂号费 × 3/10)。非夜诊为 0。"""
    if not is_night(start_min, emergency):
        return 0
    return ceil(consult_fee_cents * P.NIGHT_RATE_NUM / P.NIGHT_RATE_DEN)


def package_saving(lines):
    """套餐 VACCINE-TRIO：三项各 >=1 件即 9800 → 8000，省 1800；超出件数按单项原价。"""
    have = {l["code"] for l in lines if l["qty"] >= 1}
    return P.PACKAGE_SAVING_CENTS if all(c in have for c in P.PACKAGE_MEMBERS) else 0


def tier_rate_pct(prior_settled_cents):
    """优惠档：截至当日已结实收累计 <50000 无折 / >=50000 95 折 / >=200000 90 折。"""
    if prior_settled_cents >= P.TIER2_THRESHOLD_CENTS:
        return P.TIER2_RATE_PCT
    if prior_settled_cents >= P.TIER1_THRESHOLD_CENTS:
        return P.TIER1_RATE_PCT
    return 0


def tier_discount(gross_cents, rate_pct):
    """优惠档折扣金额：向下取整到分。"""
    return gross_cents * rate_pct // 100


def discount_cap(gross_cents):
    """减免上限：应收的 20%，向下取整到分。"""
    return gross_cents * P.DISCOUNT_CAP_PCT // 100


def compute_bill(consult_fee_cents, start_min, emergency, lines, prior_settled_cents, extra_discount):
    """lines: [{"code","name","qty","unitPriceCents","lineAmountCents"}]，均按单项原价。

    返回账单各分项；减免超上限抛 409 DISCOUNT_TOO_LARGE（拒单，不截断）。
    """
    line_amount = sum(l["lineAmountCents"] for l in lines)
    saving = package_saving(lines)
    surcharge = night_surcharge(consult_fee_cents, start_min, emergency)
    gross = line_amount - saving + consult_fee_cents + surcharge
    rate = tier_rate_pct(prior_settled_cents)
    tier_dc = tier_discount(gross, rate)
    cap = discount_cap(gross)
    if extra_discount > cap:
        raise ApiError("DISCOUNT_TOO_LARGE",
                       "discountCents exceeds cap %d (20%% of gross %d)" % (cap, gross), 409)
    net = gross - tier_dc - extra_discount
    return {
        "lineAmountCents": line_amount,
        "packageUsed": saving > 0,
        "packageSavingCents": saving,
        "consultFeeCents": consult_fee_cents,
        "nightSurchargeCents": surcharge,
        "grossCents": gross,
        "tierRatePct": rate,
        "tierDiscountCents": tier_dc,
        "extraDiscountCents": extra_discount,
        "discountCents": tier_dc + extra_discount,
        "netCents": net,
    }


def prior_settled_cents(fees, pet_id, day):
    """该宠物截至 day（含当日）的已结流水实收合计；本单尚未入账故不计。"""
    return sum(f["netCents"] for f in fees
               if f["petId"] == pet_id and f["status"] == "settled" and f["date"] <= day)


# ── 看板聚合 ──────────────────────────────────────────────────────────────

def appointment_counts(appointments, day):
    by_status = {s: 0 for s in P.ALL_STATUSES}
    total = 0
    for a in appointments:
        if a["date"] != day:
            continue
        total += 1
        by_status[a["status"]] = by_status.get(a["status"], 0) + 1
    return {"total": total, "byStatus": by_status}


def vet_load(appointments, vets, day):
    """各医生当日接诊数＝该医生当日 done + checked-in 的预约数。"""
    out = []
    for v in sorted(vets, key=lambda x: x["id"]):
        active = sum(1 for a in appointments
                     if a["date"] == day and a["vetId"] == v["id"]
                     and a["status"] in ("done", "checked-in"))
        out.append({"vetId": v["id"], "vetName": v["name"], "active": active})
    return out


def revenue_buckets(fees, day):
    """当日已结流水的收入分桶：挂号费 / 诊疗行金额 / 套餐优惠 / 夜诊加成 / 折扣减项 / 实收合计。"""
    rows = [f for f in fees if f["date"] == day and f["status"] == "settled"]
    return {
        "billCount": len(rows),
        "consultFeeCents": sum(f["consultFeeCents"] for f in rows),
        "lineAmountCents": sum(f["lineAmountCents"] for f in rows),
        "packageSavingCents": sum(f["packageSavingCents"] for f in rows),
        "nightSurchargeCents": sum(f["nightSurchargeCents"] for f in rows),
        "discountCents": sum(f["discountCents"] for f in rows),
        "netCents": sum(f["netCents"] for f in rows),
    }
