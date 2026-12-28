"""F4 套餐 VACCINE-TRIO 与减免上限 20%：套餐只认三项齐备，超上限整单拒收。"""
from helpers import err_code, ok_data


def bill(client, aid, payload):
    return client.post("/api/appointments/%s/bill" % aid, json=payload)


TRIO = [{"code": "VACCINE-CORE", "qty": 1},
        {"code": "VACCINE-RABIES", "qty": 1},
        {"code": "DEWORM", "qty": 1}]


def test_f4_01_package_full_trio(client):
    r = bill(client, "AP-20261223-005", {"items": TRIO})
    assert r.status_code == 200, r.text
    d = ok_data(r)
    assert d["lineAmountCents"] == 9800
    assert d["packageUsed"] is True and d["packageSavingCents"] == 1800
    assert d["consultFeeCents"] == 2000 and d["nightSurchargeCents"] == 0
    assert d["grossCents"] == 10000 and d["netCents"] == 10000


def test_f4_02_package_requires_all_three(client):
    r = bill(client, "AP-20261223-004",
             {"items": [{"code": "VACCINE-CORE", "qty": 1}, {"code": "DEWORM", "qty": 1}]})
    d = ok_data(r)
    assert d["lineAmountCents"] == 6600
    assert d["packageUsed"] is False and d["packageSavingCents"] == 0
    assert d["grossCents"] == 8600 and d["netCents"] == 8600


def test_f4_03_package_extra_quantity(client):
    r = bill(client, "AP-20261223-010",
             {"items": [{"code": "VACCINE-CORE", "qty": 2},
                        {"code": "VACCINE-RABIES", "qty": 1},
                        {"code": "DEWORM", "qty": 1}]})
    d = ok_data(r)
    assert d["lineAmountCents"] == 14600
    assert d["items"][0]["lineAmountCents"] == 9600
    assert d["packageUsed"] is True and d["packageSavingCents"] == 1800
    assert d["grossCents"] == 14800 and d["netCents"] == 14800


def test_f4_04_discount_at_cap(client):
    # 应收 8450，20% 上限向下取整 = 1690，正好等于上限可收
    r = bill(client, "AP-20261223-004",
             {"items": [{"code": "BLOOD-CBC", "qty": 1}], "discountCents": 1690})
    assert r.status_code == 200, r.text
    d = ok_data(r)
    assert d["grossCents"] == 8450
    assert d["extraDiscountCents"] == 1690 and d["discountCents"] == 1690
    assert d["netCents"] == 6760


def test_f4_05_discount_over_cap_rejected(client):
    r = bill(client, "AP-20261223-004",
             {"items": [{"code": "BLOOD-CBC", "qty": 1}], "discountCents": 1691})
    assert r.status_code == 409 and err_code(r) == "DISCOUNT_TOO_LARGE"
    ap = ok_data(client.get("/api/appointments/AP-20261223-004"))
    assert ap["status"] == "checked-in" and ap["billed"] is False
    # 拒单不落流水，回到上限内可正常结
    ok = bill(client, "AP-20261223-004",
              {"items": [{"code": "BLOOD-CBC", "qty": 1}], "discountCents": 1690})
    assert ok.status_code == 200, ok.text
    assert ok_data(ok)["netCents"] == 6760


def test_f4_06_cap_on_package_and_night_gross(client):
    # AP-007 在 20:00：行 9800 - 套餐 1800 + 挂号 2000 + 夜诊 600 = 10600，上限 2120
    r = bill(client, "AP-20261223-007", {"items": TRIO, "discountCents": 2121})
    assert r.status_code == 409 and err_code(r) == "DISCOUNT_TOO_LARGE"
    d = ok_data(bill(client, "AP-20261223-007", {"items": TRIO, "discountCents": 2120}))
    assert d["lineAmountCents"] == 9800 and d["packageSavingCents"] == 1800
    assert d["consultFeeCents"] == 2000 and d["nightSurchargeCents"] == 600
    assert d["grossCents"] == 10600
    assert d["discountCents"] == 2120 and d["netCents"] == 8480


def test_f4_07_tier_and_extra_discount_combine(client):
    # P-01 历史 51950 → 95 折；应收 14000，档折 700，另减 500，实收 12800
    c = client.post("/api/appointments", json={"petId": "P-01", "vetId": "V-02",
                                               "date": "2026-12-24", "startMin": 540, "type": "CONSULT"})
    aid = ok_data(c)["id"]
    over = bill(client, aid, {"items": [{"code": "XRAY", "qty": 1}], "discountCents": 2801})
    assert over.status_code == 409 and err_code(over) == "DISCOUNT_TOO_LARGE"
    d = ok_data(bill(client, aid, {"items": [{"code": "XRAY", "qty": 1}], "discountCents": 500}))
    assert d["grossCents"] == 14000
    assert d["tierRatePct"] == 5 and d["tierDiscountCents"] == 700
    assert d["extraDiscountCents"] == 500 and d["discountCents"] == 1200
    assert d["netCents"] == 12800
