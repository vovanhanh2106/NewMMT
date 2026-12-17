"""OGK-Server (FastAPI). Chạy: uvicorn ogk_server.app:app --ssl-keyfile data/server.key --ssl-certfile data/server.crt"""
import asyncio, base64, json, os, re, time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, Response as RawResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, func

from ogk_common.classify import category_of, load_classification
from ogk_common.events import validate_event
from ogk_common.policy import default_policy, sign_envelope, validate_policy
from . import security as S
from .db import (AuditLog, Base, Child, ChildAccount, ChildRequest, ChildSession, Command, DailyUsage, Device, Event, IngestBatch, PairingCode,
                 Parent, PolicyRec, RefreshToken, SessionRec, make_engine, make_session_factory, now)
from .installer_pack import build_zip, installer_info
from .migrations import migrate
from .reports import build_report

RETENTION_DAYS = 90
TOMBSTONE_DAYS = 30            # sau khi xóa hồ sơ, giữ 30 ngày một 'bia mộ' rỗng để máy cũ biết mình đã bị gỡ
SESSION_TTL = 12 * 3600
ACCESS_TTL = 15 * 60
REFRESH_TTL = 90 * 86400
DOMAIN_RE = re.compile(r"^(?=.{3,253}$)([a-z0-9-]{1,63}\.)+[a-z0-9-]{2,63}$")
BASE_DIR = Path(__file__).resolve().parents[2]
USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,29}$")


class Settings:
    def __init__(self, **kw):
        self.data_dir = kw.get("data_dir") or os.environ.get("OGK_DATA_DIR", str(BASE_DIR / "server" / "data"))
        self.db_url = kw.get("db_url") or os.environ.get("OGK_DB_URL", f"sqlite:///{self.data_dir}/ogk.db")
        self.dev = kw.get("dev", os.environ.get("OGK_DEV") == "1")                      # dev: cho phép HTTP, cookie không Secure
        self.allow_registration = kw.get("allow_registration", os.environ.get("OGK_ALLOW_REGISTRATION", "1") == "1")
        self.dashboard_dir = kw.get("dashboard_dir") or str(BASE_DIR / "dashboard")
        # Địa chỉ công khai của máy chủ (để nhúng vào bộ cài). Bỏ trống = suy ra từ yêu cầu của trình duyệt phụ huynh.
        self.public_url = (kw.get("public_url") or os.environ.get("OGK_PUBLIC_URL", "")).rstrip("/")
        self.pin = kw.get("pin", os.environ.get("OGK_PIN", ""))          # SHA-256 chứng chỉ tự ký (nếu máy chủ tự chạy TLS)
        self.installer_dir = Path(kw.get("installer_dir") or os.environ.get("OGK_INSTALLER_DIR", str(BASE_DIR / "installer" / "dist")))
        self.repo_root = Path(kw.get("repo_root") or BASE_DIR)


class Manager:
    """Các kết nối WebSocket của agent (lệnh khẩn < 5 s)."""
    def __init__(self): self.conns: dict[int, WebSocket] = {}
    async def send(self, device_id: int, msg: dict) -> bool:
        ws = self.conns.get(device_id)
        if not ws: return False
        try: await ws.send_json(msg); return True
        except Exception: self.conns.pop(device_id, None); return False


