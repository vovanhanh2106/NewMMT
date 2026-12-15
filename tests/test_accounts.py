"""Tài khoản trẻ (child-view), nhận diện vai trò, xóa hồ sơ/thiết bị, bộ cài tải về, migration từ CSDL cũ."""
import _path  # noqa
import io, json, os, sqlite3, tempfile, time, unittest, zipfile

from fastapi.testclient import TestClient
from ogk_server.app import Settings, create_app, purge_old

PW = "MatKhau12345"


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.inst = os.path.join(self.d, "inst"); os.makedirs(self.inst)
        self.app = create_app(Settings(data_dir=self.d, db_url=f"sqlite:///{self.d}/t.db", dev=True, installer_dir=self.inst))

    def parent(self, email="a@x.vn"):
        c = TestClient(self.app)
        c.post("/api/auth/register", json={"email": email, "password": PW, "display_name": "Mẹ Lan"})
        r = c.post("/api/auth/login", json={"email": email, "password": PW}); self.assertEqual(r.status_code, 200)
        return c, {"X-CSRF-Token": r.json()["csrf"]}

    def child(self, c, h, name="Bé An"):
        return c.post("/api/children", json={"name": name, "age_band": "6-11"}, headers=h).json()["id"]

    def kid_login(self, username="be.an", pw="BeAn2026Demo"):
        k = TestClient(self.app); r = k.post("/api/auth/login", json={"email": username, "password": pw})
        return k, ({"X-CSRF-Token": r.json()["csrf"]} if r.status_code == 200 else None), r

    def enroll(self, c, h, cid, host="PC-BE-AN"):
        code = c.post(f"/api/children/{cid}/pairing-code", headers=h).json()["code"]
        r = TestClient(self.app).post("/api/enroll", json={"code": code, "fingerprint": "f" * 32, "hostname": host}); self.assertEqual(r.status_code, 200)
        return r.json()


