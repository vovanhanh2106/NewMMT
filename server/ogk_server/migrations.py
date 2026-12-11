"""Migration CSDL có phiên bản (đề bài mục 8: /server phải có migration).

Cách hoạt động: bảng `schema_migrations` ghi các phiên bản đã áp dụng; mỗi lần khởi động máy chủ chạy các migration còn thiếu theo thứ tự,
mỗi cái trong MỘT giao dịch (lỗi => hoàn tác, không để CSDL nửa vời).
Thêm thay đổi mới: viết hàm `mNNN(conn)` bên dưới, thêm vào MIGRATIONS với số phiên bản kế tiếp. KHÔNG sửa migration cũ đã phát hành.
Chạy tay: `python server/migrate.py` (in phiên bản hiện tại)."""
from __future__ import annotations
import logging
import time
from sqlalchemy import inspect, text
from .db import Base

log = logging.getLogger("ogk.migrate")


def m001_baseline(conn) -> None:
    """Tạo toàn bộ bảng của phiên bản 1.0 (checkfirst => an toàn với CSDL do bản 1.0 tạo bằng create_all)."""
    Base.metadata.create_all(conn)


def m002_events_report_index(conn) -> None:
    """Báo cáo luôn lọc theo (child_id, ts, type): chỉ mục ghép giúp báo cáo 90 ngày nhanh và việc xóa theo ts không quét toàn bảng."""
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_events_child_ts_type ON events (child_id, ts, type)"))


def m003_child_accounts_and_soft_delete(conn) -> None:
    """Tài khoản đăng nhập cho trẻ (child_accounts, child_sessions) và cột children.deleted_at (xóa hồ sơ)."""
    Base.metadata.create_all(conn)                                 # chỉ tạo bảng còn thiếu
    cols = {c["name"] for c in inspect(conn).get_columns("children")}
    if "deleted_at" not in cols:
        conn.execute(text("ALTER TABLE children ADD COLUMN deleted_at BIGINT"))


MIGRATIONS = [
    (1, "baseline", m001_baseline),
    (2, "events_report_index", m002_events_report_index),
    (3, "child_accounts_and_soft_delete", m003_child_accounts_and_soft_delete),
]


def current_version(engine) -> int:
    if "schema_migrations" not in inspect(engine).get_table_names():
        return 0
    with engine.connect() as c:
        return int(c.execute(text("SELECT COALESCE(MAX(version), 0) FROM schema_migrations")).scalar() or 0)


def migrate(engine) -> int:
    """Áp dụng các migration còn thiếu; trả về phiên bản mới nhất."""
    with engine.begin() as c:
        c.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, name VARCHAR(80) NOT NULL, applied_at BIGINT NOT NULL)"))
    cur = current_version(engine)
    for ver, name, fn in MIGRATIONS:
        if ver <= cur:
            continue
        with engine.begin() as c:                      # một giao dịch cho mỗi migration
            fn(c)
            c.execute(text("INSERT INTO schema_migrations (version, name, applied_at) VALUES (:v, :n, :t)"), {"v": ver, "n": name, "t": int(time.time())})
        log.info("đã áp dụng migration %03d %s", ver, name)
        cur = ver
    return cur
