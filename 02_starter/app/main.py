"""vetcare 宠物诊所预约挂号与诊疗收费台账 —— 初始工程（只读查询可用，F1–F5 一律 501）。"""
from fastapi import Body, FastAPI, Request
from fastapi.responses import JSONResponse

from .pricing import ApiError, appointment_view, pet_view
from .store import get_state

app = FastAPI(title="vetcare-clinic")


@app.exception_handler(ApiError)
async def _api_error(request: Request, exc: ApiError):
    return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status)


def _not_implemented():
    raise ApiError("NOT_IMPLEMENTED", "待实现（F1–F5），见 docs/功能缺口.md", 501)


def _find(rows, key, value, code, label):
    for r in rows:
        if r[key] == value:
            return r
    raise ApiError(code, "%s %s not found" % (label, value), 404)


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
    _not_implemented()


@app.patch("/api/appointments/{appointment_id}")
def update_appointment(appointment_id: str, payload: dict = Body(...)):
    _not_implemented()


@app.post("/api/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: str, payload: dict = Body(...)):
    _not_implemented()


@app.post("/api/appointments/sweep-no-show")
def sweep_no_show(payload: dict = Body(...)):
    _not_implemented()


@app.post("/api/appointments/{appointment_id}/bill")
def bill_appointment(appointment_id: str, payload: dict = Body(...)):
    _not_implemented()


@app.get("/api/dashboard")
def dashboard(date: str = None):
    _not_implemented()
