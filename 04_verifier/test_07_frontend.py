"""前端静态契约：读 03_reference 与 02_starter 的 frontend/src 源文件（不依赖 cwd），
并核对其调用的接口在当前后端（cwd）可达。"""
from pathlib import Path

from helpers import err_code, ok_data

BASE = Path(__file__).resolve().parents[1]
REF_SRC = BASE / "03_reference" / "frontend" / "src"
STARTER_SRC = BASE / "02_starter" / "frontend" / "src"


def read(path):
    assert path.exists(), str(path)
    return path.read_text(encoding="utf-8")


def test_fe_01_booking_form_and_backend_post(client):
    for src in (REF_SRC, STARTER_SRC):
        app = read(src / "App.jsx")
        for token in ("挂号表单", "petId", "vetId", "startMin", "type", "提交挂号", "预约号"):
            assert token in app, (str(src), token)
        assert "useState" in app and "useEffect" in app
    r = client.post("/api/appointments", json={"petId": "P-09", "vetId": "V-02",
                                               "date": "2026-12-23", "startMin": 780, "type": "CONSULT"})
    assert r.status_code == 201, r.text
    assert ok_data(r)["id"] == "AP-20261223-013"


def test_fe_02_api_client_paths_and_backend_patch(client):
    for src in (REF_SRC, STARTER_SRC):
        js = read(src / "api.js")
        assert 'const BASE = "/api"' in js
        for token in ("listPets", "listVets", "listAppointments", "createAppointment",
                      "rescheduleAppointment", '"/appointments"', '"/appointments/"',
                      'method: "POST"', 'method: "PATCH"'):
            assert token in js, (str(src), token)
        assert "fetch(" in js and "body.error" in js and "error.code" in js
    r = client.patch("/api/appointments/AP-20261223-005", json={"startMin": 780})
    assert r.status_code == 200, r.text
    assert ok_data(r)["startMin"] == 780


def test_fe_03_scaffold_and_backend_cancel(client):
    for root in (BASE / "03_reference" / "frontend", BASE / "02_starter" / "frontend"):
        html = read(root / "index.html")
        assert "<div id=\"root\"></div>" in html or 'id="root"' in html
        main = read(root / "src" / "main.jsx")
        assert "createRoot" in main and "App" in main
        pkg = read(root / "package.json")
        assert '"react": "^18' in pkg and '"vite": "^5' in pkg and '"dev": "vite"' in pkg
    r = client.post("/api/appointments/AP-20261223-005/cancel", json={"asOf": "2026-12-23T09:00"})
    assert r.status_code == 200, r.text
    assert ok_data(r)["status"] == "cancelled"


def test_fe_04_status_labels_and_backend_dashboard(client):
    for src in (REF_SRC, STARTER_SRC):
        app = read(src / "App.jsx")
        for token in ("booked", "checked-in", "done", "cancelled", "no-show",
                      "CONSULT", "VACCINE", "SURGERY"):
            assert token in app, (str(src), token)
        assert "STATUS_TEXT" in app and "TYPE_TEXT" in app
    r = client.get("/api/dashboard")
    assert r.status_code == 200, r.text
    d = ok_data(r)
    for key in ("date", "appointments", "vetLoad", "revenue", "blacklistPetCount", "noShowCount"):
        assert key in d
    assert d["appointments"]["total"] == 7
