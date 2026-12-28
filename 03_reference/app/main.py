"""vetcare 宠物诊所预约挂号与诊疗收费台账 —— 参考解（F1–F5 全部落地，规则在 app/rules.py）。"""
from fastapi import Body, FastAPI, Request
from fastapi.responses import JSONResponse

from . import rules
from .pricing import (ApiError, BLACKLIST_NOSHOW, CONSULT_FEES, QTY_MAX, QTY_MIN,
                      TODAY, appointment_view, fee_view, pet_view)
from .seed import TODAY_COMPACT
from .store import get_state

app = FastAPI(title="vetcare-clinic")


@app.exception_handler(ApiError)
async def _api_error(request: Request, exc: ApiError):
    return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status)


def _find(rows, key, value, code, label):
    for r in rows:
        if r[key] == value:
            return r
    raise ApiError(code, "%s %s not found" % (label, value), 404)


def _body(payload):
    if not isinstance(payload, dict):
        raise ApiError("INVALID_PAYLOAD", "body must be a JSON object", 422)
    return payload


@app.get("/api/health")
def health():
    return {"data": {"status": "ok", "service": "vetcare-clinic"}}


@app.get("/api/pets")
def list_pets(species: str = None):
    state = get_state()
    rows = [pet_view(p) for p in sorted(state["pets"], key=lambda p: p["id"])]
    if species:
        rows = [p for p in rows if p["species"] == species]
    return {"items": rows, "total": len(rows)}


@app.get("/api/pets/{pet_id}")
def get_pet(pet_id: str):
    state = get_state()
    return {"data": pet_view(_find(state["pets"], "id", pet_id, "PET_NOT_FOUND", "pet"))}


@app.get("/api/vets")
def list_vets():
    state = get_state()
    rows = sorted(state["vets"], key=lambda v: v["id"])
    return {"items": rows, "total": len(rows)}


@app.get("/api/items")
def list_items():
    state = get_state()
    rows = sorted(state["items"], key=lambda i: i["code"])
    return {"items": rows, "total": len(rows)}


@app.get("/api/appointments")
def list_appointments(date: str = None, vetId: str = None, petId: str = None, status: str = None):
    state = get_state()
    rows = sorted(state["appointments"], key=lambda a: (a["date"], a["startMin"], a["id"]))
    if date:
        rows = [a for a in rows if a["date"] == date]
    if vetId:
        rows = [a for a in rows if a["vetId"] == vetId]
    if petId:
        rows = [a for a in rows if a["petId"] == petId]
    if status:
        rows = [a for a in rows if a["status"] == status]
    items = [appointment_view(a, state["fees"]) for a in rows]
    return {"items": items, "total": len(items)}


@app.get("/api/appointments/{appointment_id}")
def get_appointment(appointment_id: str):
    state = get_state()
    a = _find(state["appointments"], "id", appointment_id, "APPOINTMENT_NOT_FOUND", "appointment")
    return {"data": appointment_view(a, state["fees"])}


@app.post("/api/appointments", status_code=201)
def create_appointment(payload: dict = Body(...)):
    """F1 预约挂号。校验顺序：422 参数字段 → 404 主数据 → 409 黑名单 → 409 时段 → 409 同宠当日。"""
    state = get_state()
    body = _body(payload)
    for key in ("petId", "vetId", "date", "startMin", "type"):
        if key not in body:
            raise ApiError("INVALID_PAYLOAD", "missing field: %s" % key, 422)
    atype = rules.check_type(body["type"])
    day = rules.check_date(body["date"])
    start = rules.check_slot(body["startMin"])
    pet = _find(state["pets"], "id", body["petId"], "PET_NOT_FOUND", "pet")
    vet = _find(state["vets"], "id", body["vetId"], "VET_NOT_FOUND", "vet")
    if pet["noShowCount"] >= BLACKLIST_NOSHOW:
        raise ApiError("PET_BLACKLISTED",
                       "pet %s has %d no-shows, booking blocked" % (pet["id"], pet["noShowCount"]), 409)
    taken = rules.slot_conflict(state["appointments"], vet["id"], day, start)
    if taken is not None:
        raise ApiError("SLOT_TAKEN",
                       "vet %s already has %s at %s+%d" % (vet["id"], taken["id"], day, start), 409)
    dup = rules.duplicate_visit(state["appointments"], pet["id"], day)
    if dup is not None:
        raise ApiError("DUPLICATE_VISIT",
                       "pet %s already has %s on %s" % (pet["id"], dup["id"], day), 409)
    appt = {
        "id": "AP-%s-%03d" % (TODAY_COMPACT, state["seq"]["appointment"]),
        "petId": pet["id"], "vetId": vet["id"], "date": day, "startMin": start,
        "type": atype, "status": "booked",
    }
    state["seq"]["appointment"] += 1
    state["appointments"].append(appt)
    return {"data": appointment_view(appt, state["fees"])}


