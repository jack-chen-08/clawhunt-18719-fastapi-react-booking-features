"""F2 改约 / 取消 / 爽约清扫：占用与同宠互斥、2 小时门槛、爽约累计。"""
from helpers import err_code, ok_data, patch_json, post_json


def test_f2_01_reschedule_ok(client):
    r = patch_json(client, "/api/appointments/AP-20261223-005", {"startMin": 780})
    assert r.status_code == 200, r.text
    d = ok_data(r)
    assert d["id"] == "AP-20261223-005" and d["startMin"] == 780 and d["endMin"] == 810
    assert d["status"] == "booked" and d["date"] == "2026-12-23"
    # 改到同一时段是幂等的
    same = ok_data(patch_json(client, "/api/appointments/AP-20261223-005",
                              {"date": "2026-12-23", "startMin": 780}))
    assert same["startMin"] == 780 and same["status"] == "booked"
    got = ok_data(client.get("/api/appointments/AP-20261223-005"))
    assert got["startMin"] == 780


def test_f2_02_reschedule_conflicts(client):
    r = patch_json(client, "/api/appointments/AP-20261223-005", {"startMin": 660})
    assert r.status_code == 409 and err_code(r) == "SLOT_TAKEN"
    # 改到 12-27：V-01 该时段空闲，但 P-05 当日已有 AP-012 → 同宠当日互斥
    r = patch_json(client, "/api/appointments/AP-20261223-005", {"date": "2026-12-27", "startMin": 840})
    assert r.status_code == 409 and err_code(r) == "DUPLICATE_VISIT"
    got = ok_data(client.get("/api/appointments/AP-20261223-005"))
    assert got["date"] == "2026-12-23" and got["startMin"] == 840


def test_f2_03_reschedule_invalid_status_and_args(client):
    for aid in ("AP-20261223-001", "AP-20261223-008", "AP-20261223-006"):
        r = patch_json(client, "/api/appointments/" + aid, {"startMin": 540})
        assert r.status_code == 409, aid
        assert err_code(r) == "INVALID_STATUS"
    r = patch_json(client, "/api/appointments/AP-20261223-999", {"startMin": 540})
    assert r.status_code == 404 and err_code(r) == "APPOINTMENT_NOT_FOUND"
    r = patch_json(client, "/api/appointments/AP-20261223-005", {"startMin": 555})
    assert r.status_code == 422 and err_code(r) == "INVALID_SLOT"
    r = patch_json(client, "/api/appointments/AP-20261223-005", {"date": "2027-01-07"})
    assert r.status_code == 422 and err_code(r) == "INVALID_DATE"


def test_f2_04_reschedule_checked_in(client):
    r = patch_json(client, "/api/appointments/AP-20261223-004", {"startMin": 840})
    assert r.status_code == 200, r.text
    d = ok_data(r)
    assert d["status"] == "checked-in" and d["startMin"] == 840 and d["endMin"] == 870


def test_f2_05_cancel_window_boundary(client):
    # AP-007 开始 1200（20:00）；18:00 距开始正好 120 分钟 → 可取消
    r = post_json(client, "/api/appointments/AP-20261223-007/cancel", {"asOf": "2026-12-23T18:00"})
    assert r.status_code == 200, r.text
    assert ok_data(r)["status"] == "cancelled"
    # AP-005 开始 840（14:00）；12:01 距开始 119 分钟 → LATE_CANCEL
    late = post_json(client, "/api/appointments/AP-20261223-005/cancel", {"asOf": "2026-12-23T12:01"})
    assert late.status_code == 409 and err_code(late) == "LATE_CANCEL"
    assert ok_data(client.get("/api/appointments/AP-20261223-005"))["status"] == "booked"
    # 12:00 正好 120 分钟 → 放行
    ok = post_json(client, "/api/appointments/AP-20261223-005/cancel", {"asOf": "2026-12-23T12:00"})
    assert ok.status_code == 200 and ok_data(ok)["status"] == "cancelled"


def test_f2_06_cancel_invalid_states_and_asof(client):
    for aid in ("AP-20261223-001", "AP-20261223-004", "AP-20261223-006", "AP-20261223-008"):
        r = post_json(client, "/api/appointments/" + aid + "/cancel", {"asOf": "2026-12-23T08:00"})
        assert r.status_code == 409, aid
        assert err_code(r) == "INVALID_STATUS"
    r = post_json(client, "/api/appointments/AP-20261223-999/cancel", {"asOf": "2026-12-23T08:00"})
    assert r.status_code == 404 and err_code(r) == "APPOINTMENT_NOT_FOUND"
    r = post_json(client, "/api/appointments/AP-20261223-005/cancel", {"asOf": "2026-12-23 09:00"})
    assert r.status_code == 422 and err_code(r) == "INVALID_ASOF"
    r = post_json(client, "/api/appointments/AP-20261223-005/cancel", {"asOf": "2026-12-23T25:00"})
    assert r.status_code == 422 and err_code(r) == "INVALID_ASOF"
    ok = post_json(client, "/api/appointments/AP-20261223-005/cancel", {"asOf": "2026-12-23T09:00"})
    assert ok.status_code == 200 and ok_data(ok)["status"] == "cancelled"
    again = post_json(client, "/api/appointments/AP-20261223-005/cancel", {"asOf": "2026-12-23T09:00"})
    assert again.status_code == 409 and err_code(again) == "INVALID_STATUS"


def test_f2_07_sweep_no_show(client):
    r = post_json(client, "/api/appointments/sweep-no-show", {"asOf": "2026-12-23T15:00"})
    assert r.status_code == 200, r.text
    d = ok_data(r)
    assert d["count"] == 1 and d["swept"] == ["AP-20261223-005"]
    assert d["asOf"] == "2026-12-23T15:00"
    assert ok_data(client.get("/api/appointments/AP-20261223-005"))["status"] == "no-show"
    pet = ok_data(client.get("/api/pets/P-05"))
    assert pet["noShowCount"] == 3 and pet["blacklisted"] is True
    # 重复清扫幂等：无新增
    again = ok_data(post_json(client, "/api/appointments/sweep-no-show", {"asOf": "2026-12-23T15:00"}))
    assert again["count"] == 0 and again["swept"] == []
    # 扫到 12-27 20:00：剩余的 5 条 booked 全部转 no-show
    all_swept = ok_data(post_json(client, "/api/appointments/sweep-no-show", {"asOf": "2026-12-27T20:00"}))
    assert all_swept["count"] == 5
    assert set(all_swept["swept"]) == {
        "AP-20261223-007", "AP-20261223-009", "AP-20261223-010",
        "AP-20261223-011", "AP-20261223-012"}
    assert ok_data(client.get("/api/pets/P-05"))["noShowCount"] == 4
    assert ok_data(client.get("/api/pets/P-07"))["noShowCount"] == 3
    r = post_json(client, "/api/appointments/sweep-no-show", {"asOf": "bad"})
    assert r.status_code == 422 and err_code(r) == "INVALID_ASOF"
