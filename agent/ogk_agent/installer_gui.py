"""Cửa sổ cài đặt/quản lý của OGKSetup.exe (tkinter – có sẵn trong Python, không cần thư viện ngoài).

Luồng cho phụ huynh: tải zip từ trang quản lý → giải nén → bấm OGKSetup.exe → nhập MÃ GHÉP 8 ký tự → tích đồng ý → Cài đặt.
Nếu máy đã được cài: hiện màn hình quản lý (mở trang của con / gỡ cài đặt cần mật khẩu phụ huynh)."""
from __future__ import annotations
import ctypes, os, sys, threading, tkinter as tk
from tkinter import messagebox, ttk

from . import config as C
from . import setup_core as SC

FONT, BOLD = ("Segoe UI", 11), ("Segoe UI", 11, "bold")


def _elevate_and_exit() -> None:
    """Không phải quản trị viên: chạy lại chính mình với quyền admin (hộp thoại UAC) rồi thoát."""
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(f'"{a}"' for a in sys.argv[1:]), None, 1)
    sys.exit(0)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenGuard Kids – Cài đặt cho máy của con"); self.geometry("600x640"); self.minsize(560, 600)
        self.srv = SC.read_server_json()
        self.body = ttk.Frame(self, padding=18); self.body.pack(fill="both", expand=True)
        self.show_manage() if SC.is_installed() else self.show_install()

    def clear(self):
        for w in self.body.winfo_children(): w.destroy()

    def label(self, text, bold=False, wrap=540, **kw):
        l = tk.Label(self.body, text=text, font=BOLD if bold else FONT, wraplength=wrap, justify="left", anchor="w", **kw); l.pack(fill="x", pady=(0, 6)); return l

    # ---------------- cài đặt ----------------
    def show_install(self):
        self.clear()
        self.label("Cài OpenGuard Kids lên máy này", bold=True)
        self.label("Chương trình giúp bố mẹ và con thống nhất giờ dùng máy và lọc trang web theo độ tuổi. Chương trình KHÔNG ẩn mình: biểu tượng luôn hiện ở khay hệ thống, con xem được phần mềm ghi nhận gì.")
        self.label("Chương trình KHÔNG đọc tin nhắn, không chụp màn hình, không ghi phím gõ.", bold=True)
        srv = self.srv.get("server_url") or ""
        self.label("Máy chủ: " + (srv or "(chưa có – hãy tải lại bộ cài từ trang quản lý)"), fg="#555")
        self.label("Mã ghép (8 ký tự, lấy ở trang quản lý → Thiết bị → Thêm thiết bị):", bold=True)
        self.code = tk.StringVar(); e = ttk.Entry(self.body, textvariable=self.code, font=("Consolas", 20), width=12, justify="center"); e.pack(pady=(0, 10)); e.focus_set()
        self.code.trace_add("write", lambda *_: self.code.set("".join(ch for ch in self.code.get().upper() if ch.isalnum())[:8]))
        self.agree = tk.BooleanVar(); ttk.Checkbutton(self.body, text="Tôi là phụ huynh/người giám hộ, đã báo cho con biết và đồng ý cài đặt.", variable=self.agree, command=self.refresh_btn).pack(anchor="w", pady=4)
        self.observe = tk.BooleanVar(); ttk.Checkbutton(self.body, text="Chỉ quan sát: KHÔNG khóa máy, KHÔNG đóng ứng dụng (nên tích khi thử, nhất là buổi tối)", variable=self.observe).pack(anchor="w", pady=2)
        self.nofilter = tk.BooleanVar(); ttk.Checkbutton(self.body, text="Không bật lọc web (không đổi DNS máy)", variable=self.nofilter).pack(anchor="w", pady=2)
        self.fw = tk.BooleanVar(); ttk.Checkbutton(self.body, text="Nâng cao: thêm tường lửa chặn DNS ngoài (có thể gây lỗi mạng, thường KHÔNG cần)", variable=self.fw).pack(anchor="w", pady=2)
        self.btn = ttk.Button(self.body, text="Cài đặt", command=self.do_install, state="disabled"); self.btn.pack(pady=12, ipadx=24, ipady=6)
        self.code.trace_add("write", lambda *_: self.refresh_btn())
        self.bar = ttk.Progressbar(self.body, mode="indeterminate"); self.status = self.label("", fg="#1b5e20")
        self.log = tk.Text(self.body, height=8, font=("Consolas", 9), state="disabled", bg="#f6f6f6"); self.log.pack(fill="both", expand=True)

    def refresh_btn(self):
        ok = self.agree.get() and len(self.code.get()) == 8 and bool(self.srv.get("server_url"))
        self.btn.config(state="normal" if ok else "disabled")

    def append(self, msg):
        def f():
            self.log.config(state="normal"); self.log.insert("end", msg + "\n"); self.log.see("end"); self.log.config(state="disabled"); self.status.config(text=msg)
        self.after(0, f)

    def do_install(self):
        self.btn.config(state="disabled"); self.bar.pack(fill="x", pady=4); self.bar.start(12)
        def work():
            try:
                res = SC.install(self.srv["server_url"], self.srv.get("pin", ""), self.code.get(), skip_network=self.nofilter.get(), observe_only=self.observe.get(), firewall=self.fw.get(), progress=self.append) or {}
                self.after(0, lambda: self.done_ok(res.get("network")))
            except SC.SetupError as e:
                self.after(0, lambda: self.fail(str(e)))
            except Exception as e:
                self.after(0, lambda: self.fail(f"Lỗi không mong đợi: {e!r}"))
        threading.Thread(target=work, daemon=True).start()

    def fail(self, msg):
        self.bar.stop(); self.bar.pack_forget(); self.btn.config(state="normal"); self.status.config(text="", fg="#b71c1c")
        messagebox.showerror("Không cài được", msg)

    def done_ok(self, net=None):
        self.bar.stop(); self.bar.pack_forget()
        extra = ""
        if net is not None:
            extra = ("\n\n✓ Đã bật lọc web. Hãy ĐÓNG VÀ MỞ LẠI trình duyệt (và chạy ipconfig /flushdns bằng quyền quản trị nếu cần)." if net.get("ok") else
                     "\n\n⚠ Lọc web CHƯA bật xong: " + str(net.get("error")) + "\nMáy của bạn KHÔNG bị mất Internet: dịch vụ chỉ đổi DNS khi chắc chắn hoạt động, và tự khôi phục nếu có sự cố. Mở lại OGKSetup.exe và bấm 'Kiểm tra bộ lọc web' để xem chi tiết.")
        messagebox.showinfo("Cài đặt xong", "Đã cài đặt và ghép đôi thành công." + extra + "\n\nSau khoảng 10–60 giây, biểu tượng OGK sẽ hiện ở khay hệ thống (góc phải thanh tác vụ; nếu chưa thấy hãy bấm mũi tên ^). Muốn ghim lên thanh tác vụ: chuột phải lối tắt trên màn hình → Pin to taskbar. Con bấm vào đó, hoặc vào lối tắt 'Hôm nay em đã dùng gì' trên màn hình, để xem chương trình ghi nhận gì.\n\nLƯU Ý AN TOÀN: tài khoản Windows có quyền QUẢN TRỊ được miễn khóa máy/đóng ứng dụng (để bố mẹ không tự khóa mình). Hãy cho con dùng một TÀI KHOẢN THƯỜNG.\nBị khóa không vào được máy? Xem docs/huong-dan/05_GO_KHAN_CAP.md (Safe Mode).")
        self.show_manage()

    # ---------------- quản lý ----------------
    def show_manage(self):
        self.clear(); cfg = C.load_config()
        self.label("OpenGuard Kids đã được cài trên máy này", bold=True)
        self.label(f"Máy chủ: {cfg.get('server_url')}\nThiết bị số: {cfg.get('device_id')}", fg="#555")
        ttk.Button(self.body, text="Mở trang “Hôm nay em đã dùng gì”", command=lambda: SC.open_child_page() or messagebox.showinfo("Chưa mở được", "Chương trình đang khởi động, thử lại sau ít giây.")).pack(pady=6, ipadx=12, ipady=4)
        ttk.Button(self.body, text="Kiểm tra bộ lọc web", command=self.do_diag).pack(pady=6, ipadx=12, ipady=4)
        ttk.Separator(self.body).pack(fill="x", pady=14)
        self.label("Gỡ cài đặt (cần email và mật khẩu của PHỤ HUYNH):", bold=True)
        self.email, self.pw = tk.StringVar(), tk.StringVar()
        ttk.Entry(self.body, textvariable=self.email, font=FONT).pack(fill="x", pady=2); ttk.Entry(self.body, textvariable=self.pw, show="•", font=FONT).pack(fill="x", pady=2)
        tk.Label(self.body, text="(ô trên: email · ô dưới: mật khẩu)", font=("Segoe UI", 9), fg="#777").pack(anchor="w")
        ttk.Button(self.body, text="Gỡ cài đặt", command=self.do_uninstall).pack(pady=6, ipadx=12, ipady=4)
        ttk.Button(self.body, text="Máy chủ không còn? Dọn máy bằng quyền quản trị Windows", command=lambda: messagebox.askyesno("Dọn máy", "Trả DNS/tường lửa, gỡ dịch vụ và xóa dữ liệu mà KHÔNG cần mật khẩu phụ huynh (chỉ làm được với quyền quản trị Windows). Tiếp tục?") and self.do_cleanup()).pack(pady=2, ipadx=12, ipady=2)
        self.status = self.label("", fg="#1b5e20")

    def do_diag(self):
        """Chẩn đoán bộ lọc web và hiện kết quả trong cửa sổ có thể sao chép (gửi cho người hỗ trợ)."""
        win = tk.Toplevel(self); win.title("Kiểm tra bộ lọc web"); win.geometry("720x460")
        txt = tk.Text(win, font=("Consolas", 10), wrap="word"); txt.pack(fill="both", expand=True, padx=8, pady=8); txt.insert("end", "Đang kiểm tra…")
        def work():
            try: out = SC.format_diag(SC.diagnose())
            except Exception as e: out = f"Lỗi khi kiểm tra: {e!r}"
            self.after(0, lambda: (txt.delete("1.0", "end"), txt.insert("end", out + "\n\nGợi ý: đóng và mở lại trình duyệt; chạy ipconfig /flushdns; chụp cửa sổ này gửi người hỗ trợ.")))
        threading.Thread(target=work, daemon=True).start()

    def do_uninstall(self):
        if not messagebox.askyesno("Gỡ cài đặt", "Máy sẽ không còn được quản lý. Tiếp tục?"): return
        try:
            SC.uninstall(self.email.get().strip(), self.pw.get(), remove_data=True, progress=lambda m: self.status.config(text=m))
        except SC.ServerUnreachable as e:
            if messagebox.askyesno("Máy chủ không phản hồi", str(e) + "\n\nGỡ bằng QUYỀN QUẢN TRỊ WINDOWS (không cần mật khẩu phụ huynh)? Việc này được ghi vào nhật ký trên máy."):
                self.do_cleanup()
            return
        except SC.SetupError as e:
            messagebox.showerror("Không gỡ được", str(e)); return
        messagebox.showinfo("Đã gỡ", "Đã gỡ cài đặt. Máy đã trở về bình thường."); self.destroy()

    def do_cleanup(self):
        """Dọn sạch máy khi máy chủ không còn (chỉ cần quyền quản trị Windows)."""
        try: SC.cleanup_machine(progress=lambda m: self.status.config(text=m))
        except SC.SetupError as e:
            messagebox.showerror("Không dọn được", str(e)); return
        messagebox.showinfo("Đã dọn sạch", "Đã trả DNS/tường lửa, gỡ dịch vụ và xóa dữ liệu. Máy đã trở về bình thường."); self.destroy()


def main() -> int:
    if os.name == "nt" and not SC.is_admin():
        _elevate_and_exit()
    App().mainloop(); return 0
