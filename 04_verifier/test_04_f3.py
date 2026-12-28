"""F3 诊疗计费：行金额、挂号费、夜诊加成、优惠档、流水落账与状态机。"""
from helpers import err_code, ok_data


def bill(client, aid, payload):
    return client.post("/api/appointments/%s/bill" % aid, json=payload)


def test_f3_01_simple_bill(client):
    r = bill(client, "AP-20261223-004", {"items": [{"code": "BLOOD-CBC", "qty": 1}]})
    assert r.status_code == 200, r.text
    d = ok_data(r)
    assert d["billId"] == "FE-20261223-004"
    assert d["appointmentId"] == "AP-20261223-004" and d["petId"] == "P-04"
    assert d["date"] == "2026-12-23"
    assert d["lineAmountCents"] == 6450 and d["consultFeeCents"] == 2000
    assert d["packageUsed"] is False and d["packageSavingCents"] == 0
    assert d["nightSurchargeCents"] == 0
    assert d["grossCents"] == 8450
    assert d["tierRatePct"] == 0 and d["tierDiscountCents"] == 0
    assert d["extraDiscountCents"] == 0 and d["discountCents"] == 0
    assert d["netCents"] == 8450
    assert d["status"] == "settled" and d["settledOn"] == "2026-12-23"
    assert d["items"] == [{"code": "BLOOD-CBC", "name": "血常规", "qty": 1,
                           "unitPriceCents": 6450, "lineAmountCents": 6450}]
    ap = ok_data(client.get("/api/appointments/AP-20261223-004"))
    assert ap["status"] == "done" and ap["billed"] is True


def test_f3_02_line_amounts_multiply(client):
    r = bill(client, "AP-20261223-005",
             {"items": [{"code": "XRAY", "qty": 2}, {"code": "IV-FLUID", "qty": 3}]})
    d = ok_data(r)
    assert d["lineAmountCents"] == 37500
    assert [i["lineAmountCents"] for i in d["items"]] == [24000, 13500]
    assert d["grossCents"] == 39500 and d["netCents"] == 39500
    assert d["tierRatePct"] == 0


def test_f3_03_invalid_bill_payload(client):
    cases = [
        ({"items": []}, 422, "INVALID_PAYLOAD"),
        ({"items": "XRAY"}, 422, "INVALID_PAYLOAD"),
        ({"items": [{"code": "NOPE", "qty": 1}]}, 404, "ITEM_NOT_FOUND"),
        ({"items": [{"code": "XRAY", "qty": 1}, {"code": "XRAY", "qty": 2}]}, 422, "INVALID_PAYLOAD"),
        ({"items": [{"code": "XRAY"}]}, 422, "INVALID_QTY"),
        ({"items": [{"code": "XRAY", "qty": 0}]}, 422, "INVALID_QTY"),
        ({"items": [{"code": "XRAY", "qty": 4}]}, 422, "INVALID_QTY"),
        ({"items": [{"code": "XRAY", "qty": "2"}]}, 422, "INVALID_QTY"),
        ({"items": [{"code": "XRAY", "qty": True}]}, 422, "INVALID_QTY"),
        ({"items": [{"qty": 1}]}, 422, "INVALID_PAYLOAD"),
        ({"items": [{"code": "XRAY", "qty": 1}], "emergency": "yes"}, 422, "INVALID_PAYLOAD"),
        ({"items": [{"code": "XRAY", "qty": 1}], "discountCents": -1}, 422, "INVALID_PAYLOAD"),
        ({"items": [{"code": "XRAY", "qty": 1}], "discountCents": "10"}, 422, "INVALID_PAYLOAD"),
    ]
    for payload, status, code in cases:
        r = bill(client, "AP-20261223-005", payload)
        assert r.status_code == status, (payload, r.text)
        assert err_code(r) == code, payload
    assert ok_data(client.get("/api/appointments/AP-20261223-005"))["billed"] is False
    ok = bill(client, "AP-20261223-005", {"items": [{"code": "XRAY", "qty": 1}],
                                          "discountCents": 0, "emergency": False})
    assert ok.status_code == 200, ok.text
    assert ok_data(ok)["netCents"] == 14000