@app.patch("/api/appointments/{appointment_id}")
def update_appointment(appointment_id: str, payload: dict = Body(...)):
    """F2 改约：只许改 date / startMin；done 与 cancelled 不可改。"""
    state = get_state()
    body = _body(payload)
    a = _find(state["appointments"], "id", appointment_id, "APPOINTMENT_NOT_FOUND", "appointment")
    if a["status"] in ("done", "cancelled", "no-show"):
        raise ApiError("INVALID_STATUS", "only booked or checked-in visits can be moved", 409)
    day = rules.check_date(body["date"]) if "date" in body else a["date"]
    start = rules.check_slot(body["startMin"]) if "startMin" in body else a["startMin"]
    if day == a["date"] and start == a["startMin"]:
        return {"data": appointment_view(a, state["fees"])}
    taken = rules.slot_conflict(state["appointments"], a["vetId"], day, start, exclude_id=a["id"])
    if taken is not None:
        raise ApiError("SLOT_TAKEN", "vet %s already has %s at %s+%d"
                       % (a["vetId"], taken["id"], day, start), 409)
    if day != a["date"]:
        dup = rules.duplicate_visit(state["appointments"], a["petId"], day, exclude_id=a["id"])
        if dup is not None:
            raise ApiError("DUPLICATE_VISIT", "pet %s already has %s on %s"
                           % (a["petId"], dup["id"], day), 409)
    a["date"] = day
    a["startMin"] = start
    return {"data": appointment_view(a, state["fees"])}