# ---------------- tiện ích ----------------
def purge_old(SF, retention_days: int = RETENTION_DAYS) -> dict:
    """Tác vụ tự động xóa dữ liệu quá hạn lưu trữ (F3)."""
    t = now(); cutoff = t - retention_days * 86400
    day_cut = time.strftime("%Y-%m-%d", time.localtime(cutoff))
    with SF() as db:
        n = {"events": db.execute(delete(Event).where(Event.ts < cutoff)).rowcount,
             "usage": db.execute(delete(DailyUsage).where(DailyUsage.day < day_cut)).rowcount,
             "requests": db.execute(delete(ChildRequest).where(ChildRequest.created_at < cutoff)).rowcount,
             "batches": db.execute(delete(IngestBatch).where(IngestBatch.received_at < t - 7 * 86400)).rowcount}
        db.execute(delete(SessionRec).where(SessionRec.expires_at < t))
        db.execute(delete(PairingCode).where(PairingCode.expires_at < t - 86400))
        db.execute(delete(RefreshToken).where(RefreshToken.expires_at < t))
        db.execute(delete(ChildSession).where(ChildSession.expires_at < t))
        for c in db.scalars(select(Child).where(Child.deleted_at.is_not(None), Child.deleted_at < t - TOMBSTONE_DAYS * 86400)).all():
            for d in c.devices:
                db.execute(delete(RefreshToken).where(RefreshToken.device_id == d.id))
            db.delete(c); n["tombstones"] = n.get("tombstones", 0) + 1       # cascade xóa luôn các thiết bị đã thu hồi
        db.commit()
    return n


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    os.makedirs(cfg.data_dir, exist_ok=True)
    engine = make_engine(cfg.db_url); migrate(engine)      # migration có phiên bản (ogk_server/migrations.py)
    SF = make_session_factory(engine)
    secret = S.load_or_create_key("OGK_SECRET", os.path.join(cfg.data_dir, ".secret"))
    cipher = S.FieldCipher(S.load_or_create_key("OGK_DATA_KEY", os.path.join(cfg.data_dir, ".datakey")))
    limiter, manager = S.RateLimiter(), Manager()
    class_table = load_classification()

    @asynccontextmanager
    async def lifespan(app):
        async def janitor():
            while True:
                try: await asyncio.to_thread(purge_old, SF)
                except Exception: pass
                await asyncio.sleep(3600)
        task = asyncio.create_task(janitor())
        yield
        task.cancel()

    app = FastAPI(title="OpenGuard Kids Server", version="1.4.0", lifespan=lifespan, docs_url="/api/docs" if cfg.dev else None, redoc_url=None, openapi_url="/api/openapi.json" if cfg.dev else None)
    app.state.SF, app.state.cipher, app.state.manager, app.state.cfg = SF, cipher, manager, cfg
    templates = Jinja2Templates(directory=os.path.join(cfg.dashboard_dir, "templates"))
    app.mount("/static", StaticFiles(directory=os.path.join(cfg.dashboard_dir, "static")), name="static")

    @app.middleware("http")
    async def sec_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"; resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"
        if request.url.path.startswith("/api"): resp.headers["Cache-Control"] = "no-store"
        return resp

    # ---------------- phụ thuộc ----------------
    def get_db():
        db = SF()
        try: yield db
        finally: db.close()

    def ip_of(request: Request) -> str: return request.client.host if request.client else "?"

    def audit(db, child_id, actor, ip, action, summary="", old=None, new=None):
        db.add(AuditLog(child_id=child_id, actor=actor, ip=ip, action=action, summary=summary[:300],
                        old_value=json.dumps(old, ensure_ascii=False) if old is not None else None,
                        new_value=json.dumps(new, ensure_ascii=False) if new is not None else None))

    def session_any(request: Request, db=Depends(get_db)):
        """Trả về (vai trò, bản ghi phiên). Cùng một cookie cho phụ huynh và trẻ; hai bảng phiên tách biệt để trẻ KHÔNG BAO GIỜ
        dùng được phiên của mình gọi API của phụ huynh."""
        tok = request.cookies.get("ogk_session")
        if not tok: raise HTTPException(401, "Chưa đăng nhập")
        h = S.sha256_hex(tok)
        kind, rec = "parent", db.get(SessionRec, h)
        if not rec: kind, rec = "child", db.get(ChildSession, h)
        if not rec or rec.expires_at < now(): raise HTTPException(401, "Phiên hết hạn")
        if request.method not in ("GET", "HEAD", "OPTIONS"):           # CSRF cho mọi thao tác ghi
            if not S.hmac.compare_digest(request.headers.get("X-CSRF-Token", ""), rec.csrf):
                raise HTTPException(403, "CSRF token không hợp lệ")
        return kind, rec

    def current_session(kr=Depends(session_any)):
        if kr[0] != "parent": raise HTTPException(403, "Chức năng này dành cho phụ huynh")
        return kr[1]

    def current_kid(kr=Depends(session_any), db=Depends(get_db)) -> ChildAccount:
        if kr[0] != "child": raise HTTPException(403, "Chức năng này dành cho tài khoản của trẻ")
        a = db.get(ChildAccount, kr[1].account_id)
        c = db.get(Child, a.child_id) if a else None
        if not a or not c or c.deleted_at: raise HTTPException(401, "Tài khoản không còn tồn tại")
        return a

    def current_parent(rec=Depends(current_session), db=Depends(get_db)) -> Parent:
        p = db.get(Parent, rec.parent_id)
        if not p: raise HTTPException(401, "Tài khoản không tồn tại")
        return p

    def own_child(db, parent: Parent, child_id: int) -> Child:
        """Kiểm tra quyền sở hữu Ở TẦNG TRUY VẤN (chống IDOR). admin được xem mọi trẻ."""
        q = select(Child).where(Child.id == child_id, Child.deleted_at.is_(None))
        if parent.role != "admin": q = q.where(Child.parent_id == parent.id)
        c = db.scalars(q).first()
        if not c: raise HTTPException(404, "Không tìm thấy")
        return c

    def own_device(db, parent: Parent, device_id: int) -> Device:
        q = select(Device).join(Child, Device.child_id == Child.id).where(Device.id == device_id, Child.deleted_at.is_(None))
        if parent.role != "admin": q = q.where(Child.parent_id == parent.id)
        d = db.scalars(q).first()
        if not d: raise HTTPException(404, "Không tìm thấy")
        return d

    def current_device(request: Request, db=Depends(get_db)) -> Device:
        h = request.headers.get("Authorization", "")
        p = S.verify_token(secret, h[7:]) if h.startswith("Bearer ") else None
        if not p or p.get("k") != "a": raise HTTPException(401, "Token không hợp lệ")
        d = db.get(Device, p["d"])
        if not d or d.revoked: raise HTTPException(410, "device_revoked")      # 410 = tín hiệu riêng để agent tự nhả (gỡ khỏi quản lý)
        return d

    def latest_policy(db, child_id: int) -> tuple[int, dict]:
        r = db.scalars(select(PolicyRec).where(PolicyRec.child_id == child_id).order_by(PolicyRec.version.desc())).first()
        if not r:
            child = db.get(Child, child_id)
            pol = default_policy(child_id, child.age_band if child else "6-11")
            db.add(PolicyRec(child_id=child_id, version=1, body=json.dumps(pol, ensure_ascii=False))); db.commit()
            return 1, pol
        return r.version, json.loads(r.body)

    async def save_policy(db, child: Child, new_body: dict, actor: str, ip: str, action: str, summary: str) -> int:
        ver, old = latest_policy(db, child.id)
        body = {**new_body, "version": ver + 1, "child_id": child.id}
        errs = validate_policy(body)
        if errs: raise HTTPException(422, errs)
        db.add(PolicyRec(child_id=child.id, version=ver + 1, body=json.dumps(body, ensure_ascii=False)))
        audit(db, child.id, actor, ip, action, summary, old, body)
        db.commit()
        for d in child.devices:
            await manager.send(d.id, {"type": "policy_changed", "version": ver + 1})
        return ver + 1

    def issue_tokens(db, dev: Device) -> dict:
        refresh = S.random_token()
        db.add(RefreshToken(device_id=dev.id, token_hash=S.sha256_hex(refresh), expires_at=now() + REFRESH_TTL))
        return {"access_token": S.make_token(secret, {"d": dev.id, "k": "a"}, ACCESS_TTL), "refresh_token": refresh}

    def rate(request: Request, name: str, limit: int, window: int):
        if not limiter.allow(f"{name}:{ip_of(request)}", limit, window): raise HTTPException(429, "Quá nhiều yêu cầu, thử lại sau")

    # ---------------- xác thực phụ huynh ----------------
    class RegisterIn(BaseModel):
        email: str = Field(max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        password: str = Field(max_length=200)
        display_name: str = Field(min_length=1, max_length=100)

    class LoginIn(BaseModel):
        email: str = Field(max_length=200)
        password: str = Field(max_length=200)
        totp: str | None = None

    @app.post("/api/auth/register", status_code=201)
    async def register(body: RegisterIn, request: Request, db=Depends(get_db)):
        if not cfg.allow_registration: raise HTTPException(403, "Đăng ký đang đóng")
        rate(request, "register", 5, 3600)
        errs = S.password_problems(body.password)
        if errs: raise HTTPException(422, errs)
        email = body.email.strip().lower()
        if db.scalars(select(Parent).where(Parent.email == email)).first(): raise HTTPException(409, "Email đã được dùng")
        first = db.scalar(select(func.count()).select_from(Parent)) == 0
        p = Parent(email=email, display_name=body.display_name.strip(), pw_hash=S.hash_password(body.password), role="admin" if first else "parent")
        db.add(p); audit(db, None, f"parent:{email}", ip_of(request), "register"); db.commit()
        return {"id": p.id}

    def kid_password_problems(pw: str, username: str) -> list[str]:
        errs = []
        if len(pw) < 8: errs.append("Mật khẩu của con tối thiểu 8 ký tự")
        if not (any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw)): errs.append("Cần có cả chữ và số")
        if pw.lower() == username.lower(): errs.append("Mật khẩu không được trùng tên đăng nhập")
        return errs

    async def login_kid(body: "LoginIn", request: Request, response: Response, db):
        a = db.scalars(select(ChildAccount).where(ChildAccount.username == body.email.strip().lower())).first()
        if a and a.locked_until > now():
            raise HTTPException(429, f"Tài khoản bị khóa tạm thời, thử lại sau {max(1, (a.locked_until - now()) // 60)} phút")
        ok = S.verify_password(body.password, a.pw_hash if a else S.DUMMY_HASH) and a is not None
        child = db.get(Child, a.child_id) if a else None
        if ok and (not child or child.deleted_at): ok = False
        if not ok:
            if a:
                a.failed_count += 1
                if a.failed_count >= 5: a.locked_until, a.failed_count = now() + 900, 0
                audit(db, a.child_id, f"child:{a.username}", ip_of(request), "login_failed"); db.commit()
            raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")
        a.failed_count = 0
        tok, csrf = S.random_token(), S.random_token(16)
        db.add(ChildSession(token_hash=S.sha256_hex(tok), account_id=a.id, csrf=csrf, expires_at=now() + SESSION_TTL))
        audit(db, a.child_id, f"child:{a.username}", ip_of(request), "child_login"); db.commit()
        response.set_cookie("ogk_session", tok, max_age=SESSION_TTL, httponly=True, secure=not cfg.dev, samesite="lax", path="/")
        return {"csrf": csrf, "display_name": cipher.decrypt_str(child.name_enc), "role": "child"}

    @app.post("/api/auth/login")
    async def login(body: LoginIn, request: Request, response: Response, db=Depends(get_db)):
        rate(request, "login", 20, 600)
        if "@" not in body.email:                    # không có '@' => tên đăng nhập của trẻ
            return await login_kid(body, request, response, db)
        p = db.scalars(select(Parent).where(Parent.email == body.email.strip().lower())).first()
        if p and p.locked_until > now():
            raise HTTPException(429, f"Tài khoản bị khóa tạm thời, thử lại sau {max(1, (p.locked_until - now()) // 60)} phút")
        ok = S.verify_password(body.password, p.pw_hash if p else S.DUMMY_HASH) and p is not None
        if ok and p.totp_enabled:
            ok = bool(body.totp) and S.totp_verify(cipher.decrypt_str(p.totp_secret_enc), body.totp)
        if not ok:
            if p:
                p.failed_count += 1
                if p.failed_count >= 5: p.locked_until, p.failed_count = now() + 900, 0       # khóa 15 phút sau 5 lần sai
                audit(db, None, f"parent:{p.email}", ip_of(request), "login_failed"); db.commit()
            raise HTTPException(401, "Email, mật khẩu hoặc mã 2FA không đúng")
        p.failed_count = 0
        tok, csrf = S.random_token(), S.random_token(16)
        db.add(SessionRec(token_hash=S.sha256_hex(tok), parent_id=p.id, csrf=csrf, expires_at=now() + SESSION_TTL))
        audit(db, None, f"parent:{p.email}", ip_of(request), "login"); db.commit()
        response.set_cookie("ogk_session", tok, max_age=SESSION_TTL, httponly=True, secure=not cfg.dev, samesite="lax", path="/")
        return {"csrf": csrf, "display_name": p.display_name, "role": p.role}

    @app.post("/api/auth/logout")
    async def logout(response: Response, kr=Depends(session_any), db=Depends(get_db)):
        db.delete(kr[1]); db.commit()                                                              # hủy phiên phía máy chủ
        response.delete_cookie("ogk_session", path="/")
        return {"ok": True}

    @app.get("/api/me")
    async def me(kr=Depends(session_any), db=Depends(get_db)):
        """Nhận diện người đang đăng nhập: role = parent | admin | child (giao diện dựa vào đây để chuyển trang)."""
        kind, rec = kr
        if kind == "child":
            a = db.get(ChildAccount, rec.account_id); c = db.get(Child, a.child_id) if a else None
            if not a or not c or c.deleted_at: raise HTTPException(401, "Tài khoản không còn tồn tại")
            return {"id": a.id, "role": "child", "display_name": cipher.decrypt_str(c.name_enc), "username": a.username, "child_id": c.id, "csrf": rec.csrf, "totp_enabled": False}
        p = db.get(Parent, rec.parent_id)
        if not p: raise HTTPException(401, "Tài khoản không tồn tại")
        return {"id": p.id, "email": p.email, "display_name": p.display_name, "role": p.role, "csrf": rec.csrf, "totp_enabled": p.totp_enabled}

    @app.post("/api/auth/totp/setup")
    async def totp_setup(body: dict = Body(default={}), p=Depends(current_parent), db=Depends(get_db)):
        if p.totp_enabled and not S.totp_verify(cipher.decrypt_str(p.totp_secret_enc), str(body.get("code", ""))):
            raise HTTPException(403, "Đang bật 2FA: cần nhập mã hiện tại để đổi khóa")      # kẻ chiếm phiên không thể vô hiệu hóa 2FA
        sec = S.totp_new_secret(); p.totp_secret_enc, p.totp_enabled = cipher.encrypt(sec), False; db.commit()
        return {"secret": sec, "uri": f"otpauth://totp/OpenGuardKids:{p.email}?secret={sec}&issuer=OpenGuardKids"}

    @app.post("/api/auth/totp/enable")
    async def totp_enable(body: dict = Body(...), p=Depends(current_parent), db=Depends(get_db)):
        if not p.totp_secret_enc or not S.totp_verify(cipher.decrypt_str(p.totp_secret_enc), str(body.get("code", ""))): raise HTTPException(400, "Mã không đúng")
        p.totp_enabled = True; db.commit(); return {"ok": True}

    # ---------------- trẻ, thiết bị, ghép đôi ----------------
    class ChildIn(BaseModel):
        name: str = Field(min_length=1, max_length=50)
        age_band: str = Field(default="6-11", pattern=r"^(6-11|12-14|15-17)$")

    @app.get("/api/children")
    async def list_children(p=Depends(current_parent), db=Depends(get_db)):
        q = select(Child).where(Child.deleted_at.is_(None)) if p.role == "admin" else select(Child).where(Child.parent_id == p.id, Child.deleted_at.is_(None))
        out = []
        for c in db.scalars(q.order_by(Child.id)).all():
            out.append({"id": c.id, "name": cipher.decrypt_str(c.name_enc), "age_band": c.age_band,
                        "has_account": db.scalar(select(func.count()).select_from(ChildAccount).where(ChildAccount.child_id == c.id)) > 0,
                        "devices": [{"id": d.id, "hostname": d.hostname, "last_seen": d.last_seen, "state": d.state, "revoked": d.revoked} for d in c.devices if not d.revoked],
                        "pending_requests": db.scalar(select(func.count()).where(ChildRequest.child_id == c.id, ChildRequest.status == "pending")) or 0})
        return out

    @app.post("/api/children", status_code=201)
    async def create_child(body: ChildIn, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        c = Child(parent_id=p.id, name_enc=cipher.encrypt(body.name.strip()), age_band=body.age_band)
        db.add(c); db.flush()
        pol = default_policy(c.id, c.age_band, set_by=f"{p.display_name} (mặc định theo độ tuổi {c.age_band})")
        db.add(PolicyRec(child_id=c.id, version=1, body=json.dumps(pol, ensure_ascii=False)))
        audit(db, c.id, f"parent:{p.email}", ip_of(request), "child_created", f"Tạo hồ sơ cho trẻ, độ tuổi {c.age_band}", None, pol); db.commit()
        return {"id": c.id}

    @app.post("/api/children/{child_id}/pairing-code")
    async def pairing(child_id: int, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id); code = S.pairing_code()
        exp = now() + 600
        db.add(PairingCode(child_id=c.id, code_hash=S.sha256_hex(code), expires_at=exp))
        audit(db, c.id, f"parent:{p.email}", ip_of(request), "pairing_code_created"); db.commit()
        return {"code": code, "expires_in": 600, "expires_at": exp}

    @app.delete("/api/devices/{device_id}")
    async def revoke_device(device_id: int, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        d = own_device(db, p, device_id); d.revoked = True
        db.execute(delete(Command).where(Command.device_id == d.id))
        audit(db, d.child_id, f"parent:{p.email}", ip_of(request), "device_revoked", d.hostname); db.commit()
        # Máy đang trực tuyến: báo ngay để nó tự nhả (khôi phục DNS/firewall, dừng cưỡng chế). Máy ngoại tuyến sẽ nhận 410 ở lần liên lạc sau.
        released = await manager.send(d.id, {"type": "released"})
        return {"ok": True, "agent_notified": released}

    @app.delete("/api/children/{child_id}/data")
    async def delete_child_data(child_id: int, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        """'Xóa toàn bộ dữ liệu của con tôi': server + yêu cầu agent xóa bộ đệm."""
        c = own_child(db, p, child_id); dev_ids = [d.id for d in c.devices]
        for model in (Event, DailyUsage, ChildRequest):
            db.execute(delete(model).where(model.child_id == c.id))
        if dev_ids: db.execute(delete(IngestBatch).where(IngestBatch.device_id.in_(dev_ids)))
        cmds = [Command(device_id=i, kind="purge_data") for i in dev_ids]; db.add_all(cmds)
        audit(db, c.id, f"parent:{p.email}", ip_of(request), "data_deleted", "Xóa toàn bộ dữ liệu sử dụng"); db.commit()
        for cm in cmds: await manager.send(cm.device_id, {"type": "command", "id": cm.id, "kind": "purge_data"})
        return {"ok": True, "devices_notified": len(dev_ids)}

    class DeleteChildIn(BaseModel):
        password: str = Field(max_length=200)

    @app.delete("/api/children/{child_id}")
    async def delete_child(child_id: int, body: DeleteChildIn, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        """Xóa hồ sơ trẻ: cần nhập lại mật khẩu (thao tác không hoàn tác). Xóa MỌI dữ liệu và tên; các máy đã ghép bị thu hồi để tự nhả."""
        rate(request, "delchild", 10, 600)
        if p.locked_until > now() or not S.verify_password(body.password, p.pw_hash):
            p.failed_count += 1
            if p.failed_count >= 5: p.locked_until, p.failed_count = now() + 900, 0
            db.commit(); raise HTTPException(403, "Mật khẩu không đúng")
        c = own_child(db, p, child_id); dev_ids = [d.id for d in c.devices]
        for model in (Event, DailyUsage, ChildRequest, PairingCode, PolicyRec):
            db.execute(delete(model).where(model.child_id == c.id))
        if dev_ids:
            db.execute(delete(IngestBatch).where(IngestBatch.device_id.in_(dev_ids)))
            db.execute(delete(Command).where(Command.device_id.in_(dev_ids)))
        acc = db.scalars(select(ChildAccount).where(ChildAccount.child_id == c.id)).first()
        if acc:
            db.execute(delete(ChildSession).where(ChildSession.account_id == acc.id)); db.delete(acc)
        for d in c.devices: d.revoked = True                        # bia mộ: refresh token giữ lại để trả 410
        c.name_enc, c.deleted_at = cipher.encrypt("(đã xóa)"), now()
        audit(db, c.id, f"parent:{p.email}", ip_of(request), "child_deleted", "Xóa hồ sơ trẻ và toàn bộ dữ liệu"); db.commit()
        notified = 0
        for i in dev_ids: notified += 1 if await manager.send(i, {"type": "released"}) else 0
        return {"ok": True, "devices_released": len(dev_ids), "agents_notified_now": notified}

    class KidAccountIn(BaseModel):
        username: str = Field(min_length=3, max_length=30)
        password: str = Field(max_length=200)

    @app.get("/api/children/{child_id}/account")
    async def get_kid_account(child_id: int, p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id)
        a = db.scalars(select(ChildAccount).where(ChildAccount.child_id == c.id)).first()
        return {"username": a.username if a else None}

    @app.put("/api/children/{child_id}/account")
    async def put_kid_account(child_id: int, body: KidAccountIn, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        """Tạo hoặc đặt lại tài khoản đăng nhập của trẻ (chỉ xem phần của chính trẻ + gửi yêu cầu)."""
        c = own_child(db, p, child_id); u = body.username.strip().lower()
        if not USERNAME_RE.match(u): raise HTTPException(422, "Tên đăng nhập: 3–30 ký tự gồm chữ thường, số, dấu . _ -")
        errs = kid_password_problems(body.password, u)
        if errs: raise HTTPException(422, errs)
        clash = db.scalars(select(ChildAccount).where(ChildAccount.username == u)).first()
        a = db.scalars(select(ChildAccount).where(ChildAccount.child_id == c.id)).first()
        if clash and (not a or clash.id != a.id): raise HTTPException(409, "Tên đăng nhập đã có người dùng")
        if a:
            a.username, a.pw_hash, a.failed_count, a.locked_until = u, S.hash_password(body.password), 0, 0
            db.execute(delete(ChildSession).where(ChildSession.account_id == a.id))      # đăng xuất mọi phiên cũ
        else:
            db.add(ChildAccount(child_id=c.id, username=u, pw_hash=S.hash_password(body.password)))
        audit(db, c.id, f"parent:{p.email}", ip_of(request), "child_account_set", f"Đặt tài khoản đăng nhập cho trẻ: {u}"); db.commit()
        return {"username": u}

    @app.delete("/api/children/{child_id}/account")
    async def delete_kid_account(child_id: int, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id)
        a = db.scalars(select(ChildAccount).where(ChildAccount.child_id == c.id)).first()
        if a:
            db.execute(delete(ChildSession).where(ChildSession.account_id == a.id)); db.delete(a)
            audit(db, c.id, f"parent:{p.email}", ip_of(request), "child_account_deleted", "Xóa tài khoản đăng nhập của trẻ"); db.commit()
        return {"ok": True}

    # ---------------- bộ cài cho máy của trẻ ----------------
    def public_base(request: Request) -> str:
        """Địa chỉ mà MÁY CỦA TRẺ phải dùng để nối về máy chủ (cũng là địa chỉ phụ huynh đang mở trên điện thoại)."""
        if cfg.public_url: return cfg.public_url
        cs, dom = os.environ.get("CODESPACE_NAME"), os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
        host = request.headers.get("x-forwarded-host") or request.headers.get("host") or ""
        if cs and dom and host.endswith(dom): return f"https://{host}"          # Codespaces luôn HTTPS ở phía ngoài
        scheme = request.headers.get("x-forwarded-proto") if cfg.dev is False and request.headers.get("x-forwarded-proto") in ("http", "https") else request.url.scheme
        return f"{scheme}://{host}".rstrip("/")

    @app.get("/api/installer/info")
    async def installer_info_api(request: Request, p=Depends(current_parent)):
        return {"server_url": public_base(request), "pin": bool(cfg.pin), **installer_info(cfg.installer_dir)}

    @app.get("/api/installer/download")
    async def installer_download(request: Request, p=Depends(current_parent), db=Depends(get_db)):
        try: data, mode = build_zip(cfg.installer_dir, cfg.repo_root, public_base(request), cfg.pin)
        except ValueError as e: raise HTTPException(422, str(e))
        audit(db, None, f"parent:{p.email}", ip_of(request), "installer_downloaded", f"Tải bộ cài ({mode})"); db.commit()
        return RawResponse(data, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="OpenGuardKids-Setup.zip"'})

    # ---------------- chính sách, nhật ký, báo cáo, yêu cầu ----------------
    @app.get("/api/children/{child_id}/policy")
    async def get_policy_parent(child_id: int, p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id); v, pol = latest_policy(db, c.id); return pol

    @app.put("/api/children/{child_id}/policy")
    async def put_policy(child_id: int, request: Request, body: dict = Body(...), p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id)
        _, old = latest_policy(db, c.id)
        keys = [k for k in body if k not in ("version", "child_id", "set_by") and body.get(k) != old.get(k)]
        body["set_by"] = p.display_name                                                      # NT4: ai đặt luật
        v = await save_policy(db, c, body, f"parent:{p.email}", ip_of(request), "policy_updated", "Đổi: " + ", ".join(keys or ["(không đổi)"]))
        return {"version": v}

    @app.get("/api/children/{child_id}/audit")
    async def audit_parent(child_id: int, p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id)
        rows = db.scalars(select(AuditLog).where(AuditLog.child_id == c.id).order_by(AuditLog.id.desc()).limit(200)).all()
        return {"items": [{"ts": r.ts, "actor": r.actor, "ip": r.ip, "action": r.action, "summary": r.summary, "old": r.old_value, "new": r.new_value} for r in rows]}

    @app.get("/api/children/{child_id}/report")
    async def report_parent(child_id: int, days: int = 7, p=Depends(current_parent), db=Depends(get_db)):
        return build_report(db, own_child(db, p, child_id).id, days)

    @app.get("/api/children/{child_id}/requests")
    async def requests_parent(child_id: int, p=Depends(current_parent), db=Depends(get_db)):
        c = own_child(db, p, child_id)
        rows = db.scalars(select(ChildRequest).where(ChildRequest.child_id == c.id).order_by(ChildRequest.id.desc()).limit(100)).all()
        return {"items": [{"id": r.id, "kind": r.kind, "subject": r.subject, "note": r.note, "status": r.status, "response_text": r.response_text, "created_at": r.created_at} for r in rows]}

    class ResolveIn(BaseModel):
        approve: bool
        response_text: str = Field(default="", max_length=300)
        minutes: int = Field(default=15, ge=1, le=240)

    @app.post("/api/requests/{req_id}/resolve")
    async def resolve_request(req_id: int, body: ResolveIn, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        r = db.get(ChildRequest, req_id)
        if not r: raise HTTPException(404, "Không tìm thấy")
        c = own_child(db, p, r.child_id)
        if r.status != "pending": raise HTTPException(409, "Yêu cầu đã được xử lý")
        if body.approve and r.kind == "unblock" and not DOMAIN_RE.match(r.subject.strip().lower()):
            raise HTTPException(422, "Tên miền trong yêu cầu không hợp lệ")
        r.status, r.resolved_at = ("approved" if body.approve else "denied"), now()
        r.response_text = body.response_text or ("Bố/Mẹ đồng ý." if body.approve else "Bố/Mẹ chưa đồng ý lần này.")
        audit(db, c.id, f"parent:{p.email}", ip_of(request), "request_resolved", f"{r.kind} {r.subject}: {r.status}")
        db.commit()
        if body.approve and r.kind == "more_time":
            cm = Command(device_id=r.device_id, kind="add_time", minutes=body.minutes); db.add(cm); db.commit()
            await manager.send(cm.device_id, {"type": "command", "id": cm.id, "kind": "add_time", "minutes": cm.minutes})
        elif body.approve and r.kind == "unblock":
            subj = r.subject.strip().lower()
            _, pol = latest_policy(db, c.id)
            pol["domain_rules"] = [x for x in pol["domain_rules"] if x["domain"] != subj] + [{"domain": subj, "action": "allow", "set_by": p.display_name, "reason": "Bố/Mẹ đã duyệt yêu cầu của con"}]
            pol["set_by"] = p.display_name
            await save_policy(db, c, pol, f"parent:{p.email}", ip_of(request), "policy_updated", f"Mở chặn {subj} theo yêu cầu của trẻ")
        return {"ok": True}

    class CommandIn(BaseModel):
        kind: str = Field(pattern=r"^(lock|unlock|add_time|pause)$")
        minutes: int = Field(default=15, ge=1, le=240)

    @app.post("/api/devices/{device_id}/commands")
    async def send_command(device_id: int, body: CommandIn, request: Request, p=Depends(current_parent), db=Depends(get_db)):
        d = own_device(db, p, device_id)
        cm = Command(device_id=d.id, kind=body.kind, minutes=body.minutes); db.add(cm)
        audit(db, d.child_id, f"parent:{p.email}", ip_of(request), "command", f"{body.kind} {body.minutes if body.kind in ('add_time', 'pause') else ''}".strip()); db.commit()
        pushed = await manager.send(d.id, {"type": "command", "id": cm.id, "kind": cm.kind, "minutes": cm.minutes})
        return {"id": cm.id, "pushed": pushed}

    @app.get("/api/classification")
    async def classification_list(p=Depends(current_parent)):
        """Danh sách tên miền theo nhóm (bảng phân loại mặc định) để phụ huynh XEM và chỉnh (chuyển nhóm / thêm tên miền) trên dashboard."""
        cats: dict[str, list[str]] = {c: [] for c in ("education", "entertainment", "social", "games", "inappropriate", "unclassified")}
        for d, c in sorted(class_table.items()):
            cats.setdefault(c, []).append(d)
        return {"categories": cats, "total": len(class_table)}

    @app.get("/api/classify")
    async def classify(domain: str, p=Depends(current_parent)):
        """Cho ô 'Thử một tên miền' trên dashboard: trả về nhóm của tên miền theo bảng phân loại."""
        d = domain.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0].removeprefix("www.")
        if not DOMAIN_RE.match(d): raise HTTPException(422, "Tên miền không hợp lệ")
        return {"domain": d, "category": category_of(d, class_table)}

    # ---------------- API cho agent ----------------
    class EnrollIn(BaseModel):
        code: str = Field(min_length=8, max_length=8)
        fingerprint: str = Field(min_length=16, max_length=128)
        hostname: str = Field(max_length=100)

    @app.post("/api/enroll")
    async def enroll(body: EnrollIn, request: Request, db=Depends(get_db)):
        rate(request, "enroll", 10, 600)
        pc = db.scalars(select(PairingCode).where(PairingCode.code_hash == S.sha256_hex(body.code.upper()))).first()
        if not pc or pc.used or pc.expires_at < now(): raise HTTPException(400, "Mã ghép không đúng hoặc đã hết hạn")
        pc.used = True
        key = os.urandom(32)
        dev = Device(child_id=pc.child_id, hostname=body.hostname, fingerprint_hash=S.sha256_hex(body.fingerprint), policy_key_enc=cipher.encrypt(key))
        db.add(dev); db.flush()
        toks = issue_tokens(db, dev)
        audit(db, pc.child_id, "agent", ip_of(request), "device_enrolled", f"Ghép đôi máy {body.hostname} (sự kiện đồng ý của phụ huynh – NĐ 13/2023)")
        db.commit()
        return {"device_id": dev.id, "child_id": pc.child_id, "policy_key": base64.b64encode(key).decode(), **toks}

    @app.post("/api/device/refresh")
    async def refresh(request: Request, body: dict = Body(...), db=Depends(get_db)):
        rate(request, "refresh", 30, 600)
        rt = db.scalars(select(RefreshToken).where(RefreshToken.token_hash == S.sha256_hex(str(body.get("refresh_token", ""))))).first()
        if not rt: raise HTTPException(401, "Refresh token không hợp lệ")
        dev = db.get(Device, rt.device_id)
        if not dev or dev.revoked: raise HTTPException(410, "device_revoked")
        if rt.revoked or rt.expires_at < now(): raise HTTPException(401, "Refresh token không hợp lệ")
        rt.revoked = True                                                                    # xoay vòng refresh token
        toks = issue_tokens(db, dev); db.commit(); return toks

    @app.post("/api/device/heartbeat")
    async def heartbeat(body: dict = Body(...), dev=Depends(current_device), db=Depends(get_db)):
        dev.last_seen = now(); dev.state = str(body.get("status", ""))[:20]; dev.policy_version_ack = int(body.get("policy_version", 0))
        day = str(body.get("day", time.strftime("%Y-%m-%d")))
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            du = db.get(DailyUsage, (dev.id, day))
            used = max(0, min(int(body.get("quota_used_sec", 0)), 86400))
            if du: du.used_sec = max(du.used_sec, used)
            else: db.add(DailyUsage(device_id=dev.id, day=day, used_sec=used, child_id=dev.child_id))
        acked = [int(x) for x in body.get("acked", []) if isinstance(x, int)]
        if acked:
            for cm in db.scalars(select(Command).where(Command.device_id == dev.id, Command.id.in_(acked))).all(): cm.acked_at = now()
        pending = db.scalars(select(Command).where(Command.device_id == dev.id, Command.acked_at.is_(None), Command.created_at > now() - 3600).order_by(Command.id)).all()
        ver, _ = latest_policy(db, dev.child_id); db.commit()
        return {"server_time": time.time(), "policy_version": ver, "commands": [{"id": c.id, "kind": c.kind, "minutes": c.minutes} for c in pending]}

    @app.get("/api/device/policy")
    async def device_policy(dev=Depends(current_device), db=Depends(get_db)):
        _, pol = latest_policy(db, dev.child_id)
        return sign_envelope(dev.id, pol, cipher.decrypt(dev.policy_key_enc))

    @app.post("/api/device/events")
    async def device_events(request: Request, body: dict = Body(...), dev=Depends(current_device), db=Depends(get_db)):
        if not limiter.allow(f"ev:{dev.id}", 60, 60): raise HTTPException(429, "Quá nhiều yêu cầu")
        bid, evs = str(body.get("batch_id", "")), body.get("events", [])
        if not re.fullmatch(r"[0-9a-f]{32}", bid) or not isinstance(evs, list) or len(evs) > 1000: raise HTTPException(422, "Lô sự kiện không hợp lệ")
        if db.get(IngestBatch, (dev.id, bid)): return {"accepted": 0, "duplicate": True}      # idempotent: gửi lại không bị đếm hai lần
        ok = bad = 0
        for e in evs:
            if validate_event({k: v for k, v in e.items()} if isinstance(e, dict) else {"x": 1}):
                bad += 1; continue
            db.add(Event(ts=e["ts"], device_id=dev.id, child_id=dev.child_id, type=e["type"], subject=e["subject"], duration_sec=e.get("duration_sec", 0), policy_id=e.get("policy_id")))
            ok += 1
        db.add(IngestBatch(device_id=dev.id, batch_id=bid)); db.commit()
        return {"accepted": ok, "rejected": bad, "duplicate": False}

    @app.post("/api/device/requests")
    async def device_request(request: Request, body: dict = Body(...), dev=Depends(current_device), db=Depends(get_db)):
        if not limiter.allow(f"rq:{dev.id}", 10, 3600): raise HTTPException(429, "Em gửi nhiều quá, đợi một lát nhé")
        kind, subj = body.get("kind"), str(body.get("subject", ""))[:120]
        if kind not in ("more_time", "unblock"): raise HTTPException(422, "Loại yêu cầu không hợp lệ")
        if kind == "more_time":                                                               # subject = số phút trẻ xin (15–240)
            subj = subj.strip() if subj.strip().isdigit() and 1 <= int(subj.strip()) <= 240 else "15"
        if kind == "unblock":
            subj = subj.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
            if not DOMAIN_RE.match(subj): raise HTTPException(422, "Hãy nhập tên trang web, ví dụ vietjack.com")
        db.add(ChildRequest(child_id=dev.child_id, device_id=dev.id, kind=kind, subject=subj, note=str(body.get("note", ""))[:300])); db.commit()
        return {"ok": True}

    @app.get("/api/device/requests")
    async def device_requests(dev=Depends(current_device), db=Depends(get_db)):
        rows = db.scalars(select(ChildRequest).where(ChildRequest.child_id == dev.child_id).order_by(ChildRequest.id.desc()).limit(20)).all()
        return {"items": [{"kind": r.kind, "subject": r.subject, "status": r.status, "response_text": r.response_text} for r in rows]}

    @app.get("/api/device/summary")
    async def device_summary(days: int = 1, dev=Depends(current_device), db=Depends(get_db)):
        return build_report(db, dev.child_id, days)                                          # NT5: cùng bộ báo cáo với phụ huynh

    @app.get("/api/device/audit")
    async def device_audit(dev=Depends(current_device), db=Depends(get_db)):
        rows = db.scalars(select(AuditLog).where(AuditLog.child_id == dev.child_id, AuditLog.action.in_(("policy_updated", "command", "request_resolved", "child_created"))).order_by(AuditLog.id.desc()).limit(50)).all()
        return {"items": [{"ts": r.ts, "actor": "Bố/Mẹ" if r.actor.startswith("parent:") else r.actor, "summary": r.summary} for r in rows]}

    # ---------------- API cho TÀI KHOẢN CỦA TRẺ (child-view: chỉ xem phần của chính mình) ----------------
    def kid_child(db, a: ChildAccount) -> Child:
        return db.get(Child, a.child_id)            # child_id lấy từ phiên đăng nhập, KHÔNG nhận từ tham số => không thể IDOR sang trẻ khác

    @app.get("/api/kid/me")
    async def kid_me(a=Depends(current_kid), db=Depends(get_db)):
        c = kid_child(db, a); _, pol = latest_policy(db, c.id)
        day = db.scalar(select(func.max(DailyUsage.day)).where(DailyUsage.child_id == c.id))
        used = db.scalar(select(func.sum(DailyUsage.used_sec)).where(DailyUsage.child_id == c.id, DailyUsage.day == day)) if day else 0
        return {"name": cipher.decrypt_str(c.name_enc), "age_band": c.age_band, "set_by": pol.get("set_by", ""),
                "quota_min": pol["daily_quota_min"], "schedule": pol["schedule"], "categories": pol["categories"], "groups": pol.get("groups", {}),
                "app_mode": pol.get("app_mode"), "safesearch": pol.get("safesearch", True),
                "usage_day": day, "used_sec": int(used or 0),
                "devices": [{"hostname": d.hostname, "last_seen": d.last_seen, "state": d.state} for d in c.devices if not d.revoked]}

    @app.get("/api/kid/summary")
    async def kid_summary(days: int = 1, a=Depends(current_kid), db=Depends(get_db)):
        return build_report(db, a.child_id, days)                   # NT5: cùng bộ báo cáo với phụ huynh

    @app.get("/api/kid/audit")
    async def kid_audit(a=Depends(current_kid), db=Depends(get_db)):
        rows = db.scalars(select(AuditLog).where(AuditLog.child_id == a.child_id, AuditLog.action.in_(("policy_updated", "command", "request_resolved", "child_created"))).order_by(AuditLog.id.desc()).limit(50)).all()
        return {"items": [{"ts": r.ts, "actor": "Bố/Mẹ" if r.actor.startswith("parent:") else r.actor, "summary": r.summary} for r in rows]}

    @app.get("/api/kid/requests")
    async def kid_requests(a=Depends(current_kid), db=Depends(get_db)):
        rows = db.scalars(select(ChildRequest).where(ChildRequest.child_id == a.child_id).order_by(ChildRequest.id.desc()).limit(20)).all()
        return {"items": [{"kind": r.kind, "subject": r.subject, "status": r.status, "response_text": r.response_text, "created_at": r.created_at} for r in rows]}

    @app.post("/api/kid/requests")
    async def kid_request_create(request: Request, body: dict = Body(...), a=Depends(current_kid), db=Depends(get_db)):
        if not limiter.allow(f"kq:{a.id}", 10, 3600): raise HTTPException(429, "Em gửi nhiều quá, đợi một lát nhé")
        kind, subj = body.get("kind"), str(body.get("subject", ""))[:120]
        if kind not in ("more_time", "unblock"): raise HTTPException(422, "Loại yêu cầu không hợp lệ")
        dev = db.scalars(select(Device).where(Device.child_id == a.child_id, Device.revoked.is_(False)).order_by(Device.last_seen.desc())).first()
        if not dev: raise HTTPException(409, "Chưa có máy nào được ghép với hồ sơ của em")
        if kind == "more_time": subj = subj.strip() if subj.strip().isdigit() and 1 <= int(subj.strip()) <= 240 else "15"
        else:
            subj = subj.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
            if not DOMAIN_RE.match(subj): raise HTTPException(422, "Hãy nhập tên trang web, ví dụ vietjack.com")
        db.add(ChildRequest(child_id=a.child_id, device_id=dev.id, kind=kind, subject=subj, note=str(body.get("note", ""))[:300])); db.commit()
        return {"ok": True}

    @app.post("/api/device/uninstall")
    async def device_uninstall(request: Request, body: dict = Body(...), dev=Depends(current_device), db=Depends(get_db)):
        rate(request, "uninstall", 5, 600)
        child = db.get(Child, dev.child_id); par = db.get(Parent, child.parent_id)
        if par.locked_until > now() or par.email != str(body.get("email", "")).strip().lower() or not S.verify_password(str(body.get("password", "")), par.pw_hash):
            par.failed_count += 1
            if par.failed_count >= 5: par.locked_until, par.failed_count = now() + 900, 0
            db.commit(); raise HTTPException(403, "Xác thực phụ huynh thất bại")
        dev.revoked = True; db.execute(delete(RefreshToken).where(RefreshToken.device_id == dev.id))
        db.add(Event(ts=now(), device_id=dev.id, child_id=dev.child_id, type="quota_warning", subject="agent_uninstalled", duration_sec=0))
        audit(db, dev.child_id, f"parent:{par.email}", ip_of(request), "device_uninstalled", dev.hostname); db.commit()
        return {"ok": True}

    @app.websocket("/ws/device")
    async def ws_device(ws: WebSocket):
        h = ws.headers.get("authorization", "")
        p = S.verify_token(secret, h[7:]) if h.startswith("Bearer ") else None
        if not p or p.get("k") != "a": await ws.close(code=4401); return
        with SF() as db:
            d = db.get(Device, p["d"])
            if not d or d.revoked: await ws.close(code=4410); return
            pending = [(c.id, c.kind, c.minutes) for c in db.scalars(select(Command).where(Command.device_id == d.id, Command.acked_at.is_(None), Command.created_at > now() - 3600)).all()]
        await ws.accept(); manager.conns[p["d"]] = ws
        try:
            for cid, kind, minutes in pending: await ws.send_json({"type": "command", "id": cid, "kind": kind, "minutes": minutes})
            while True:
                m = await ws.receive_json()
                if m.get("type") == "ack" and isinstance(m.get("id"), int):
                    with SF() as db:
                        cm = db.get(Command, m["id"])
                        if cm and cm.device_id == p["d"]: cm.acked_at = now(); db.commit()
        except (WebSocketDisconnect, Exception):
            pass
        finally:
            if manager.conns.get(p["d"]) is ws: manager.conns.pop(p["d"], None)

    # ---------------- giao diện web ----------------
    @app.get("/", response_class=HTMLResponse)
    async def page_index(request: Request): return templates.TemplateResponse(request, "index.html", {})
    @app.get("/login", response_class=HTMLResponse)
    async def page_login(request: Request): return templates.TemplateResponse(request, "login.html", {})
    @app.get("/kid", response_class=HTMLResponse)
    async def page_kid(request: Request): return templates.TemplateResponse(request, "kid.html", {})
    @app.get("/children/{child_id}", response_class=HTMLResponse)
    async def page_child(request: Request, child_id: int): return templates.TemplateResponse(request, "child.html", {"child_id": child_id})

    return app

