"""R01–R10 回归：只读查询接口（初始工程与参考解都必须通过）。"""
from helpers import err_code


def test_r01_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["data"] == {"status": "ok", "service": "vetcare-clinic"}


def test_r02_pets_list(client):
    body = client.get("/api/pets").json()
    assert body["total"] == 16
    rows = body["items"]
    assert len(rows) == 16
    assert [p["id"] for p in rows] == ["P-%02d" % i for i in range(1, 17)]
    p1 = rows[0]
    assert p1["name"] == "豆包" and p1["species"] == "DOG"
    assert set(p1) == {"id", "name", "species", "ownerName", "ownerPhone",
                       "noShowCount", "blacklisted"}


def test_r03_pets_species_filter(client):
    dog = client.get("/api/pets", params={"species": "DOG"}).json()
    cat = client.get("/api/pets", params={"species": "CAT"}).json()
    exotic = client.get("/api/pets", params={"species": "EXOTIC"}).json()
    assert dog["total"] == 7 and all(p["species"] == "DOG" for p in dog["items"])
    assert cat["total"] == 5 and all(p["species"] == "CAT" for p in cat["items"])
    assert exotic["total"] == 4 and all(p["species"] == "EXOTIC" for p in exotic["items"])
    assert client.get("/api/pets", params={"species": "BIRD"}).json()["total"] == 0


def test_r04_pet_detail_and_blacklist_flag(client):
    d = client.get("/api/pets/P-01").json()["data"]
    assert d["name"] == "豆包" and d["noShowCount"] == 0 and d["blacklisted"] is False
    blk = client.get("/api/pets/P-07").json()["data"]
    assert blk["noShowCount"] == 3 and blk["blacklisted"] is True
    blk2 = client.get("/api/pets/P-12").json()["data"]
    assert blk2["blacklisted"] is True
    r = client.get("/api/pets/P-99")
    assert r.status_code == 404 and err_code(r) == "PET_NOT_FOUND"


def test_r05_vets_list(client):
    body = client.get("/api/vets").json()
    assert body["total"] == 5
    assert [v["id"] for v in body["items"]] == ["V-01", "V-02", "V-03", "V-04", "V-05"]
    assert body["items"][0]["name"] == "林清"
    assert body["items"][0]["specialty"] == "内科"


def test_r06_items_list(client):
    body = client.get("/api/items").json()
    assert body["total"] == 10
    price = {i["code"]: i["priceCents"] for i in body["items"]}
    assert price == {
        "CONSULT": 2000, "VACCINE-CORE": 4800, "VACCINE-RABIES": 3200, "DEWORM": 1800,
        "BLOOD-CBC": 6450, "XRAY": 12000, "US": 15000, "SURGERY-MINOR": 38000,
        "DENTAL": 26000, "IV-FLUID": 4500,
    }


def test_r07_appointments_list_sorted(client):
    body = client.get("/api/appointments").json()
    assert body["total"] == 12
    ids = [a["id"] for a in body["items"]]
    assert ids[0] == "AP-20261223-001" and ids[-1] == "AP-20261223-012"
    keys = [(a["date"], a["startMin"]) for a in body["items"]]
    assert keys == sorted(keys)


def test_r08_appointments_date_filter(client):
    d23 = client.get("/api/appointments", params={"date": "2026-12-23"}).json()
    d24 = client.get("/api/appointments", params={"date": "2026-12-24"}).json()
    d31 = client.get("/api/appointments", params={"date": "2026-12-31"}).json()
    assert d23["total"] == 7 and all(a["date"] == "2026-12-23" for a in d23["items"])
    assert d24["total"] == 2
    assert d31["total"] == 0 and d31["items"] == []


def test_r09_appointments_filters(client):
    booked = client.get("/api/appointments", params={"status": "booked"}).json()
    assert booked["total"] == 6
    assert {a["id"] for a in booked["items"]} == {
        "AP-20261223-005", "AP-20261223-007", "AP-20261223-009",
        "AP-20261223-010", "AP-20261223-011", "AP-20261223-012"}
    v1 = client.get("/api/appointments", params={"vetId": "V-01"}).json()
    assert v1["total"] == 5 and all(a["vetId"] == "V-01" for a in v1["items"])
    p5 = client.get("/api/appointments", params={"petId": "P-05"}).json()
    assert {a["id"] for a in p5["items"]} == {"AP-20261223-005", "AP-20261223-012"}


def test_r10_appointment_detail(client):
    a4 = client.get("/api/appointments/AP-20261223-004").json()["data"]
    assert a4["petId"] == "P-04" and a4["vetId"] == "V-05"
    assert a4["date"] == "2026-12-23" and a4["startMin"] == 720 and a4["endMin"] == 750
    assert a4["type"] == "CONSULT" and a4["consultFeeCents"] == 2000
    assert a4["status"] == "checked-in" and a4["billed"] is False
    a2 = client.get("/api/appointments/AP-20261223-002").json()["data"]
    assert a2["status"] == "done" and a2["billed"] is True
    r = client.get("/api/appointments/AP-20261223-999")
    assert r.status_code == 404 and err_code(r) == "APPOINTMENT_NOT_FOUND"
