"""Tạo dữ liệu mẫu: phụ huynh demo + 1 trẻ + mã ghép mới. CHẠY LẠI NHIỀU LẦN ĐƯỢC (không tạo trùng tài khoản/hồ sơ).
Dùng:  python server/seed.py            (mỗi lần chạy in ra một mã ghép mới, hiệu lực 10 phút)
Tùy chọn biến môi trường: OGK_SEED_EMAIL, OGK_SEED_PASSWORD (mặc định tài khoản demo trong README)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "common"), os.path.join(ROOT, "server")]
os.environ.setdefault("OGK_DEV", "1")        # TestClient dùng HTTP => cookie không đặt cờ Secure
from fastapi.testclient import TestClient
from ogk_server.app import create_app

EMAIL = os.environ.get("OGK_SEED_EMAIL", "phuhuynh@demo.vn")
PASSWORD = os.environ.get("OGK_SEED_PASSWORD", "MatKhauDemo2026")
c = TestClient(create_app())
r = c.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD, "display_name": "Mẹ Lan"})
print("Tài khoản:", "đã tạo mới" if r.status_code == 201 else "đã có sẵn" if r.status_code == 409 else f"LỖI {r.status_code}: {r.text}")
if r.status_code not in (201, 409):
    sys.exit(1)
r = c.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
if r.status_code != 200:
    sys.exit(f"Đăng nhập thất bại ({r.status_code}). Tài khoản {EMAIL} đã tồn tại với mật khẩu khác? Đặt OGK_SEED_PASSWORD đúng, hoặc xóa server/data/ để làm lại.")
h = {"X-CSRF-Token": r.json()["csrf"]}
kids = c.get("/api/children").json()
kid = next((k for k in kids if k["name"] == "Bé An"), None)
cid = kid["id"] if kid else c.post("/api/children", json={"name": "Bé An", "age_band": "6-11"}, headers=h).json()["id"]
print("Hồ sơ trẻ:", "đã có sẵn" if kid else "đã tạo mới", f"(Bé An, child_id = {cid})")
print(f"Đăng nhập: {EMAIL} / {PASSWORD}")
print("MÃ GHÉP (hết hạn sau 10 phút):", c.post(f"/api/children/{cid}/pairing-code", headers=h).json()["code"])
