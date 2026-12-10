"""Chạy migration thủ công và in phiên bản CSDL. Dùng: python server/migrate.py   (máy chủ cũng tự chạy migration khi khởi động)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "common"), os.path.join(ROOT, "server")]
from ogk_server.app import Settings
from ogk_server.db import make_engine
from ogk_server.migrations import MIGRATIONS, current_version, migrate

cfg = Settings()
os.makedirs(cfg.data_dir, exist_ok=True)
eng = make_engine(cfg.db_url)
before = current_version(eng)
after = migrate(eng)
print(f"CSDL: {cfg.db_url}\nPhiên bản trước: {before} -> sau: {after} (mới nhất trong mã: {MIGRATIONS[-1][0]})")
