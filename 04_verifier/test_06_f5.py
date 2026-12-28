"""F5 看板：当日预约计数、医生接诊数、收入分桶、黑名单与爽约数（含写入后联动）。"""
from helpers import err_code, ok_data


def dash(client, **params):
    r = client.get("/api/dashboard", params=params)
    assert r.status_code == 200, r.text
    return ok_data(r)


def test_f5_01_default_day_counts(client):
    d = dash(client)
    assert d["date"] == "2026-12-23"
    assert d["appointments"]["total"] == 7
    assert d["appointments"]["byStatus"] == {
        "booked": 2, "checked-in": 1, "done": 3, "cancelled": 0, "no-show": 1}


def test_f5_02_vet_load(client):
    d = dash(client)
    assert [r["vetId"] for r in d["vetLoad"]] == ["V-01", "V-02", "V-03", "V-04", "V-05"]
    load = {r["vetId"]: r for r in d["vetLoad"]}
    assert load["V-01"] == {"vetId": "V-01", "vetName": "林清", "active": 2}
    assert load["V-02"]["active"] == 1
    assert load["V-03"]["active"] == 0
    assert load["V-04"]["active"] == 0
    assert load["V-05"]["active"] == 1


def test_f5_03_revenue_buckets(client):
    rev = dash(client)["revenue"]
    assert rev == {
        "billCount": 3,
        "consultFeeCents": 5000,
        "lineAmountCents": 263450,
        "packageSavingCents": 0,
        "nightSurchargeCents": 0,
        "discountCents": 0,
        "netCents": 268450,
    }


def test_f5_04_blacklist_and_no_show(client):
    d = dash(client)
    assert d["blacklistPetCount"] == 2
    assert d["noShowCount"] == 1


def test_f5_05_date_param_and_invalid(client):
    d24 = dash(client, date="2026-12-24")
    assert d24["date"] == "2026-12-24"
    assert d24["appointments"]["total"] == 2
    assert d24["appointments"]["byStatus"] == {
        "booked": 1, "checked-in": 0, "done": 0, "cancelled": 1, "no-show": 0}
    assert d24["revenue"]["billCount"] == 0 and d24["revenue"]["netCents"] == 0
    assert all(r["active"] == 0 for r in d24["vetLoad"])
    d25 = dash(client, date="2026-12-25")
    assert d25["appointments"]["total"] == 1 and d25["appointments"]["byStatus"]["booked"] == 1
    r = client.get("/api/dashboard", params={"date": "2026-13-01"})
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"
    r = client.get("/api/dashboard", params={"date": "2026-12-23x"})
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"


def test_f5_06_reflects_new_booking_bill_and_sweep(client):
    c = client.post("/api/appointments", json={"petId": "P-14", "vetId": "V-03",
                                               "date": "2026-12-24", "startMin": 540, "type": "VACCINE"})
    assert c.status_code == 201, c.text
    b = client.post("/api/appointments/AP-20261223-009/bill",
                    json={"items": [{"code": "XRAY", "qty": 1}]})
    assert b.status_code == 200, b.text
    d24 = dash(client, date="2026-12-24")
    assert d24["appointments"]["total"] == 3
    assert d24["appointments"]["byStatus"]["booked"] == 1
    assert d24["appointments"]["byStatus"]["done"] == 1
    assert d24["appointments"]["byStatus"]["cancelled"] == 1
    load24 = {r["vetId"]: r["active"] for r in d24["vetLoad"]}
    assert load24["V-02"] == 1 and load24["V-03"] == 0
    assert d24["revenue"]["billCount"] == 1
    assert d24["revenue"]["consultFeeCents"] == 5000
    assert d24["revenue"]["lineAmountCents"] == 12000
    assert d24["revenue"]["netCents"] == 17000
    s = client.post("/api/appointments/sweep-no-show", json={"asOf": "2026-12-23T15:00"})
    assert s.status_code == 200 and ok_data(s)["count"] == 1
    d23 = dash(client, date="2026-12-23")
    assert d23["noShowCount"] == 2
    assert d23["blacklistPetCount"] == 3
    assert d23["appointments"]["byStatus"]["booked"] == 1
    assert d23["appointments"]["byStatus"]["no-show"] == 2
    assert d23["appointments"]["total"] == 7
