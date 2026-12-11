"""Đặt lại mật khẩu khi quên (chạy TRÊN MÁY CHỦ, bởi người quản trị kỹ thuật – cần truy cập được dòng lệnh).

    python server/reset_password.py phuhuynh@demo.vn            đặt lại mật khẩu phụ huynh (hỏi mật khẩu mới, ≥ 10 ký tự)
    python server/reset_password.py phuhuynh@demo.vn --disable-2fa    đồng thời tắt xác thực 2 lớp (mất điện thoại cài Authenticator)
    python server/reset_password.py --kid be.an                 đặt lại mật khẩu tài khoản của trẻ (≥ 8 ký tự, có chữ và số)

Việc này xóa mọi phiên đăng nhập cũ, gỡ khóa tạm do nhập sai và ghi vào nhật ký kiểm toán."""
import getpass, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "common"), os.path.join(ROOT, "server")]
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from sqlalchemy import delete, select

from ogk_server import security as S
from ogk_server.db import AuditLog, ChildAccount, ChildSession, Parent, SessionRec


class ResetError(Exception):
    pass


def reset(db, new_password: str, *, email: str | None = None, kid: str | None = None, disable_2fa: bool = False) -> str:
    """Đặt lại mật khẩu của MỘT tài khoản; trả về mô tả. Ném ResetError nếu không hợp lệ."""
    if bool(email) == bool(kid):
        raise ResetError("Chỉ định đúng một: email phụ huynh hoặc --kid <tên đăng nhập>")
    if kid:
        a = db.scalars(select(ChildAccount).where(ChildAccount.username == kid.strip().lower())).first()
        if not a: raise ResetError(f"Không có tài khoản trẻ '{kid}'")
        if len(new_password) < 8 or not (any(c.isalpha() for c in new_password) and any(c.isdigit() for c in new_password)):
            raise ResetError("Mật khẩu của trẻ cần ≥ 8 ký tự, có cả chữ và số")
        a.pw_hash, a.failed_count, a.locked_until = S.hash_password(new_password), 0, 0
        db.execute(delete(ChildSession).where(ChildSession.account_id == a.id))
        db.add(AuditLog(child_id=a.child_id, actor="admin:cli", ip="local", action="password_reset", summary=f"Đặt lại mật khẩu tài khoản trẻ {a.username}"))
        db.commit(); return f"Đã đặt lại mật khẩu cho tài khoản trẻ '{a.username}'."
    p = db.scalars(select(Parent).where(Parent.email == email.strip().lower())).first()
    if not p: raise ResetError(f"Không có phụ huynh '{email}'")
    errs = S.password_problems(new_password)
    if errs: raise ResetError("; ".join(errs))
    p.pw_hash, p.failed_count, p.locked_until = S.hash_password(new_password), 0, 0
    if disable_2fa: p.totp_enabled, p.totp_secret_enc = False, None
    db.execute(delete(SessionRec).where(SessionRec.parent_id == p.id))
    db.add(AuditLog(child_id=None, actor="admin:cli", ip="local", action="password_reset", summary=f"Đặt lại mật khẩu {p.email}" + (" và tắt 2FA" if disable_2fa else "")))
    db.commit(); return f"Đã đặt lại mật khẩu cho '{p.email}'" + (" và tắt xác thực 2 lớp." if disable_2fa else ".")


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("email", nargs="?"); ap.add_argument("--kid"); ap.add_argument("--disable-2fa", action="store_true")
    a = ap.parse_args(argv)
    from ogk_server.app import Settings
    from ogk_server.db import make_engine
    from ogk_server.migrations import migrate
    from sqlalchemy.orm import sessionmaker
    cfg = Settings(); eng = make_engine(cfg.db_url); migrate(eng)
    pw = getpass.getpass("Mật khẩu mới: ")
    if pw != getpass.getpass("Nhập lại: "):
        print("Hai lần nhập không khớp."); return 1
    try:
        with sessionmaker(eng)() as db:
            print(reset(db, pw, email=a.email, kid=a.kid, disable_2fa=a.disable_2fa))
    except ResetError as e:
        print("Lỗi:", e); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
