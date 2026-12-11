"""Tệp điểm vào cho PyInstaller (OGKSetup.exe). Khi chạy từ mã nguồn (python agent/installer/ogk_launcher.py selftest) tự thêm đường dẫn gói."""
import os, sys

if not getattr(sys, "frozen", False):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path[:0] = [os.path.join(root, "common"), os.path.join(root, "agent")]

from ogk_agent.launcher import main

if __name__ == "__main__":
    sys.exit(main())
