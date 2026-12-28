"""F1 预约挂号：校验顺序、日期窗、时段格、黑名单、占用与同宠当日互斥、挂号费定档。"""
from helpers import err_code, ok_data

BASE = {"petId": "P-09", "vetId": "V-02", "date": "2026-12-23", "startMin": 780, "type": "CONSULT"}


def mk(**kw):
    payload = dict(BASE)
    payload.update(kw)
    return payload


def test_f1_01_create_booking_and_consult_fee(client):
    r = client.post("/api/appointments", json=BASE)
    assert r.status_code == 201, r.text
    d = ok_data(r)
    assert d["id"] == "AP-20261223-013"
    assert d["status"] == "booked" and d["billed"] is False
    assert d["petId"] == "P-09" and d["vetId"] == "V-02"
    assert d["date"] == "2026-12-23" and d["startMin"] == 780 and d["endMin"] == 810
    assert d["type"] == "CONSULT" and d["consultFeeCents"] == 2000
    d2 = ok_data(client.post("/api/appointments", json=mk(petId="P-14", vetId="V-03", startMin=540, type="VACCINE")))
    assert d2["id"] == "AP-20261223-014" and d2["consultFeeCents"] == 1500
    d3 = ok_data(client.post("/api/appointments", json=mk(petId="P-15", vetId="V-04", startMin=540, type="SURGERY")))
    assert d3["id"] == "AP-20261223-015" and d3["consultFeeCents"] == 5000


def test_f1_02_missing_fields(client):
    for key in ("petId", "vetId", "date", "startMin", "type"):
        payload = mk()
        payload.pop(key)
        r = client.post("/api/appointments", json=payload)
        assert r.status_code == 422, key
        assert err_code(r) == "INVALID_PAYLOAD"


def test_f1_03_invalid_type_and_date_format(client):
    r = client.post("/api/appointments", json=mk(type="DENTAL"))
    assert r.status_code == 422 and err_code(r) == "INVALID_TYPE"
    r = client.post("/api/appointments", json=mk(type="consult"))
    assert r.status_code == 422 and err_code(r) == "INVALID_TYPE"
    r = client.post("/api/appointments", json=mk(date="2026/12/23"))
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"
    r = client.post("/api/appointments", json=mk(date="2026-02-30"))
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"


def test_f1_04_date_window(client):
    r = client.post("/api/appointments", json=mk(date="2026-12-22"))
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"
    r = client.post("/api/appointments", json=mk(date="2027-01-07"))
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"
    ok = client.post("/api/appointments", json=mk(petId="P-10", date="2027-01-06", startMin=1080))
    assert ok.status_code == 201, ok.text
    d = ok_data(ok)
    assert d["date"] == "2027-01-06" and d["startMin"] == 1080 and d["endMin"] == 1110


def test_f1_05_slot_rules(client):
    for bad in (555, 510, 1110, 1095, "540", True, None):
        r = client.post("/api/appointments", json=mk(startMin=bad))
        assert r.status_code == 422, bad
        assert err_code(r) == "INVALID_SLOT"


def test_f1_06_blacklist_threshold(client):
    r = client.post("/api/appointments", json=mk(petId="P-07", vetId="V-01", date="2026-12-26", startMin=600))
    assert r.status_code == 409 and err_code(r) == "PET_BLACKLISTED"
    r = client.post("/api/appointments", json=mk(petId="P-12", vetId="V-01", date="2026-12-26", startMin=660))
    assert r.status_code == 409 and err_code(r) == "PET_BLACKLISTED"
    # 爽约 2 次（未达阈值 3）仍可挂号
    ok = client.post("/api/appointments", json=mk(petId="P-05", vetId="V-02", date="2026-12-26", startMin=540))
    assert ok.status_code == 201, ok.text
    assert ok_data(ok)["petId"] == "P-05"


def test_f1_07_slot_taken_and_released_slots(client):
    r = client.post("/api/appointments", json=mk(petId="P-09", vetId="V-04", date="2026-12-26", startMin=600))
    assert r.status_code == 409 and err_code(r) == "SLOT_TAKEN"
    # 已取消的时段可再挂
    ok = client.post("/api/appointments", json=mk(petId="P-16", vetId="V-01", date="2026-12-24", startMin=540))
    assert ok.status_code == 201, ok.text
    # 爽约的时段同样释放
    ok2 = client.post("/api/appointments", json=mk(petId="P-16", vetId="V-03", date="2026-12-23", startMin=900))
    assert ok2.status_code == 201, ok2.text


def test_f1_08_duplicate_visit_and_not_found(client):
    r = client.post("/api/appointments", json=mk(petId="P-02", vetId="V-03", date="2026-12-23", startMin=720))
    assert r.status_code == 409 and err_code(r) == "DUPLICATE_VISIT"
    r = client.post("/api/appointments", json=mk(petId="P-99"))
    assert r.status_code == 404 and err_code(r) == "PET_NOT_FOUND"
    r = client.post("/api/appointments", json=mk(vetId="V-99"))
    assert r.status_code == 404 and err_code(r) == "VET_NOT_FOUND"