class TestKidAccount(Base):
    def test_roles_are_identified_and_isolated(self):
        a, ha = self.parent(); cid = self.child(a, ha)
        self.assertEqual(a.get("/api/me").json()["role"], "admin")                       # tài khoản đầu tiên = admin
        self.assertEqual(a.put(f"/api/children/{cid}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha).status_code, 200)
        k, hk, r = self.kid_login(); self.assertEqual(r.status_code, 200); self.assertEqual(r.json()["role"], "child")
        me = k.get("/api/me").json(); self.assertEqual((me["role"], me["display_name"], me["child_id"]), ("child", "Bé An", cid))
        self.assertEqual(k.get("/api/kid/me").json()["name"], "Bé An")
        # trẻ KHÔNG gọi được API phụ huynh (leo thang đặc quyền)
        for method, path in (("get", "/api/children"), ("get", f"/api/children/{cid}/policy"), ("get", f"/api/children/{cid}/audit"), ("get", "/api/installer/download")):
            self.assertEqual(getattr(k, method)(path).status_code, 403, path)
        self.assertEqual(k.put(f"/api/children/{cid}/policy", json={}, headers=hk).status_code, 403)
        self.assertEqual(k.request("DELETE", f"/api/children/{cid}", json={"password": PW}, headers=hk).status_code, 403)
        # ngược lại phụ huynh không dùng API của trẻ
        self.assertEqual(a.get("/api/kid/me").status_code, 403)

    def test_kid_sees_only_own_data(self):
        a, ha = self.parent(); c1 = self.child(a, ha, "Bé An"); c2 = self.child(a, ha, "Bé Bình")
        a.put(f"/api/children/{c1}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha)
        self.enroll(a, ha, c2, "PC-BINH")                                                  # máy của trẻ khác
        k, hk, _ = self.kid_login()
        self.assertEqual(k.get("/api/kid/me").json()["devices"], [])                      # không thấy máy của bé Bình
        self.assertEqual(k.post("/api/kid/requests", json={"kind": "more_time", "subject": "30"}, headers=hk).status_code, 409)   # chưa có máy nào của An

    def test_kid_can_request_more_time_and_parent_sees_it(self):
        a, ha = self.parent(); cid = self.child(a, ha); self.enroll(a, ha, cid)
        a.put(f"/api/children/{cid}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha)
        k, hk, _ = self.kid_login()
        self.assertEqual(k.post("/api/kid/requests", json={"kind": "more_time", "subject": "30"}, headers=hk).status_code, 200)
        self.assertEqual(k.post("/api/kid/requests", json={"kind": "unblock", "subject": "khong hop le"}, headers=hk).status_code, 422)
        self.assertEqual(k.post("/api/kid/requests", json={"kind": "more_time", "subject": "30"}).status_code, 403)      # thiếu CSRF
        items = a.get(f"/api/children/{cid}/requests").json()["items"]
        self.assertEqual((items[0]["kind"], items[0]["subject"], items[0]["status"]), ("more_time", "30", "pending"))
        self.assertEqual(k.get("/api/kid/requests").json()["items"][0]["status"], "pending")

    def test_account_validation_lockout_reset_and_delete(self):
        a, ha = self.parent(); cid = self.child(a, ha); url = f"/api/children/{cid}/account"
        self.assertEqual(a.put(url, json={"username": "Be An!", "password": "BeAn2026Demo"}, headers=ha).status_code, 422)
        self.assertEqual(a.put(url, json={"username": "be.an", "password": "123"}, headers=ha).status_code, 422)
        self.assertEqual(a.put(url, json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha).status_code, 200)
        self.assertEqual(a.get(url).json()["username"], "be.an")
        c2 = self.child(a, ha, "Bé Bình")
        self.assertEqual(a.put(f"/api/children/{c2}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha).status_code, 409)
        k, hk, _ = self.kid_login()
        # đặt lại mật khẩu => phiên cũ của trẻ bị đăng xuất
        a.put(url, json={"username": "be.an", "password": "MatKhauMoi99"}, headers=ha)
        self.assertEqual(k.get("/api/kid/me").status_code, 401)
        self.assertEqual(self.kid_login()[2].status_code, 401)                           # mật khẩu cũ
        for _ in range(5): self.kid_login(pw="sai-sai-sai")
        self.assertEqual(self.kid_login(pw="MatKhauMoi99")[2].status_code, 429)           # khóa 15 phút sau 5 lần sai
        a.delete(url, headers=ha); self.assertIsNone(a.get(url).json()["username"])

    def test_other_parent_cannot_manage_account(self):
        a, ha = self.parent(); cid = self.child(a, ha); b, hb = self.parent("b@x.vn")
        self.assertEqual(b.put(f"/api/children/{cid}/account", json={"username": "hack.er", "password": "BeAn2026Demo"}, headers=hb).status_code, 404)
        self.assertEqual(b.request("DELETE", f"/api/children/{cid}", json={"password": PW}, headers=hb).status_code, 404)


class TestDeleteChildAndDevice(Base):
    def test_delete_child_wipes_everything_and_releases_devices(self):
        a, ha = self.parent(); cid = self.child(a, ha); e = self.enroll(a, ha, cid)
        dc = TestClient(self.app); dh = {"Authorization": "Bearer " + e["access_token"]}
        a.put(f"/api/children/{cid}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha)
        dc.post("/api/device/events", json={"batch_id": "b1", "events": [{"ts": int(time.time()), "type": "domain_query", "subject": "vietjack.com", "duration_sec": 0}]}, headers=dh)
        self.assertEqual(a.request("DELETE", f"/api/children/{cid}", json={"password": "sai-mat-khau"}, headers=ha).status_code, 403)
        self.assertEqual(len(a.get("/api/children").json()), 1)
        r = a.request("DELETE", f"/api/children/{cid}", json={"password": PW}, headers=ha); self.assertEqual(r.status_code, 200); self.assertEqual(r.json()["devices_released"], 1)
        self.assertEqual(a.get("/api/children").json(), [])
        self.assertEqual(a.get(f"/api/children/{cid}/policy").status_code, 404)
        self.assertEqual(dc.get("/api/device/policy", headers=dh).status_code, 410)       # máy cũ nhận tín hiệu 'đã bị gỡ'
        self.assertEqual(dc.post("/api/device/refresh", json={"refresh_token": e["refresh_token"]}).status_code, 410)
        self.assertEqual(self.kid_login()[2].status_code, 401)                            # tài khoản của trẻ không còn
        con = sqlite3.connect(os.path.join(self.d, "t.db"))
        for table in ("events", "daily_usage", "child_requests", "policies", "child_accounts"):
            self.assertEqual(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0, table)
        self.assertGreaterEqual(con.execute("SELECT COUNT(*) FROM audit_log WHERE action='child_deleted'").fetchone()[0], 1)   # nhật ký kiểm toán được giữ
        # sau 30 ngày bia mộ bị dọn hẳn
        con.execute("UPDATE children SET deleted_at = ?", (int(time.time()) - 31 * 86400,)); con.commit(); con.close()
        n = purge_old(self.app.state.SF); self.assertEqual(n.get("tombstones"), 1)
        con = sqlite3.connect(os.path.join(self.d, "t.db")); self.assertEqual(con.execute("SELECT COUNT(*) FROM children").fetchone()[0], 0)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM devices").fetchone()[0], 0)

    def test_remove_device_keeps_child_and_signals_410(self):
        a, ha = self.parent(); cid = self.child(a, ha); e1 = self.enroll(a, ha, cid, "PC-1"); e2 = self.enroll(a, ha, cid, "PC-2")
        self.assertEqual(len(a.get("/api/children").json()[0]["devices"]), 2)
        self.assertTrue(a.delete(f"/api/devices/{e1['device_id']}", headers=ha).json()["ok"])
        devs = a.get("/api/children").json()[0]["devices"]; self.assertEqual([d["hostname"] for d in devs], ["PC-2"])
        dc = TestClient(self.app)
        self.assertEqual(dc.get("/api/device/policy", headers={"Authorization": "Bearer " + e1["access_token"]}).status_code, 410)
        self.assertEqual(dc.get("/api/device/policy", headers={"Authorization": "Bearer " + e2["access_token"]}).status_code, 200)


class TestInstallerDownload(Base):
    def test_requires_parent_login(self):
        self.assertEqual(TestClient(self.app).get("/api/installer/download").status_code, 401)

    def test_source_mode_zip_has_config_and_bat(self):
        a, ha = self.parent()
        info = a.get("/api/installer/info").json(); self.assertEqual((info["mode"], info["exe_ready"]), ("source", False))
        r = a.get("/api/installer/download"); self.assertEqual(r.status_code, 200); self.assertEqual(r.headers["content-type"], "application/zip")
        z = zipfile.ZipFile(io.BytesIO(r.content)); names = z.namelist()
        cfg = json.loads(z.read("OpenGuardKids-Setup/ogk-server.json")); self.assertEqual(cfg["server_url"], "http://testserver"); self.assertEqual(cfg["pin"], "")
        self.assertIn("OpenGuardKids-Setup/CAI_DAT.bat", names); self.assertIn("OpenGuardKids-Setup/agent/install_windows.ps1", names)
        self.assertIn("OpenGuardKids-Setup/common/ogk_common/data/classification.csv", names)
        self.assertFalse([n for n in names if "/tests/" in n or "__pycache__" in n or "secrets" in n])
        self.assertIn("-Server http://testserver", z.read("OpenGuardKids-Setup/CAI_DAT.bat").decode())

    def test_exe_mode_appends_config_next_to_exe_without_touching_prebuilt(self):
        with zipfile.ZipFile(os.path.join(self.inst, "OGKSetup-win64.zip"), "w") as z:
            z.writestr("OGKSetup/OGKSetup.exe", b"MZ-fake"); z.writestr("OGKSetup/_internal/base_library.zip", b"x")
        a, ha = self.parent(); self.assertEqual(a.get("/api/installer/info").json()["mode"], "exe")
        z = zipfile.ZipFile(io.BytesIO(a.get("/api/installer/download").content))
        self.assertEqual(z.read("OGKSetup/OGKSetup.exe"), b"MZ-fake")
        self.assertEqual(json.loads(z.read("OGKSetup/ogk-server.json"))["server_url"], "http://testserver")
        self.assertEqual(len(zipfile.ZipFile(os.path.join(self.inst, "OGKSetup-win64.zip")).namelist()), 2)

    def test_pin_and_public_url_come_from_settings_and_are_validated(self):
        app = create_app(Settings(data_dir=self.d, db_url=f"sqlite:///{self.d}/t2.db", dev=True, installer_dir=self.inst, public_url="https://abc-8000.app.github.dev", pin="a" * 64))
        c = TestClient(app); c.post("/api/auth/register", json={"email": "p@x.vn", "password": PW, "display_name": "P"})
        c.post("/api/auth/login", json={"email": "p@x.vn", "password": PW})
        cfg = json.loads(zipfile.ZipFile(io.BytesIO(c.get("/api/installer/download").content)).read("OpenGuardKids-Setup/ogk-server.json"))
        self.assertEqual((cfg["server_url"], cfg["pin"]), ("https://abc-8000.app.github.dev", "a" * 64))
        bad = create_app(Settings(data_dir=self.d, db_url=f"sqlite:///{self.d}/t3.db", dev=True, installer_dir=self.inst, public_url='https://x"&calc'))
        c = TestClient(bad); c.post("/api/auth/register", json={"email": "q@x.vn", "password": PW, "display_name": "Q"}); c.post("/api/auth/login", json={"email": "q@x.vn", "password": PW})
        self.assertEqual(c.get("/api/installer/download").status_code, 422)               # chống chèn lệnh vào CAI_DAT.bat


class TestPairingCodeExpiry(Base):
    def test_pairing_code_response_has_deadline_and_expired_code_is_refused(self):
        a, ha = self.parent(); cid = self.child(a, ha)
        r = a.post(f"/api/children/{cid}/pairing-code", headers=ha).json()
        self.assertEqual(r["expires_in"], 600); self.assertAlmostEqual(r["expires_at"], time.time() + 600, delta=5)
        import sqlite3                                                                       # ép mã hết hạn rồi thử ghép
        con = sqlite3.connect(os.path.join(self.d, "t.db")); con.execute("UPDATE pairing_codes SET expires_at = ?", (int(time.time()) - 1,)); con.commit(); con.close()
        self.assertGreaterEqual(TestClient(self.app).post("/api/enroll", json={"code": r["code"], "fingerprint": "f" * 32, "hostname": "PC"}).status_code, 400)


class TestScriptsAreConsoleSafe(unittest.TestCase):
    def test_console_scripts_are_pure_ascii(self):
        """Console Windows (cmd, font raster) hiển thị tiếng Việt có dấu bị vỡ: các script chạy trong console phải thuần ASCII."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in ("agent/install_windows.ps1", "agent/uninstall_windows.ps1", "scripts/run_server.bat", "scripts/setup.bat", "scripts/run_tests.bat", "scripts/fetch_installer.bat", "scripts/run_server_lan.bat", "scripts/mo_cong_8000.bat", "scripts/dong_cong_8000.bat", "scripts/agent_dev.bat", "tools/dns_query.py", "scripts/go_sach_may.bat"):
            text = open(os.path.join(root, rel), encoding="utf-8-sig").read()
            bad = sorted({c for c in text if ord(c) > 127})
            self.assertEqual(bad, [], f"{rel} có ký tự không phải ASCII: {bad[:5]}")
        from pathlib import Path
        from ogk_server.installer_pack import CLEANUP_BAT, build_zip
        self.assertEqual(open(os.path.join(root, "scripts", "go_sach_may.bat"), encoding="utf-8", newline="").read().replace("\r\n", "\n"), CLEANUP_BAT)   # bản trong repo = bản trong zip
        data, _ = build_zip(Path(self.__class__.__module__), Path(root), "http://x:8000", "")
        self.assertTrue(all(ord(c) < 128 for c in zipfile.ZipFile(io.BytesIO(data)).read("OpenGuardKids-Setup/CAI_DAT.bat").decode()))


class TestResetPassword(Base):
    def test_parent_reset_clears_lockout_sessions_and_2fa(self):
        import reset_password as R
        from sqlalchemy.orm import sessionmaker
        from ogk_server import security as S
        a, ha = self.parent()
        sec = a.post("/api/auth/totp/setup", json={}, headers=ha).json()["secret"]
        a.post("/api/auth/totp/enable", json={"code": S.totp_code(sec)}, headers=ha)
        for _ in range(5): TestClient(self.app).post("/api/auth/login", json={"email": "a@x.vn", "password": "sai-sai-sai-1", "totp": "000000"})
        self.assertEqual(TestClient(self.app).post("/api/auth/login", json={"email": "a@x.vn", "password": PW}).status_code, 429)      # đang bị khóa
        with self.app.state.SF() as db:
            with self.assertRaises(R.ResetError): R.reset(db, "ngan", email="a@x.vn")                                                     # mật khẩu yếu
            with self.assertRaises(R.ResetError): R.reset(db, "MatKhauMoi12345", email="khong-co@x.vn")
            self.assertIn("tắt xác thực 2 lớp", R.reset(db, "MatKhauMoi12345", email="a@x.vn", disable_2fa=True))
        self.assertEqual(a.get("/api/me").status_code, 401)                                                                              # phiên cũ bị xóa
        self.assertEqual(TestClient(self.app).post("/api/auth/login", json={"email": "a@x.vn", "password": "MatKhauMoi12345"}).status_code, 200)

    def test_kid_reset(self):
        import reset_password as R
        from sqlalchemy.orm import sessionmaker
        a, ha = self.parent(); cid = self.child(a, ha)
        a.put(f"/api/children/{cid}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha)
        with self.app.state.SF() as db:
            with self.assertRaises(R.ResetError): R.reset(db, "12345678", kid="be.an")
            R.reset(db, "BeAnMoi2027", kid="be.an")
        self.assertEqual(self.kid_login(pw="BeAn2026Demo")[2].status_code, 401)
        self.assertEqual(self.kid_login(pw="BeAnMoi2027")[2].status_code, 200)


class TestClassificationApi(Base):
    def test_list_is_for_parents_only_and_covers_all_groups(self):
        self.assertEqual(TestClient(self.app).get("/api/classification").status_code, 401)
        a, ha = self.parent(); r = a.get("/api/classification"); self.assertEqual(r.status_code, 200); body = r.json()
        self.assertEqual(set(body["categories"]), {"education", "entertainment", "social", "games", "inappropriate", "unclassified"})
        self.assertGreaterEqual(body["total"], 200); self.assertIn("facebook.com", body["categories"]["social"]); self.assertIn("vietjack.com", body["categories"]["education"])
        cid = self.child(a, ha); a.put(f"/api/children/{cid}/account", json={"username": "be.an", "password": "BeAn2026Demo"}, headers=ha)
        k, hk, _ = self.kid_login(); self.assertEqual(k.get("/api/classification").status_code, 403)                                  # trẻ không xem/chỉnh được

    def test_overrides_roundtrip_through_policy_and_invalid_is_rejected(self):
        a, ha = self.parent(); cid = self.child(a, ha)
        pol = a.get(f"/api/children/{cid}/policy").json(); pol["category_overrides"] = {"zing.vn": "games", "facebook.com": "education"}
        self.assertEqual(a.put(f"/api/children/{cid}/policy", json=pol, headers=ha).status_code, 200)
        self.assertEqual(a.get(f"/api/children/{cid}/policy").json()["category_overrides"], {"zing.vn": "games", "facebook.com": "education"})
        pol["category_overrides"] = {"zing.vn": "khong-co"}; self.assertGreaterEqual(a.put(f"/api/children/{cid}/policy", json=pol, headers=ha).status_code, 400)


class TestPages(Base):
    def test_pages_and_static_assets_are_served(self):
        c = TestClient(self.app)
        login = c.get("/login"); self.assertEqual(login.status_code, 200); self.assertIn("Email hoặc tên đăng nhập", login.text)
        kid = c.get("/kid"); self.assertEqual(kid.status_code, 200); self.assertIn("/static/kid.js", kid.text); self.assertNotIn("<script>", kid.text)   # CSP: không script nội tuyến
        for f in ("kid.js", "app.js", "child.js", "index.js", "login.js", "app.css"): self.assertEqual(c.get(f"/static/{f}").status_code, 200, f)
        self.assertIn("default-src 'self'", c.get("/kid").headers["content-security-policy"])


class TestMigrationFromOldSchema(unittest.TestCase):
    def test_adds_deleted_at_to_existing_children_table(self):
        from sqlalchemy import inspect
        from ogk_server.db import make_engine
        from ogk_server.migrations import migrate
        d = tempfile.mkdtemp(); con = sqlite3.connect(f"{d}/old.db")
        con.execute("CREATE TABLE children (id INTEGER PRIMARY KEY, parent_id INTEGER, name_enc VARCHAR(300), age_band VARCHAR(10), created_at BIGINT)")
        con.execute("INSERT INTO children VALUES (1, 1, 'x', '6-11', 0)"); con.commit(); con.close()
        eng = make_engine(f"sqlite:///{d}/old.db"); migrate(eng)
        self.assertIn("deleted_at", {c["name"] for c in inspect(eng).get_columns("children")})
        self.assertIn("child_accounts", inspect(eng).get_table_names())
        self.assertEqual(sqlite3.connect(f"{d}/old.db").execute("SELECT COUNT(*) FROM children").fetchone()[0], 1)   # dữ liệu cũ còn nguyên


if __name__ == "__main__":
    unittest.main()