def test_f3_04_night_by_clock(client):
    # AP-007 开始 1200 = 20:00，即使 emergency=False 也按夜诊（只看挂号费 2000 的 30%）
    r = bill(client, "AP-20261223-007", {"items": [{"code": "IV-FLUID", "qty": 1}]})
    d = ok_data(r)
    assert d["consultFeeCents"] == 2000
    assert d["nightSurchargeCents"] == 600
    assert d["lineAmountCents"] == 4500
    assert d["grossCents"] == 7100 and d["netCents"] == 7100


def test_f3_05_emergency_flag_night(client):
    r = bill(client, "AP-20261223-005",
             {"items": [{"code": "DEWORM", "qty": 1}], "emergency": True})
    d = ok_data(r)
    assert d["nightSurchargeCents"] == 600
    assert d["grossCents"] == 1800 + 2000 + 600 and d["netCents"] == 4400
    # 同日白天（17:00）非急诊：无加成
    r2 = bill(client, "AP-20261223-010", {"items": [{"code": "DEWORM", "qty": 1}]})
    d2 = ok_data(r2)
    assert d2["nightSurchargeCents"] == 0
    assert d2["grossCents"] == 3800 and d2["netCents"] == 3800


def test_f3_06_surgery_consult_fee(client):
    r = bill(client, "AP-20261223-009", {"items": [{"code": "CONSULT", "qty": 1}]})
    d = ok_data(r)
    assert d["consultFeeCents"] == 5000
    assert d["nightSurchargeCents"] == 0
    assert d["grossCents"] == 7000 and d["netCents"] == 7000


def test_f3_07_tier1_and_tier2(client):
    # P-01 历史实收 51950 → 95 折；新预约 12-24
    c1 = client.post("/api/appointments", json={"petId": "P-01", "vetId": "V-02",
                                                "date": "2026-12-24", "startMin": 540, "type": "CONSULT"})
    a1 = ok_data(c1)["id"]
    d1 = ok_data(bill(client, a1, {"items": [{"code": "XRAY", "qty": 1}]}))
    assert d1["grossCents"] == 14000
    assert d1["tierRatePct"] == 5 and d1["tierDiscountCents"] == 700
    assert d1["discountCents"] == 700 and d1["netCents"] == 13300
    # P-03 历史实收 208000 → 90 折
    c2 = client.post("/api/appointments", json={"petId": "P-03", "vetId": "V-03",
                                                "date": "2026-12-24", "startMin": 540, "type": "CONSULT"})
    a2 = ok_data(c2)["id"]
    d2 = ok_data(bill(client, a2, {"items": [{"code": "SURGERY-MINOR", "qty": 1}]}))
    assert d2["grossCents"] == 40000
    assert d2["tierRatePct"] == 10 and d2["tierDiscountCents"] == 4000
    assert d2["netCents"] == 36000


def test_f3_08_prior_same_day_and_settled_guards(client):
    d1 = ok_data(bill(client, "AP-20261223-005",
                      {"items": [{"code": "SURGERY-MINOR", "qty": 1}, {"code": "DENTAL", "qty": 1}]}))
    assert d1["lineAmountCents"] == 64000 and d1["grossCents"] == 66000
    assert d1["tierRatePct"] == 0 and d1["netCents"] == 66000
    # P-05 同日再结一单：累计实收 66000 ≥ 50000 → 95 折（向下取整 6500*5//100=325）
    d2 = ok_data(bill(client, "AP-20261223-012", {"items": [{"code": "IV-FLUID", "qty": 1}]}))
    assert d2["grossCents"] == 6500
    assert d2["tierRatePct"] == 5 and d2["tierDiscountCents"] == 325
    assert d2["netCents"] == 6175
    r = bill(client, "AP-20261223-001", {"items": [{"code": "XRAY", "qty": 1}]})
    assert r.status_code == 409 and err_code(r) == "ALREADY_SETTLED"
    for aid in ("AP-20261223-006", "AP-20261223-008"):
        r = bill(client, aid, {"items": [{"code": "XRAY", "qty": 1}]})
        assert r.status_code == 409 and err_code(r) == "INVALID_STATUS"
    r = bill(client, "AP-20261223-999", {"items": [{"code": "XRAY", "qty": 1}]})
    assert r.status_code == 404 and err_code(r) == "APPOINTMENT_NOT_FOUND"