@app.post("/api/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: str, payload: dict = Body(...)):
    """F2 取消：仅 booked 可取消；距开始不足 2 小时 → 409 LATE_CANCEL。"""
    state = get_state()
    body = _body(payload)
    a = _find(state["appointments"], "id", appointment_id, "APPOINTMENT_NOT_FOUND", "appointment")
    if a["status"] != "booked":
        raise ApiError("INVALID_STATUS", "only booked visits can be cancelled", 409)
    asof_day, asof_min = rules.parse_asof(body.get("asOf"))
    if rules.is_late_cancel(a["date"], a["startMin"], asof_day, asof_min):
        raise ApiError("LATE_CANCEL", "cancel window closed (%d minutes before start)"
                       % rules.minutes_until(a["date"], a["startMin"], asof_day, asof_min), 409)
    a["status"] = "cancelled"
    return {"data": appointment_view(a, state["fees"])}


@app.post("/api/appointments/sweep-no-show")
def sweep_no_show(payload: dict = Body(...)):
    """F2 爽约清扫：asOf 已过开始时间且仍 booked → no-show，并把该宠物 noShowCount +1。"""
    state = get_state()
    body = _body(payload)
    asof_day, asof_min = rules.parse_asof(body.get("asOf"))
    pets = {p["id"]: p for p in state["pets"]}
    swept = []
    for a in state["appointments"]:
        if a["status"] != "booked":
            continue
        if rules.minutes_until(a["date"], a["startMin"], asof_day, asof_min) <= 0:
            a["status"] = "no-show"
            pets[a["petId"]]["noShowCount"] += 1
            swept.append(a["id"])
    return {"data": {"asOf": body.get("asOf"), "swept": swept, "count": len(swept)}}


@app.post("/api/appointments/{appointment_id}/bill")
def bill_appointment(appointment_id: str, payload: dict = Body(...)):
    """F3/F4 诊疗计费：行金额按单项原价，套餐/夜诊/优惠档/减免逐项扣减，落一条 settled 流水。"""
    state = get_state()
    body = _body(payload)
    a = _find(state["appointments"], "id", appointment_id, "APPOINTMENT_NOT_FOUND", "appointment")
    if a["status"] in ("cancelled", "no-show"):
        raise ApiError("INVALID_STATUS", "cancelled or no-show visits cannot be billed", 409)
    if any(f["appointmentId"] == a["id"] for f in state["fees"]):
        raise ApiError("ALREADY_SETTLED", "appointment %s already has a settled bill" % a["id"], 409)
    raw_items = body.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ApiError("INVALID_PAYLOAD", "items must be a non-empty list", 422)
    pmap = {i["code"]: i for i in state["items"]}
    lines, seen = [], set()
    for row in raw_items:
        if not isinstance(row, dict) or not isinstance(row.get("code"), str):
            raise ApiError("INVALID_PAYLOAD", "each item needs a string code", 422)
        code = row["code"]
        if code not in pmap:
            raise ApiError("ITEM_NOT_FOUND", "item %s not found" % code, 404)
        if code in seen:
            raise ApiError("INVALID_PAYLOAD", "duplicate item code: %s" % code, 422)
        seen.add(code)
        qty = row.get("qty")
        if isinstance(qty, bool) or not isinstance(qty, int) or not (QTY_MIN <= qty <= QTY_MAX):
            raise ApiError("INVALID_QTY", "qty must be an integer within %d..%d" % (QTY_MIN, QTY_MAX), 422)
        price = pmap[code]["priceCents"]
        lines.append({"code": code, "name": pmap[code]["name"], "qty": qty,
                      "unitPriceCents": price, "lineAmountCents": price * qty})
    emergency = body.get("emergency", False)
    if not isinstance(emergency, bool):
        raise ApiError("INVALID_PAYLOAD", "emergency must be a boolean", 422)
    extra = body.get("discountCents", 0)
    if isinstance(extra, bool) or not isinstance(extra, int) or extra < 0:
        raise ApiError("INVALID_PAYLOAD", "discountCents must be a non-negative integer", 422)
    prior = rules.prior_settled_cents(state["fees"], a["petId"], a["date"])
    totals = rules.compute_bill(CONSULT_FEES[a["type"]], a["startMin"], emergency, lines, prior, extra)
    fee = {
        "billId": "FE-%s-%03d" % (TODAY_COMPACT, state["seq"]["fee"]),
        "appointmentId": a["id"], "petId": a["petId"], "date": a["date"], "items": lines,
    }
    fee.update(totals)
    fee.update({"status": "settled", "settledOn": TODAY})
    state["seq"]["fee"] += 1
    state["fees"].append(fee)
    a["status"] = "done"
    return {"data": fee_view(fee)}


@app.get("/api/dashboard")
def dashboard(date: str = None):
    """F5 看板：当日预约计数、医生接诊数、收入分桶、黑名单宠物数与爽约数。"""
    state = get_state()
    day = TODAY if not date else rules.parse_date(date).isoformat()
    counts = rules.appointment_counts(state["appointments"], day)
    return {"data": {
        "date": day,
        "appointments": counts,
        "vetLoad": rules.vet_load(state["appointments"], state["vets"], day),
        "revenue": rules.revenue_buckets(state["fees"], day),
        "blacklistPetCount": sum(1 for p in state["pets"] if p["noShowCount"] >= BLACKLIST_NOSHOW),
        "noShowCount": counts["byStatus"].get("no-show", 0),
    }}
