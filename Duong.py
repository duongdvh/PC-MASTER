import sys
import os
import threading
import queue
import math
import time
import random
import string
import urllib.request

# Dependencies are installed from requirements.txt. Startup must not invoke pip.

# --- ĐẢM BẢO KHÔNG BỊ CRASH KHI PRINT TRONG CHẾ ĐỘ WINDOWED ---
class DummyOutput:
    def write(self, *args, **kwargs): pass
    def flush(self, *args, **kwargs): pass
    
if getattr(sys, 'frozen', False):
    if sys.stdout is None: sys.stdout = DummyOutput()
    if sys.stderr is None: sys.stderr = DummyOutput()
# -------------------------------------------------------------

import customtkinter as ctk
from tkinter import messagebox, filedialog
import psutil
import winsound
import tempfile
import shutil
import ctypes
import platform
import json
import hashlib
import winreg 
from datetime import datetime, timedelta
import pystray
from PIL import Image, ImageDraw

try:
    import screen_brightness_control as sbc
    HAS_SBC = True
except: HAS_SBC = False

try:
    import comtypes
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from ctypes import cast, POINTER
    HAS_PYCAW = True
except: HAS_PYCAW = False

try:
    import pyttsx3
    HAS_TTS = True
except: HAS_TTS = False

try:
    from BlurWindow.blurWindow import blur
    HAS_BLUR = True
except: HAS_BLUR = False

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

APP_DATA_DIR = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~"), "PCMaster")
os.makedirs(APP_DATA_DIR, exist_ok=True)
DATA_FILE = os.path.join(APP_DATA_DIR, "pcmaster_data.json")
LOG_FILE = os.path.join(APP_DATA_DIR, "pcmaster_activity.log")

# Keep existing settings when moving from older releases that stored them in
# the launch directory.
for old_name, new_path in (("pcmaster_data.json", DATA_FILE), ("pcmaster_activity.log", LOG_FILE)):
    old_path = os.path.abspath(old_name)
    if os.path.isfile(old_path) and not os.path.exists(new_path):
        try:
            shutil.copy2(old_path, new_path)
        except OSError:
            pass

class ModernPowerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PC MASTER")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        app_width = int(screen_width * 0.5)
        app_height = int(screen_height * 0.7)
        self.geometry(f"{app_width}x{app_height}") 
        self.minsize(850, 600)
        
        if HAS_BLUR and platform.system() == "Windows" and int(platform.release()) >= 10:
            try:
                HWND = ctypes.windll.user32.GetParent(self.winfo_id())
                blur(HWND, hexColor='#1a1a1acc', Dark=True, Acrylic=True)
                self.configure(fg_color="transparent")
            except: pass

        self.protocol("WM_DELETE_WINDOW", self.on_close_requested)
        
        self.is_cancelled = False
        self.last_net_io = psutil.net_io_counters()
        self.last_disk_io = psutil.disk_io_counters() 
        
        self.blocked_apps = {} 
        self.scheduled_kills = {} 
        self.smart_shutdown_active = False 
        self.smart_shutdown_app = ""
        self.focus_profiles = {} 
        
        self.workspace_apps = [] 
        self.auto_env = {"active": False, "time": "22:00", "vol": 30, "bright": 30}
        self.auto_env_triggered = False
        
        self.block_ui_elements = {} 
        self.all_blockable_apps = [] 
        self.all_smart_apps = [] 
        self.app_check_vars = {}     
        self.app_check_widgets = {}  
        self.kill_check_vars = {} 
        self.app_list_data = {} 
        self.password_hash = None
        self.recovery_hash = None
        self.has_warned_battery = False

        self.game_booster_active = False
        self.usb_guard_active = False
        self.known_drives = set()
        self.activity_logging_active = False
        self.logged_apps_cache = set()
        self.ui_queue = queue.Queue()

        if HAS_TTS:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty('rate', 150)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar_frame = ctk.CTkFrame(self, width=245, corner_radius=0, fg_color="#141414")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(1, weight=1)
        self.sidebar_frame.grid_columnconfigure(0, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="💎 PC MASTER", font=ctk.CTkFont(size=24, weight="bold"), text_color="#00d2ff")
        self.logo_label.grid(row=0, column=0, padx=16, pady=(18, 8), sticky="w")

        self.sidebar_nav = ctk.CTkScrollableFrame(self.sidebar_frame, fg_color="transparent", corner_radius=0)
        self.sidebar_nav.grid(row=1, column=0, sticky="nsew", padx=(0, 2), pady=(0, 6))
        btn_kwargs = {"height": 38, "corner_radius": 9, "anchor": "w", "font": ctk.CTkFont(size=13, weight="bold"), "hover_color": "#2c2c2c"}

        self.btn_tab_home = ctk.CTkButton(self.sidebar_nav, text="⌂  Tổng quan", fg_color="#12334a", command=lambda: self.select_frame("home"), **btn_kwargs)
        self.btn_tab_home.grid(row=0, column=0, padx=10, pady=(2, 6), sticky="ew")
        ctk.CTkLabel(self.sidebar_nav, text="QUẢN LÝ", text_color="#858b96", font=ctk.CTkFont(size=10, weight="bold")).grid(row=1, column=0, padx=14, pady=(4, 1), sticky="w")

        self.btn_tab_timer = ctk.CTkButton(self.sidebar_nav, text="⏱  Hẹn giờ hệ thống", fg_color="transparent", command=lambda: self.select_frame("timer"), **btn_kwargs)
        self.btn_tab_timer.grid(row=2, column=0, padx=10, pady=3, sticky="ew")
        self.btn_tab_apps = ctk.CTkButton(self.sidebar_nav, text="🧹  Ứng dụng đang chạy", fg_color="transparent", command=lambda: self.select_frame("apps"), **btn_kwargs)
        self.btn_tab_apps.grid(row=3, column=0, padx=10, pady=3, sticky="ew")
        self.btn_tab_block = ctk.CTkButton(self.sidebar_nav, text="🚫  Chặn ứng dụng", fg_color="transparent", command=lambda: self.select_frame("block"), **btn_kwargs)
        self.btn_tab_block.grid(row=4, column=0, padx=10, pady=3, sticky="ew")
        self.btn_tab_workspace = ctk.CTkButton(self.sidebar_nav, text="🚀  Không gian làm việc", fg_color="transparent", command=lambda: self.select_frame("workspace"), **btn_kwargs)
        self.btn_tab_workspace.grid(row=5, column=0, padx=10, pady=3, sticky="ew")

        ctk.CTkLabel(self.sidebar_nav, text="THEO DÕI & TIỆN ÍCH", text_color="#858b96", font=ctk.CTkFont(size=10, weight="bold")).grid(row=6, column=0, padx=14, pady=(9, 1), sticky="w")
        self.btn_tab_monitor = ctk.CTkButton(self.sidebar_nav, text="📊  Giám sát máy tính", fg_color="transparent", command=lambda: self.select_frame("monitor"), **btn_kwargs)
        self.btn_tab_monitor.grid(row=7, column=0, padx=10, pady=3, sticky="ew")
        self.btn_tab_vip = ctk.CTkButton(self.sidebar_nav, text="🧰  Tiện ích nâng cao", fg_color="transparent", command=lambda: self.select_frame("vip"), **btn_kwargs)
        self.btn_tab_vip.grid(row=8, column=0, padx=10, pady=3, sticky="ew")

        ctk.CTkLabel(self.sidebar_nav, text="WINDOWS", text_color="#858b96", font=ctk.CTkFont(size=10, weight="bold")).grid(row=9, column=0, padx=14, pady=(9, 1), sticky="w")
        self.btn_tab_system = ctk.CTkButton(self.sidebar_nav, text="🛠  Công cụ & cài đặt", fg_color="transparent", command=lambda: self.select_frame("system"), **btn_kwargs)
        self.btn_tab_system.grid(row=10, column=0, padx=10, pady=3, sticky="ew")
        self.btn_tab_maintenance = ctk.CTkButton(self.sidebar_nav, text="🛡  Kiểm tra & bảo trì", fg_color="transparent", command=lambda: self.select_frame("maintenance"), **btn_kwargs)
        self.btn_tab_maintenance.grid(row=11, column=0, padx=10, pady=3, sticky="ew")

        self.sidebar_footer = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.sidebar_footer.grid(row=2, column=0, padx=12, pady=(0, 8), sticky="ew")
        self.sidebar_footer.grid_columnconfigure(0, weight=1)
        self.btn_hide_tray = ctk.CTkButton(self.sidebar_footer, text="Thu nhỏ xuống khay hệ thống", height=32, fg_color="#262b33", hover_color="#363e4a", command=self.hide_window)
        self.btn_hide_tray.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self.appearance_mode_menu = ctk.CTkOptionMenu(self.sidebar_footer, values=["Tối", "Sáng"], command=self.change_appearance_mode, fg_color="#2b2b2b", button_color="#3c3c3c")
        self.appearance_mode_menu.set("Tối")
        self.appearance_mode_menu.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        self.credit_label = ctk.CTkLabel(self.sidebar_footer, text="Tác giả: HaiDuong.hackato\nHỗ trợ phát triển: ChatGPT", text_color="#858b96", font=ctk.CTkFont(size=10), justify="left")
        self.credit_label.grid(row=2, column=0, sticky="w")

        self.lock_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.setup_lock_frame()
        self.home_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_home_frame()
        self.timer_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_timer_frame()
        self.apps_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.setup_apps_frame()
        self.block_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.setup_block_frame()
        self.workspace_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_workspace_frame()
        self.vip_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_vip_frame()
        self.monitor_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_monitor_frame()
        self.system_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_system_frame()
        self.maintenance_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.setup_maintenance_frame()

        self.load_state()
        self.update_profile_combo()
        self.update_hardware_monitor()
        self.init_usb_guard()
        self.refresh_ui_loop()
        self.process_ui_queue()
        
        threading.Thread(target=self.system_core_monitor_thread, daemon=True).start()

        self.show_lock_screen()

    def is_admin(self):
        try: return ctypes.windll.shell32.IsUserAnAdmin()
        except: return False

    def post_to_ui(self, callback):
        """Queue a callback so worker threads never touch Tk widgets directly."""
        self.ui_queue.put(callback)

    def process_ui_queue(self):
        try:
            while True:
                callback = self.ui_queue.get_nowait()
                try:
                    callback()
                except Exception as exc:
                    print(f"UI callback failed: {exc}")
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(50, self.process_ui_queue)

    def restart_as_admin(self):
        if self.is_admin():
            messagebox.showinfo("Thông báo", "Ứng dụng đã có sẵn quyền Admin rồi!")
            return
        try:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
            self.save_state()
            sys.exit() 
        except Exception: pass

    def speak(self, text):
        if HAS_TTS:
            def run_speech():
                try:
                    self.tts_engine.say(text)
                    self.tts_engine.runAndWait()
                except: pass
            threading.Thread(target=run_speech, daemon=True).start()

    # ==================== LOGIC BẢO MẬT & MÃ KHÔI PHỤC ====================
    def setup_lock_frame(self):
        box = ctk.CTkFrame(self.lock_frame, corner_radius=20, fg_color=("gray85", "#1e1e1e"))
        box.place(relx=0.5, rely=0.5, anchor="center")
        
        self.lbl_lock_title = ctk.CTkLabel(box, text="🔒 BẢO MẬT ỨNG DỤNG", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_lock_title.pack(pady=(35, 20), padx=50)
        
        # Ô nhập Pass 1
        self.entry_pwd = ctk.CTkEntry(box, show="*", placeholder_text="Nhập mật khẩu...", width=260, height=45, corner_radius=10, font=ctk.CTkFont(size=15))
        self.entry_pwd.pack(pady=10)
        self.entry_pwd.bind("<Return>", lambda e: self.check_password())
        
        # Ô nhập Pass 2 (Chỉ hiện khi tạo mới)
        self.entry_pwd_confirm = ctk.CTkEntry(box, show="*", placeholder_text="Xác nhận mật khẩu mới...", width=260, height=45, corner_radius=10, font=ctk.CTkFont(size=15))
        self.entry_pwd_confirm.bind("<Return>", lambda e: self.check_password())
        
        self.btn_unlock = ctk.CTkButton(box, text="MỞ KHÓA", command=self.check_password, width=260, height=45, corner_radius=10, font=ctk.CTkFont(size=15, weight="bold"))
        self.btn_unlock.pack(pady=(15, 10))
        
        self.btn_forgot = ctk.CTkButton(box, text="Quên mật khẩu? Nhập mã khôi phục", fg_color="transparent", hover_color="#333333", text_color="#00e5ff", font=ctk.CTkFont(size=13, underline=True), command=self.forgot_password)
        self.btn_forgot.pack(pady=(0, 25))

    def show_lock_screen(self):
        self.sidebar_frame.grid_remove()
        self.home_frame.grid_remove()
        self.timer_frame.grid_remove()
        self.apps_frame.grid_remove()
        self.block_frame.grid_remove()
        self.workspace_frame.grid_remove()
        self.vip_frame.grid_remove()
        self.monitor_frame.grid_remove()
        self.system_frame.grid_remove()
        self.maintenance_frame.grid_remove()
        
        self.lock_frame.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.entry_pwd.delete(0, 'end')
        self.entry_pwd_confirm.delete(0, 'end')

        if self.password_hash is None:
            self.lbl_lock_title.configure(text="🔒 TẠO MẬT KHẨU MỚI")
            # Ghi rõ ràng để tránh bị nhầm tưởng là hỏi mật khẩu cũ
            self.entry_pwd.configure(placeholder_text="Tạo mật khẩu mới...")
            self.entry_pwd_confirm.configure(placeholder_text="Xác nhận lại mật khẩu mới...")
            
            self.entry_pwd_confirm.pack(pady=10, after=self.entry_pwd)
            self.btn_unlock.configure(text="LƯU MẬT KHẨU MỚI")
            self.btn_forgot.pack_forget() 
        else:
            self.lbl_lock_title.configure(text="🔒 MỞ KHÓA ỨNG DỤNG")
            self.entry_pwd.configure(placeholder_text="Nhập mật khẩu để mở khóa...")
            self.entry_pwd_confirm.pack_forget()
            self.btn_unlock.configure(text="MỞ KHÓA")
            self.btn_forgot.pack(pady=(0, 25)) 
            
        self.entry_pwd.focus()

    def show_recovery_code_dialog(self, code):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Lưu Mã Khôi Phục")
        dialog.geometry("450x250")
        dialog.attributes("-topmost", True)
        dialog.grab_set() 

        lbl_warn = ctk.CTkLabel(dialog, text="⚠️ QUAN TRỌNG: LƯU LẠI MÃ NÀY", font=ctk.CTkFont(size=18, weight="bold"), text_color="#ffb300")
        lbl_warn.pack(pady=(20, 10))

        lbl_desc = ctk.CTkLabel(dialog, text="Nếu quên mật khẩu, bạn bắt buộc phải dùng mã này để mở khóa.\nHãy copy và cất giữ ở nơi an toàn!", font=ctk.CTkFont(size=13))
        lbl_desc.pack(pady=(0, 15))

        frame_copy = ctk.CTkFrame(dialog, fg_color="transparent")
        frame_copy.pack(pady=5)

        entry_code = ctk.CTkEntry(frame_copy, font=ctk.CTkFont(size=26, weight="bold"), width=150, justify="center", text_color="#00d2ff")
        entry_code.insert(0, code)
        entry_code.configure(state="readonly")
        entry_code.pack(side="left", padx=10)

        def copy_to_clipboard():
            self.clipboard_clear()
            self.clipboard_append(code)
            self.update() 
            messagebox.showinfo("Đã copy", "Đã sao chép mã khôi phục vào khay nhớ tạm!", parent=dialog)

        btn_copy = ctk.CTkButton(frame_copy, text="📋 Copy", width=80, fg_color="#6f42c1", hover_color="#59339d", command=copy_to_clipboard)
        btn_copy.pack(side="left", padx=5)

        btn_ok = ctk.CTkButton(dialog, text="Đã Lưu & Tiếp Tục", width=200, fg_color="#28a745", hover_color="#218838", command=dialog.destroy)
        btn_ok.pack(pady=20)

    def check_password(self):
        pwd = self.entry_pwd.get()
        if self.password_hash is None:
            confirm = self.entry_pwd_confirm.get()
            if pwd == "": return messagebox.showerror("Lỗi", "Mật khẩu không được để trống!")
            if pwd != confirm: return messagebox.showerror("Lỗi", "Mật khẩu xác nhận không khớp!")
            
            raw_recovery = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            
            self.password_hash = hashlib.sha256(pwd.encode()).hexdigest()
            self.recovery_hash = hashlib.sha256(raw_recovery.encode()).hexdigest()
            self.save_state()
            
            self.unlock_app()
            self.show_recovery_code_dialog(raw_recovery)
        else:
            if hashlib.sha256(pwd.encode()).hexdigest() == self.password_hash: self.unlock_app()
            else:
                messagebox.showerror("Từ chối", "Sai mật khẩu! Vui lòng thử lại.")
                self.entry_pwd.delete(0, 'end')

    def forgot_password(self):
        dialog = ctk.CTkInputDialog(text="Vui lòng nhập Mã Khôi Phục 6 ký tự của bạn:", title="Khôi phục mật khẩu")
        code = dialog.get_input()
        if code:
            code = code.upper().strip() 
            if self.recovery_hash and hashlib.sha256(code.encode()).hexdigest() == self.recovery_hash:
                messagebox.showinfo("Thành công", "Mã khôi phục chính xác! Hãy thiết lập lại mật khẩu mới.")
                self.password_hash = None
                self.recovery_hash = None
                self.save_state()
                self.show_lock_screen()
            else: messagebox.showerror("Lỗi", "Mã khôi phục không chính xác!")

    def unlock_app(self):
        self.lock_frame.grid_forget()
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.select_frame("home")
        self.toggle_topmost() 

    def prompt_old_password(self, callback_success=None):
        if self.password_hash is None:
            if callback_success: callback_success()
            else: self.show_lock_screen()
            return
            
        dialog = ctk.CTkToplevel(self)
        dialog.title("Xác thực")
        dialog.geometry("350x200")
        dialog.attributes("-topmost", True)
        dialog.grab_set() 
        ctk.CTkLabel(dialog, text="Vui lòng nhập MẬT KHẨU CŨ để xác nhận:", font=ctk.CTkFont(weight="bold")).pack(pady=(20,10))
        entry = ctk.CTkEntry(dialog, show="*", width=200, placeholder_text="Nhập mật khẩu cũ...")
        entry.pack(pady=10)
        entry.focus()

        def check(event=None):
            pwd = entry.get()
            if hashlib.sha256(pwd.encode()).hexdigest() == self.password_hash:
                dialog.destroy()
                if callback_success:
                    callback_success()
                else:
                    self.password_hash = None
                    self.recovery_hash = None 
                    self.save_state()
                    self.show_lock_screen()
                    messagebox.showinfo("Thông báo", "Xác thực thành công. Vui lòng thiết lập mật khẩu mới.")
            else:
                messagebox.showerror("Lỗi", "Mật khẩu cũ không chính xác!")
                dialog.attributes("-topmost", True) 

        entry.bind("<Return>", check)
        ctk.CTkButton(dialog, text="Xác nhận", command=check).pack(pady=10)

    def save_state(self):
        state = {
            "password_hash": self.password_hash,
            "recovery_hash": self.recovery_hash, 
            "timer": {},
            "blocked_apps": self.blocked_apps,
            "scheduled_kills": self.scheduled_kills,
            "focus_profiles": self.focus_profiles,
            "workspace_apps": self.workspace_apps,
            "auto_env": self.auto_env,
            "autostart": self.switch_autostart.get() == 1 if hasattr(self, 'switch_autostart') else False,
            "topmost": self.switch_topmost.get() == 1 if hasattr(self, 'switch_topmost') else False,
            "game_booster": self.switch_game_booster.get() == 1 if hasattr(self, 'switch_game_booster') else False,
            "usb_guard": self.switch_usb_guard.get() == 1 if hasattr(self, 'switch_usb_guard') else False,
            "activity_logger": self.switch_logger.get() == 1 if hasattr(self, 'switch_logger') else False
        }
        if not self.is_cancelled and hasattr(self, 'target_timer_end') and self.target_timer_end > time.time():
            state["timer"] = {
                "active": True,
                "end_time": self.target_timer_end,
                "action": self.action_var.get(),
                "clean": self.chk_clean_var.get(),
                "sound": self.chk_sound_var.get(),
                "popup": self.chk_popup_var.get(),
                "awake": self.chk_awake_var.get(),
                "force": self.chk_force_var.get(),
                "auto_ram": self.chk_ram_var.get(),
                "voice": self.chk_voice_var.get() if hasattr(self, 'chk_voice_var') else False
            }
        else:
            state["timer"] = {"active": False}
        try:
            temp_path = DATA_FILE + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            os.replace(temp_path, DATA_FILE)
        except Exception as exc:
            print(f"Could not save settings: {exc}")

    def load_state(self):
        if not os.path.exists(DATA_FILE): return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f: state = json.load(f)
            self.password_hash = state.get("password_hash")
            self.recovery_hash = state.get("recovery_hash") 
            
            if state.get("autostart") and hasattr(self, 'switch_autostart'):
                self.switch_autostart.select()
                self.toggle_autostart()
            if state.get("topmost") and hasattr(self, 'switch_topmost'):
                self.switch_topmost.select()
                self.toggle_topmost()

            if state.get("game_booster") and hasattr(self, 'switch_game_booster'):
                self.switch_game_booster.select()
                self.game_booster_active = True
            if state.get("usb_guard") and hasattr(self, 'switch_usb_guard'):
                self.switch_usb_guard.select()
                self.usb_guard_active = True
            if state.get("activity_logger") and hasattr(self, 'switch_logger'):
                self.switch_logger.select()
                self.activity_logging_active = True
                
            self.focus_profiles = state.get("focus_profiles", {})
            self.workspace_apps = state.get("workspace_apps", [])
            
            if "auto_env" in state:
                self.auto_env = state["auto_env"]
                if hasattr(self, 'chk_auto_env'):
                    if self.auto_env["active"]: self.chk_auto_env.select()
                    self.entry_env_time.delete(0, 'end')
                    self.entry_env_time.insert(0, self.auto_env["time"])
                    self.slider_env_bright.set(self.auto_env["bright"])
                    self.slider_env_vol.set(self.auto_env["vol"])
                
            current_time = time.time()
            if "blocked_apps" in state:
                for app, data in state["blocked_apps"].items():
                    if data["end_time"] > current_time: self.blocked_apps[app] = data
            if "scheduled_kills" in state:
                for app, end_time in state["scheduled_kills"].items():
                    if end_time > current_time: self.scheduled_kills[app] = end_time
            if "timer" in state and state["timer"].get("active"):
                end_time = state["timer"]["end_time"]
                if end_time > current_time:
                    remaining_sec = max(1, int(end_time - current_time))
                    self.target_timer_end = end_time
                    self.action_var.set(state["timer"]["action"])
                    self.chk_clean_var.set(state["timer"].get("clean", False))
                    self.chk_awake_var.set(state["timer"].get("awake", True))
                    self.chk_sound_var.set(state["timer"].get("sound", True))
                    self.chk_popup_var.set(state["timer"].get("popup", True))
                    self.chk_force_var.set(state["timer"].get("force", False))
                    self.chk_ram_var.set(state["timer"].get("auto_ram", False))
                    if hasattr(self, 'chk_voice_var'):
                        self.chk_voice_var.set(state["timer"].get("voice", False))
                        
                    self.btn_start.configure(state="disabled")
                    self.btn_cancel.configure(state="normal")
                    timer_options = self.timer_options_snapshot()
                    threading.Thread(target=self.execute_task, args=(remaining_sec, state["timer"]["action"], timer_options), daemon=True).start()
        except Exception as exc:
            print(f"Could not load settings: {exc}")

    def toggle_autostart(self):
        enable = self.switch_autostart.get() == 1
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
            if enable:
                if getattr(sys, "frozen", False):
                    app_path = f'"{sys.executable}"'
                else:
                    app_path = f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'
                winreg.SetValueEx(key, "PCMasterHub", 0, winreg.REG_SZ, app_path)
            else:
                try: winreg.DeleteValue(key, "PCMasterHub")
                except: pass
            winreg.CloseKey(key)
            self.save_state()
        except Exception: pass

    def create_default_icon(self):
        image = Image.new('RGB', (64, 64), color=(40, 40, 40))
        draw = ImageDraw.Draw(image)
        draw.rectangle((16, 16, 48, 48), fill=(40, 167, 69))
        return image

    def on_close_requested(self):
        result = messagebox.askyesnocancel(
            "Đóng PC MASTER",
            "Bạn muốn thoát hẳn ứng dụng không?\n\n"
            "Chọn Có để thoát hoàn toàn.\n"
            "Chọn Không để thu nhỏ xuống khay hệ thống.\n"
            "Chọn Hủy để quay lại ứng dụng.",
            parent=self
        )
        if result is True:
            self.quit_app()
        elif result is False:
            self.hide_window()

    def quit_app(self):
        try:
            self.save_state()
        except Exception:
            pass
        icon = getattr(self, "tray_icon", None)
        if icon:
            try:
                icon.stop()
            except Exception:
                pass
        self.quit()
        self.destroy()
        os._exit(0)

    def hide_window(self):
        self.withdraw()
        try: image = Image.open("icon.ico")
        except: image = self.create_default_icon()
        menu = pystray.Menu(pystray.MenuItem('Mở Giao Diện', self.show_window_action), pystray.MenuItem('Thoát Hoàn Toàn', self.quit_window_action))
        self.tray_icon = pystray.Icon("PCMaster", image, "Quản Lý PC", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def show_window_action(self, icon, item):
        icon.stop()
        self.after(0, self.restore_and_lock)

    def restore_and_lock(self):
        self.deiconify()
        self.toggle_topmost() 
        self.show_lock_screen() 

    def quit_window_action(self, icon, item):
        self.quit_app()

    # ==================== TRANG VIP PRO (ĐÃ SỬA ĐỔI) ====================
    def setup_vip_frame(self):
        ctk.CTkLabel(self.vip_frame, text="👑 Tính Năng Độc Quyền VIP PRO", font=ctk.CTkFont(size=24, weight="bold"), text_color="#ffcc00").pack(pady=(15, 10), anchor="w", padx=20)
        
        # --- BẢNG ĐIỀU KHIỂN ÉP TẮT NGẦM MỚI ---
        panic_card = ctk.CTkFrame(self.vip_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"), border_width=1, border_color="#ff4d4d")
        panic_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(panic_card, text="🚨 Quản Lý & Ép Tắt Ứng Dụng Ngầm", font=ctk.CTkFont(size=16, weight="bold"), text_color="#ff4d4d").pack(pady=(15, 5), anchor="w", padx=20)
        ctk.CTkLabel(panic_card, text="Quét và chọn danh sách các tiến trình ngầm không cần thiết để ép đóng.", justify="left", text_color="#aaaaaa").pack(anchor="w", padx=20, pady=(0, 10))
        
        row_panic = ctk.CTkFrame(panic_card, fg_color="transparent")
        row_panic.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkButton(row_panic, text="🔄 Quét App Ngầm", width=120, height=35, command=self.load_panic_apps).pack(side="left", padx=(0, 10))
        ctk.CTkButton(row_panic, text="🔥 TẮT CÁC APP ĐÃ CHỌN", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#dc3545", hover_color="#c82333", command=self.kill_selected_panic_apps).pack(side="left")
        
        self.scrollable_panic_list = ctk.CTkScrollableFrame(panic_card, height=180, fg_color="#141414")
        self.scrollable_panic_list.pack(fill="x", padx=20, pady=(0, 15))
        self.panic_check_vars = {}
        # ----------------------------------------

        game_card = ctk.CTkFrame(self.vip_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"), border_width=1, border_color="#ffcc00")
        game_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(game_card, text="🚀 Tự Động Tối Ưu Hóa Trò Chơi (Game Booster)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        ctk.CTkLabel(game_card, text="Tự động phát hiện khi bạn mở game nặng, dọn dẹp RAM, tắt ứng dụng nền\nvà tối đa hóa sức mạnh CPU cho game.", justify="left", text_color="#aaaaaa").pack(anchor="w", padx=20, pady=(0, 10))
        self.switch_game_booster = ctk.CTkSwitch(game_card, text="Bật Game Booster Tự Động", command=self.toggle_vip_features, progress_color="#ffcc00", font=ctk.CTkFont(weight="bold"))
        self.switch_game_booster.pack(anchor="w", padx=20, pady=(0, 15))

        usb_card = ctk.CTkFrame(self.vip_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"), border_width=1, border_color="#ffcc00")
        usb_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(usb_card, text="🛡️ Chống Cắm USB / Ổ Cứng Lạ (USB Guard)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        ctk.CTkLabel(usb_card, text="Nếu ai đó cắm USB lạ vào máy bạn lúc vắng, máy sẽ tự động Khóa Màn Hình\n(Win+L) lập tức để chống lấy cắp dữ liệu.", justify="left", text_color="#aaaaaa").pack(anchor="w", padx=20, pady=(0, 10))
        self.switch_usb_guard = ctk.CTkSwitch(usb_card, text="Bật Chế Độ Cảnh Vệ USB", command=self.toggle_vip_features, progress_color="#ffcc00", font=ctk.CTkFont(weight="bold"))
        self.switch_usb_guard.pack(anchor="w", padx=20, pady=(0, 15))

        log_card = ctk.CTkFrame(self.vip_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"), border_width=1, border_color="#ffcc00")
        log_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(log_card, text="📸 Ghi Nhật Ký Hoạt Động (Activity Logger)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        ctk.CTkLabel(log_card, text="Âm thầm theo dõi và ghi lại thời gian mở của mọi ứng dụng trên máy.\nCực kỳ hữu ích để quản lý việc sử dụng máy tính của con cái.", justify="left", text_color="#aaaaaa").pack(anchor="w", padx=20, pady=(0, 10))
        
        row_log = ctk.CTkFrame(log_card, fg_color="transparent")
        row_log.pack(fill="x", padx=20, pady=(0, 15))
        self.switch_logger = ctk.CTkSwitch(row_log, text="Bật Ghi Log", command=self.toggle_vip_features, progress_color="#ffcc00", font=ctk.CTkFont(weight="bold"))
        self.switch_logger.pack(side="left")
        ctk.CTkButton(row_log, text="📄 Mở File Log Xem Ngay", fg_color="#17a2b8", command=lambda: os.system(f"start notepad {LOG_FILE}")).pack(side="right")

    def load_panic_apps(self):
        for widget in self.scrollable_panic_list.winfo_children(): widget.destroy()
        self.panic_check_vars.clear()
        
        safe_list = [
            'explorer.exe', 'svchost.exe', 'system', 'system idle process', 
            'csrss.exe', 'wininit.exe', 'services.exe', 'lsass.exe', 'smss.exe', 
            'winlogon.exe', 'dwm.exe', 'spoolsv.exe', 'taskmgr.exe', 'searchapp.exe',
            'ctfmon.exe', 'conhost.exe', 'sihost.exe', 'fontdrvhost.exe', 'widgets.exe',
            os.path.basename(sys.executable).lower()
        ]
        
        try: current_user = psutil.Process().username()
        except: current_user = None

        apps_found = {}
        for proc in psutil.process_iter(['name', 'username']):
            try:
                name = proc.info['name']
                uname = proc.info['username']
                if name and (current_user is None or uname == current_user):
                    name_lower = name.lower()
                    if name_lower not in safe_list:
                        apps_found[name] = apps_found.get(name, 0) + 1
            except: pass

        if not apps_found:
            ctk.CTkLabel(self.scrollable_panic_list, text="Không có tiến trình ngầm nào đáng ngờ.", text_color="gray").pack(pady=20)
            return

        for app_name in sorted(apps_found.keys()):
            var = ctk.BooleanVar(value=False)
            self.panic_check_vars[app_name] = var
            f = ctk.CTkFrame(self.scrollable_panic_list, fg_color="transparent")
            f.pack(fill="x", pady=2)
            chk = ctk.CTkCheckBox(f, text=f"{app_name} (Đang chạy {apps_found[app_name]} luồng ngầm)", variable=var, font=ctk.CTkFont(size=14))
            chk.pack(side="left", pady=4, padx=10)

    def kill_selected_panic_apps(self):
        if not self.is_admin():
            messagebox.showwarning("Cảnh báo", "Bạn chưa cấp quyền Administrator! Một số ứng dụng hệ thống có thể từ chối lệnh đóng.")
        
        apps_to_kill = [app for app, var in self.panic_check_vars.items() if var.get()]
        if not apps_to_kill:
            return messagebox.showwarning("Chú ý", "Vui lòng tích chọn ít nhất 1 ứng dụng trong bảng để tắt!")
            
        killed = 0
        for app in apps_to_kill:
            killed += self.terminate_processes_by_name(app)
            
        messagebox.showinfo("Thành công", f"Đã gửi lệnh tiêu diệt {killed} cụm phần mềm!")
        self.load_panic_apps()
        if hasattr(self, 'apps_frame') and self.apps_frame.winfo_ismapped(): 
            self.load_running_apps()

    def toggle_vip_features(self):
        self.game_booster_active = self.switch_game_booster.get() == 1
        self.usb_guard_active = self.switch_usb_guard.get() == 1
        self.activity_logging_active = self.switch_logger.get() == 1
        self.save_state()

    def init_usb_guard(self):
        try: self.known_drives = {d.device for d in psutil.disk_partitions()}
        except: pass

    # ==================== TRANG HẸN GIỜ HỆ THỐNG ====================
    def setup_home_frame(self):
        ctk.CTkLabel(self.home_frame, text="Tổng quan", font=ctk.CTkFont(size=28, weight="bold")).pack(anchor="w", padx=24, pady=(24, 4))
        ctk.CTkLabel(self.home_frame, text="Các công cụ thường dùng và trạng thái máy tính ở một nơi.", text_color="#9aa3ad", font=ctk.CTkFont(size=14)).pack(anchor="w", padx=24, pady=(0, 14))

        status_card = ctk.CTkFrame(self.home_frame, corner_radius=14, fg_color=("#e8f3fb", "#172635"), border_width=1, border_color="#245171")
        status_card.pack(fill="x", padx=24, pady=(0, 16))
        ctk.CTkLabel(status_card, text="Tình trạng hiện tại", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=16, pady=(12, 2))
        self.lbl_home_status = ctk.CTkLabel(status_card, text="Đang đọc thông tin hệ thống…", text_color="#aab8c5", font=ctk.CTkFont(size=13))
        self.lbl_home_status.pack(anchor="w", padx=16, pady=(0, 12))

        ctk.CTkLabel(self.home_frame, text="Lối tắt", font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", padx=24, pady=(2, 8))
        shortcut_grid = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        shortcut_grid.pack(fill="x", padx=18)
        shortcut_grid.grid_columnconfigure((0, 1), weight=1)
        shortcuts = [
            ("Hẹn giờ hệ thống", "Lên lịch tắt máy, khởi động lại hoặc ngủ đông.", "timer", "#1683b8"),
            ("Ứng dụng đang chạy", "Xem mức sử dụng và đóng hoặc đặt lịch đóng app.", "apps", "#1683b8"),
            ("Không gian làm việc", "Mở nhóm ứng dụng và áp dụng thiết lập quen dùng.", "workspace", "#6f42c1"),
            ("Giám sát máy tính", "Theo dõi CPU, RAM, pin, mạng và ổ đĩa.", "monitor", "#1683b8"),
        ]
        for index, (title, description, target, color) in enumerate(shortcuts):
            card = ctk.CTkFrame(shortcut_grid, corner_radius=12, fg_color=("#f1f3f5", "#1d2228"))
            card.grid(row=index // 2, column=index % 2, padx=6, pady=6, sticky="nsew")
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=14, pady=(12, 3))
            ctk.CTkLabel(card, text=description, justify="left", wraplength=310, text_color="#aab0b8").pack(anchor="w", padx=14, pady=(0, 8))
            ctk.CTkButton(card, text="Mở công cụ", height=32, fg_color=color, command=lambda name=target: self.select_frame(name)).pack(anchor="w", padx=14, pady=(0, 12))

        note_card = ctk.CTkFrame(self.home_frame, corner_radius=12, fg_color=("#f6f4e8", "#29271d"))
        note_card.pack(fill="x", padx=24, pady=(14, 18))
        ctk.CTkLabel(note_card, text="Lưu ý", font=ctk.CTkFont(size=14, weight="bold"), text_color="#e6b94f").pack(anchor="w", padx=15, pady=(10, 2))
        ctk.CTkLabel(note_card, text="Một số thao tác Windows cần quyền quản trị. Hãy lưu công việc trước khi dùng hẹn giờ tắt máy hoặc công cụ bảo trì.", justify="left", wraplength=700, text_color="#c3c0b3").pack(anchor="w", padx=15, pady=(0, 12))

    def setup_timer_frame(self):
        ctk.CTkLabel(self.timer_frame, text="⏱️ Hẹn Giờ Hệ Thống", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        
        action_card = ctk.CTkFrame(self.timer_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        action_card.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(action_card, text="1. Chọn Hành Động", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(15, 5))
        
        grid_action = ctk.CTkFrame(action_card, fg_color="transparent")
        grid_action.pack(fill="x", padx=15, pady=5)
        self.action_var = ctk.StringVar(value="shutdown")
        ctk.CTkRadioButton(grid_action, text="Tắt máy", variable=self.action_var, value="shutdown").grid(row=0, column=0, padx=10, pady=8, sticky="w")
        ctk.CTkRadioButton(grid_action, text="Khởi động lại", variable=self.action_var, value="restart").grid(row=0, column=1, padx=10, pady=8, sticky="w")
        ctk.CTkRadioButton(grid_action, text="Ngủ đông", variable=self.action_var, value="hibernate").grid(row=0, column=2, padx=10, pady=8, sticky="w")
        ctk.CTkRadioButton(grid_action, text="Tắt màn hình", variable=self.action_var, value="screen_off").grid(row=1, column=0, padx=10, pady=8, sticky="w")
        ctk.CTkRadioButton(grid_action, text="Ngắt Internet", variable=self.action_var, value="disable_net", text_color="#ff4d4d").grid(row=1, column=1, padx=10, pady=8, sticky="w")

        opt_card = ctk.CTkFrame(self.timer_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        opt_card.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(opt_card, text="2. Tùy Chọn Bổ Sung", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(15, 5))
        
        grid_opt = ctk.CTkFrame(opt_card, fg_color="transparent")
        grid_opt.pack(fill="x", padx=15, pady=5)
        self.chk_awake_var = ctk.BooleanVar(value=True) 
        self.chk_clean_var = ctk.BooleanVar(value=False)
        self.chk_ram_var = ctk.BooleanVar(value=False) 
        self.chk_sound_var = ctk.BooleanVar(value=True) 
        self.chk_popup_var = ctk.BooleanVar(value=True) 
        self.chk_force_var = ctk.BooleanVar(value=False) 
        self.chk_voice_var = ctk.BooleanVar(value=False) 
        
        ctk.CTkCheckBox(grid_opt, text="☕ Chống máy tự ngủ", variable=self.chk_awake_var).grid(row=0, column=0, padx=10, pady=8, sticky="w")
        ctk.CTkCheckBox(grid_opt, text="🧹 Tự dọn rác (Temp)", variable=self.chk_clean_var).grid(row=0, column=1, padx=10, pady=8, sticky="w")
        ctk.CTkCheckBox(grid_opt, text="🚀 Tối ưu RAM", variable=self.chk_ram_var).grid(row=0, column=2, padx=10, pady=8, sticky="w")
        
        ctk.CTkCheckBox(grid_opt, text="🔔 Hú còi 15s cuối", variable=self.chk_sound_var, text_color="#ffcc00").grid(row=1, column=0, padx=10, pady=8, sticky="w")
        ctk.CTkCheckBox(grid_opt, text="⚠️ Hỏi Hủy", variable=self.chk_popup_var, text_color="#ffcc00").grid(row=1, column=1, padx=10, pady=8, sticky="w")
        ctk.CTkCheckBox(grid_opt, text="⚡ Ép đóng App", variable=self.chk_force_var, text_color="#ff4d4d").grid(row=1, column=2, padx=10, pady=8, sticky="w")
        
        if HAS_TTS:
            ctk.CTkCheckBox(grid_opt, text="🗣️ Đọc Cảnh báo bằng Giọng nói", variable=self.chk_voice_var, text_color="#00e5ff").grid(row=2, column=0, columnspan=2, padx=10, pady=(8, 15), sticky="w")

        time_card = ctk.CTkFrame(self.timer_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        time_card.pack(fill="x", padx=20, pady=5)
        
        self.tabview_time = ctk.CTkTabview(time_card, height=170, fg_color="transparent")
        self.tabview_time.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabview_time.add("Đếm Ngược")
        self.tabview_time.add("Giờ Thực Tế")
        self.tabview_time.add("Tắt Thông Minh")

        tab_countdown = self.tabview_time.tab("Đếm Ngược")
        self.entry_time = ctk.CTkEntry(tab_countdown, width=140, height=40, justify="center", font=ctk.CTkFont(size=16), corner_radius=10)
        self.entry_time.pack(side="left", padx=(80, 15), pady=15)
        self.unit_var = ctk.StringVar(value="Phút")
        self.combo_unit = ctk.CTkOptionMenu(tab_countdown, values=["Giây", "Phút", "Giờ"], variable=self.unit_var, width=120, height=40, corner_radius=10)
        self.combo_unit.pack(side="left", pady=15)

        tab_exact = self.tabview_time.tab("Giờ Thực Tế")
        ctk.CTkLabel(tab_exact, text="Nhập mốc giờ:", font=ctk.CTkFont(size=15)).pack(side="left", padx=(70, 15), pady=15)
        self.entry_exact = ctk.CTkEntry(tab_exact, width=180, height=40, justify="center", font=ctk.CTkFont(size=16), placeholder_text="Ví dụ: 0103", corner_radius=10)
        self.entry_exact.pack(side="left", pady=15)

        tab_smart = self.tabview_time.tab("Tắt Thông Minh")
        top_smart = ctk.CTkFrame(tab_smart, fg_color="transparent")
        top_smart.pack(fill="x", pady=(5, 0))
        ctk.CTkButton(top_smart, text="🔄 Tải Danh Sách", width=110, height=30, command=self.load_smart_apps).pack(side="left", padx=(0,10))
        self.entry_search_smart = ctk.CTkEntry(top_smart, placeholder_text="🔍 Gõ tên ứng dụng...", height=30)
        self.entry_search_smart.pack(side="left", fill="x", expand=True)
        self.entry_search_smart.bind("<KeyRelease>", self.filter_smart_apps)

        self.lbl_smart_selected = ctk.CTkLabel(tab_smart, text="Mục tiêu hiện tại: Chưa chọn", font=ctk.CTkFont(weight="bold"), text_color="#ffcc00")
        self.lbl_smart_selected.pack(pady=5)
        self.scrollable_smart_list = ctk.CTkScrollableFrame(tab_smart, height=80, fg_color="transparent")
        self.scrollable_smart_list.pack(fill="both", expand=True, pady=5)

        ctrl_frame = ctk.CTkFrame(self.timer_frame, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=20, pady=10)
        self.btn_start = ctk.CTkButton(ctrl_frame, text="▶ BẮT ĐẦU", width=150, height=45, corner_radius=12, font=ctk.CTkFont(size=15, weight="bold"), fg_color="#28a745", hover_color="#218838", command=self.start_timer)
        self.btn_start.pack(side="left", padx=10)
        self.btn_cancel = ctk.CTkButton(ctrl_frame, text="⏹ HỦY LỆNH", width=150, height=45, corner_radius=12, font=ctk.CTkFont(size=15, weight="bold"), fg_color="#dc3545", hover_color="#c82333", state="disabled", command=self.cancel_timer)
        self.btn_cancel.pack(side="left", padx=10)

        status_frame = ctk.CTkFrame(self.timer_frame, fg_color="transparent")
        status_frame.pack(fill="x", padx=20, pady=5)
        self.lbl_status = ctk.CTkLabel(status_frame, text="Trạng thái: Sẵn sàng", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_status.pack(pady=5)
        self.progress_bar = ctk.CTkProgressBar(status_frame, width=450, height=15)
        self.progress_bar.pack(pady=5)
        self.progress_bar.set(0)

    def load_smart_apps(self):
        apps = set()
        for proc in psutil.process_iter(['name', 'exe']):
            try:
                name = proc.info['name']
                if name and "windows\\" not in (proc.info.get('exe') or "").lower():
                    if name.lower() not in ['explorer.exe']: apps.add(name)
            except: pass
        self.all_smart_apps = sorted(list(apps))
        self.filter_smart_apps()

    def filter_smart_apps(self, event=None):
        query = self.entry_search_smart.get().lower()
        for widget in self.scrollable_smart_list.winfo_children(): widget.destroy()
        for app in self.all_smart_apps:
            if app.lower().startswith(query):
                f = ctk.CTkFrame(self.scrollable_smart_list)
                f.pack(fill="x", pady=2)
                ctk.CTkLabel(f, text=app, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=5)
                ctk.CTkButton(f, text="Chọn", width=60, height=28, fg_color="#17a2b8", command=lambda a=app: self.select_smart_app(a)).pack(side="right", padx=10, pady=5)
                
    def select_smart_app(self, app_name):
        self.smart_shutdown_app = app_name
        self.lbl_smart_selected.configure(text=f"Mục tiêu hiện tại: {app_name}", text_color="#28a745")

    def show_15s_warning(self):
        self.warn_win = ctk.CTkToplevel(self)
        self.warn_win.title("CẢNH BÁO HỆ THỐNG")
        self.warn_win.geometry("450x200")
        self.warn_win.attributes("-topmost", True)
        ctk.CTkLabel(self.warn_win, text="CẢNH BÁO!", font=ctk.CTkFont(size=24, weight="bold"), text_color="#ff4d4d").pack(pady=(20, 5))
        ctk.CTkLabel(self.warn_win, text="Lệnh hệ thống sẽ thực thi trong 15 giây nữa. Bạn có muốn hủy?", font=ctk.CTkFont(size=14)).pack(pady=10)
        def abort_from_popup():
            self.cancel_timer()
            self.warn_win.destroy()
        ctk.CTkButton(self.warn_win, text="HỦY LỆNH NGAY LẬP TỨC", width=250, height=45, corner_radius=10, font=ctk.CTkFont(weight="bold"), fg_color="#dc3545", hover_color="#c82333", command=abort_from_popup).pack(pady=10)

    def timer_options_snapshot(self):
        return {
            "awake": self.chk_awake_var.get(),
            "clean": self.chk_clean_var.get(),
            "ram": self.chk_ram_var.get(),
            "sound": self.chk_sound_var.get(),
            "popup": self.chk_popup_var.get(),
            "force": self.chk_force_var.get(),
            "voice": self.chk_voice_var.get() if hasattr(self, "chk_voice_var") else False,
        }

    def execute_task(self, total_seconds, action, options=None):
        options = options or {}
        self.is_cancelled = False
        current_seconds = total_seconds
        if options.get("awake", True): ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        
        while current_seconds > 0:
            if self.is_cancelled:
                self.post_to_ui(lambda: self.lbl_status.configure(text="Trạng thái: Đã hủy lệnh", text_color="#17a2b8"))
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
                self.post_to_ui(self.reset_timer_ui)
                self.post_to_ui(self.save_state)
                return
            
            progress = 1 - (current_seconds / total_seconds)
            self.post_to_ui(lambda p=progress: self.progress_bar.set(p))
            hrs, remainder = divmod(current_seconds, 3600)
            mins, secs = divmod(remainder, 60)
            self.post_to_ui(lambda text=f"Đếm ngược: {int(hrs):02d}:{int(mins):02d}:{int(secs):02d}": self.lbl_status.configure(text=text, text_color="#ffcc00"))
            
            if options.get("ram", False) and current_seconds % 60 == 0: self.optimize_ram(silent=True)
            if current_seconds == 16 and options.get("voice", False): self.speak("Cảnh báo, máy tính sẽ thực thi lệnh trong mười lăm giây nữa.")
            if current_seconds == 15 and options.get("popup", True): self.post_to_ui(self.show_15s_warning)
            if current_seconds <= 15 and options.get("sound", True): winsound.Beep(1200, 300)
            
            time.sleep(1)
            current_seconds -= 1
            
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        self.post_to_ui(lambda: self.progress_bar.set(1))
        self.post_to_ui(lambda: self.lbl_status.configure(text="Đang thực thi lệnh...", text_color="#ff4d4d"))
        
        if options.get("clean", False): self.clean_temp_files(silent=True)
        self.post_to_ui(self.save_state)

        force_flag = " /f" if options.get("force", False) else ""
        if action == "shutdown": os.system(f"shutdown /s{force_flag} /t 0")
        elif action == "restart": os.system(f"shutdown /r{force_flag} /t 0")
        elif action == "hibernate": os.system("shutdown /h")
        elif action == "screen_off": 
            ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
            self.post_to_ui(self.reset_timer_ui)
        elif action == "disable_net":
            os.system("ipconfig /release")
            self.post_to_ui(lambda: messagebox.showwarning("Đã Cắt Mạng", "Kết nối Internet đã bị ngắt theo lệnh hẹn giờ!"))
            self.post_to_ui(self.reset_timer_ui)

    def launch_smart_shutdown_task(self):
        action = self.action_var.get()
        options = self.timer_options_snapshot()
        threading.Thread(target=self.execute_task, args=(15, action, options), daemon=True).start()

    def start_timer(self):
        mode = self.tabview_time.get()
        self.smart_shutdown_active = False 

        if mode == "Đếm Ngược":
            try:
                value = float(self.entry_time.get())
                if value <= 0: raise ValueError
                unit = self.unit_var.get()
                if unit == "Giây": self.total_time = max(1, int(value))
                elif unit == "Phút": self.total_time = max(1, int(value * 60))
                elif unit == "Giờ": self.total_time = max(1, int(value * 3600))
            except:
                return messagebox.showerror("Lỗi", "Vui lòng nhập số hợp lệ lớn hơn 0.")
        elif mode == "Giờ Thực Tế":
            try:
                time_str = self.entry_exact.get()
                digits = "".join(filter(str.isdigit, time_str))
                if not digits: raise ValueError
                h, m, s = 0, 0, 0
                if len(digits) <= 2: h = int(digits)
                elif len(digits) == 3: h, m = int(digits[0]), int(digits[1:3])
                elif len(digits) == 4: h, m = int(digits[0:2]), int(digits[2:4])
                elif len(digits) == 5: h, m, s = int(digits[0]), int(digits[1:3]), int(digits[3:5])
                elif len(digits) == 6: h, m, s = int(digits[0:2]), int(digits[2:4]), int(digits[4:6])
                else: raise ValueError
                
                target_time = datetime.strptime(f"{h:02d}:{m:02d}:{s:02d}", "%H:%M:%S").time()
                now = datetime.now()
                target_dt = datetime.combine(now.date(), target_time)
                if target_dt < now: target_dt += timedelta(days=1)
                formatted_time = target_dt.strftime("%H:%M:%S")
                if not messagebox.askyesno("Xác nhận", f"Hệ thống sẽ thực thi lệnh vào lúc:\n\n👉 {formatted_time}\n\nBạn có chắc chắn muốn bắt đầu?"): return 
                self.total_time = int((target_dt - now).total_seconds())
            except:
                return messagebox.showerror("Lỗi Nhập Liệu", "Vui lòng nhập đúng định dạng!\nVí dụ: 0103 (cho 1h 03 phút)")
        elif mode == "Tắt Thông Minh":
            if not self.smart_shutdown_app: return messagebox.showwarning("Cảnh báo", "Vui lòng chọn 1 ứng dụng trong danh sách!")
            self.smart_shutdown_active = True
            self.btn_start.configure(state="disabled")
            self.btn_cancel.configure(state="normal")
            self.lbl_status.configure(text=f"Đang chờ ứng dụng {self.smart_shutdown_app} đóng...", text_color="#ffcc00")
            return 

        action = self.action_var.get()
        self.btn_start.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.target_timer_end = time.time() + self.total_time
        self.save_state()
        timer_options = self.timer_options_snapshot()
        threading.Thread(target=self.execute_task, args=(self.total_time, action, timer_options), daemon=True).start()

    def cancel_timer(self):
        self.is_cancelled = True
        self.smart_shutdown_active = False
        self.reset_timer_ui()

    def reset_timer_ui(self):
        self.btn_start.configure(state="normal")
        self.btn_cancel.configure(state="disabled")
        self.progress_bar.set(0)

    # ==================== TRANG QUẢN LÝ APP & HẸN ĐÓNG APP ====================
    def setup_apps_frame(self):
        ctk.CTkLabel(self.apps_frame, text="🧹 Quản Lý & Đóng Ứng Dụng", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        
        kill_card = ctk.CTkFrame(self.apps_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        kill_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(kill_card, text="⏱️ Hẹn Giờ Đóng Ứng Dụng", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        
        row_kill = ctk.CTkFrame(kill_card, fg_color="transparent")
        row_kill.pack(pady=10, fill="x", padx=15)
        ctk.CTkButton(row_kill, text="🔄 Tải Lại", width=100, height=35, command=self.load_running_apps).pack(side="left", padx=10)
        ctk.CTkLabel(row_kill, text="Tắt sau (Phút):").pack(side="left", padx=10)
        self.entry_kill_time = ctk.CTkEntry(row_kill, width=70, height=35, justify="center")
        self.entry_kill_time.pack(side="left", padx=10)
        ctk.CTkButton(row_kill, text="Bắt Đầu Hẹn Giờ (App Đã Tích)", width=170, height=35, font=ctk.CTkFont(weight="bold"), fg_color="#17a2b8", command=self.add_scheduled_kill_batch).pack(side="left", padx=15)

        list_card = ctk.CTkFrame(self.apps_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        list_card.pack(fill="both", expand=True, padx=20, pady=10)
        ctk.CTkLabel(list_card, text="Danh Sách Ứng Dụng Đang Chạy", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        self.scrollable_app_list = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.scrollable_app_list.pack(fill="both", expand=True, padx=15, pady=(0, 15))

    def add_scheduled_kill_batch(self):
        apps_to_kill = [app for app, var in self.kill_check_vars.items() if var.get()]
        if not apps_to_kill: return messagebox.showwarning("Cảnh báo", "Vui lòng tích chọn ứng dụng ở danh sách bên dưới!")
        try:
            mins = float(self.entry_kill_time.get())
            if not math.isfinite(mins) or mins <= 0: raise ValueError
        except: return messagebox.showerror("Lỗi", "Số phút không hợp lệ")
        
        kill_time = time.time() + (mins * 60)
        for app in apps_to_kill:
            self.scheduled_kills[app] = kill_time
            self.kill_check_vars[app].set(False)
        self.save_state()
        messagebox.showinfo("Thành công", f"Sẽ tự động đóng {len(apps_to_kill)} ứng dụng sau {mins} phút nữa!")
        self.entry_kill_time.delete(0, 'end')
        self.load_running_apps()

    def cancel_scheduled_kill(self, app):
        if app in self.scheduled_kills:
            del self.scheduled_kills[app]
            self.save_state()
            self.load_running_apps()

    def load_running_apps(self):
        for widget in self.scrollable_app_list.winfo_children(): widget.destroy()
        current_time = time.time()
        try: current_user = psutil.Process().username()
        except: current_user = None

        self.kill_check_vars.clear()
        self.app_list_data.clear() 
        
        app_dict = {}
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'username', 'memory_info', 'create_time']):
            try:
                name = proc.info['name']
                exe = proc.info['exe']
                username = proc.info['username']
                if name and exe:
                    if "windows\\" not in exe.lower() and (current_user is None or username == current_user):
                        if name.lower() not in ['explorer.exe']:
                            mem_usage = proc.info['memory_info'].rss / (1024 * 1024)
                            if mem_usage > 20: 
                                c_time = proc.info['create_time']
                                if name not in app_dict:
                                    app_dict[name] = {"pid": proc.info['pid'], "mem": mem_usage, "c_time": c_time}
                                else:
                                    app_dict[name]["mem"] += mem_usage
                                    if c_time < app_dict[name]["c_time"]: app_dict[name]["c_time"] = c_time
            except: pass

        process_list = [(v["pid"], k, v["mem"], v["c_time"]) for k, v in app_dict.items()]
        process_list.sort(key=lambda x: x[2], reverse=True)
        
        for idx, (pid, name, mem, c_time) in enumerate(process_list[:25]):
            up_secs = current_time - c_time
            hrs, rem = divmod(up_secs, 3600)
            mins, secs = divmod(rem, 60)
            frame = ctk.CTkFrame(self.scrollable_app_list)
            frame.pack(fill="x", pady=4, padx=5)
            
            var = ctk.BooleanVar(value=False)
            self.kill_check_vars[name] = var
            chk = ctk.CTkCheckBox(frame, text="", variable=var, width=20)
            chk.pack(side="left", padx=(10, 0), pady=10)
            
            status = ""
            if name in self.scheduled_kills:
                rem_kill = int(self.scheduled_kills[name] - current_time)
                if rem_kill > 0:
                    km, ks = divmod(rem_kill, 60)
                    status = f" (Sẽ đóng sau {km:02d}:{ks:02d})"
                
            lbl = ctk.CTkLabel(frame, text=f"{name} ({mem:.1f} MB){status}  |  ⏱ {int(hrs):02d}:{int(mins):02d}:{int(secs):02d}", font=ctk.CTkFont(weight="bold"))
            lbl.pack(side="left", padx=5, pady=10)
            
            self.app_list_data[name] = {'label': lbl, 'mem': mem, 'c_time': c_time}
            
            if name in self.scheduled_kills: ctk.CTkButton(frame, text="Hủy Lịch", width=60, height=28, fg_color="#ffcc00", hover_color="#e6b800", text_color="black", command=lambda n=name: self.cancel_scheduled_kill(n)).pack(side="right", padx=10, pady=8)
            ctk.CTkButton(frame, text="Đóng Ngay", width=70, height=28, fg_color="#ff4d4d", hover_color="#e60000", command=lambda p=pid, n=name: self.kill_process(p, n)).pack(side="right", padx=10, pady=8)

    def update_running_apps_ui(self):
        current_time = time.time()
        for name, data in self.app_list_data.items():
            try:
                up_secs = current_time - data['c_time']
                hrs, rem = divmod(up_secs, 3600)
                mins, secs = divmod(rem, 60)
                status = ""
                if name in self.scheduled_kills:
                    rem_kill = int(self.scheduled_kills[name] - current_time)
                    if rem_kill > 0:
                        km, ks = divmod(rem_kill, 60)
                        status = f" (Sẽ đóng sau {km:02d}:{ks:02d})"
                new_text = f"{name} ({data['mem']:.1f} MB){status}  |  ⏱ {int(hrs):02d}:{int(mins):02d}:{int(secs):02d}"
                data['label'].configure(text=new_text)
            except: pass

    def kill_process(self, pid, name):
        self.terminate_processes_by_name(name)
        self.after(500, self.load_running_apps)

    def terminate_processes_by_name(self, app_name):
        target = app_name.casefold()
        terminated = 0
        for proc in psutil.process_iter(["name"]):
            try:
                if (proc.info.get("name") or "").casefold() != target:
                    continue
                process = psutil.Process(proc.pid)
                for child in process.children(recursive=True):
                    try:
                        child.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                process.kill()
                terminated += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return terminated

    # ==================== TRANG CHẶN ỨNG DỤNG ====================
    def setup_block_frame(self):
        ctk.CTkLabel(self.block_frame, text="🚫 Chặn Ứng Dụng Tức Thì", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        
        main_card = ctk.CTkFrame(self.block_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        main_card.pack(fill="x", padx=20, pady=10)

        top_row = ctk.CTkFrame(main_card, fg_color="transparent")
        top_row.pack(fill="x", pady=(15, 5), padx=20)
        ctk.CTkButton(top_row, text="🔄 Tải Danh Sách", width=120, height=35, command=self.load_blockable_apps).pack(side="left")
        self.entry_search_app = ctk.CTkEntry(top_row, placeholder_text="🔍 Gõ chữ cái đầu để tìm nhanh...", height=35)
        self.entry_search_app.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.entry_search_app.bind("<KeyRelease>", self.filter_apps_list)
        
        profile_row = ctk.CTkFrame(main_card, fg_color="transparent")
        profile_row.pack(fill="x", pady=10, padx=20)
        ctk.CTkLabel(profile_row, text="Cấu hình nhanh:", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.combo_profiles = ctk.CTkOptionMenu(profile_row, width=150, height=30, values=["Chưa có Profile"])
        self.combo_profiles.pack(side="left", padx=10)
        ctk.CTkButton(profile_row, text="Áp Dụng", width=80, height=30, fg_color="#28a745", hover_color="#218838", command=self.apply_profile).pack(side="left", padx=5)
        ctk.CTkButton(profile_row, text="Lưu Profile", width=100, height=30, fg_color="#17a2b8", command=self.save_profile).pack(side="left", padx=5)
        ctk.CTkButton(profile_row, text="Xóa", width=60, height=30, fg_color="#dc3545", command=self.delete_profile).pack(side="left", padx=5)

        self.app_checkbox_frame = ctk.CTkScrollableFrame(main_card, height=150, fg_color="#141414")
        self.app_checkbox_frame.pack(fill="x", pady=10, padx=20)
        
        bot_row = ctk.CTkFrame(main_card, fg_color="transparent")
        bot_row.pack(fill="x", pady=(5, 15), padx=20)
        ctk.CTkLabel(bot_row, text="Khóa sau (Phút):", font=ctk.CTkFont(weight="bold")).pack(side="left")
        self.entry_block_time = ctk.CTkEntry(bot_row, width=60, height=35, justify="center")
        self.entry_block_time.pack(side="left", padx=10)
        self.switch_hidden_block = ctk.CTkSwitch(bot_row, text="Chế độ Chặn Ẩn", progress_color="#fd7e14", font=ctk.CTkFont(weight="bold"))
        self.switch_hidden_block.pack(side="left", padx=15)
        ctk.CTkButton(bot_row, text="🔒 BẮT ĐẦU CHẶN", width=140, height=40, corner_radius=10, font=ctk.CTkFont(weight="bold"), fg_color="#ff4d4d", hover_color="#e60000", command=self.add_blocked_apps_batch).pack(side="right")
        
        list_card = ctk.CTkFrame(self.block_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        list_card.pack(fill="both", expand=True, padx=20, pady=10)
        ctk.CTkLabel(list_card, text="Danh sách đang chặn (Chế độ hiện):", font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        self.scrollable_blocked_list = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.scrollable_blocked_list.pack(pady=(0, 15), fill="both", expand=True, padx=15)

    def load_blockable_apps(self):
        apps = set()
        for proc in psutil.process_iter(['name', 'exe']):
            try:
                name = proc.info['name']
                exe = proc.info['exe']
                if name and exe and "windows\\" not in exe.lower():
                    if name.lower() not in ['explorer.exe']: apps.add(name)
            except: pass
        self.all_blockable_apps = sorted(list(apps))
        for widget in self.app_check_widgets.values(): widget.destroy()
        self.app_check_vars.clear()
        self.app_check_widgets.clear()
        for app in self.all_blockable_apps:
            var = ctk.BooleanVar(value=False)
            chk = ctk.CTkCheckBox(self.app_checkbox_frame, text=app, variable=var, font=ctk.CTkFont(size=14))
            chk.pack(anchor="w", pady=4, padx=10)
            self.app_check_vars[app] = var
            self.app_check_widgets[app] = chk

    def filter_apps_list(self, event):
        query = self.entry_search_app.get().lower()
        for app, chk in self.app_check_widgets.items():
            if app.lower().startswith(query): chk.pack(anchor="w", pady=4, padx=10)
            else: chk.pack_forget()

    def update_profile_combo(self):
        if self.focus_profiles:
            self.combo_profiles.configure(values=list(self.focus_profiles.keys()))
            self.combo_profiles.set(list(self.focus_profiles.keys())[0])
        else:
            self.combo_profiles.configure(values=["Chưa có Profile"])
            self.combo_profiles.set("Chưa có Profile")

    def save_profile(self):
        apps_to_save = [app for app, var in self.app_check_vars.items() if var.get()]
        if not apps_to_save: return messagebox.showwarning("Cảnh báo", "Bạn chưa tích chọn ứng dụng nào để lưu!")
        dialog = ctk.CTkInputDialog(text="Nhập tên Profile mới (VD: Làm Việc Nghiêm Túc):", title="Lưu Profile")
        profile_name = dialog.get_input()
        if profile_name:
            self.focus_profiles[profile_name] = apps_to_save
            self.save_state()
            self.update_profile_combo()
            messagebox.showinfo("Thành công", f"Đã lưu Profile '{profile_name}' với {len(apps_to_save)} ứng dụng.")

    def apply_profile(self):
        profile_name = self.combo_profiles.get()
        if profile_name in self.focus_profiles:
            for var in self.app_check_vars.values(): var.set(False)
            count = 0
            for app in self.focus_profiles[profile_name]:
                if app in self.app_check_vars:
                    self.app_check_vars[app].set(True)
                    count += 1
            messagebox.showinfo("Đã Áp Dụng", f"Đã tích chọn tự động các ứng dụng của Profile '{profile_name}'.")

    def delete_profile(self):
        profile_name = self.combo_profiles.get()
        if profile_name in self.focus_profiles:
            if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa Profile '{profile_name}'?"):
                del self.focus_profiles[profile_name]
                self.save_state()
                self.update_profile_combo()

    def add_blocked_apps_batch(self):
        apps_to_block = [app for app, var in self.app_check_vars.items() if var.get()]
        if not apps_to_block: return messagebox.showwarning("Cảnh Báo", "Chưa chọn app!")
        try:
            minutes = float(self.entry_block_time.get())
            if not math.isfinite(minutes) or minutes <= 0: raise ValueError
        except: return messagebox.showerror("Lỗi", "Số phút lỗi.")
        end_time = time.time() + (minutes * 60)
        is_hidden = (self.switch_hidden_block.get() == 1)
        for app in apps_to_block:
            self.blocked_apps[app] = {"end_time": end_time, "hidden": is_hidden}
            self.app_check_vars[app].set(False) 
        self.save_state() 
        self.filter_apps_list(None)

    def unblock_app(self, app_name):
        if app_name in self.blocked_apps:
            del self.blocked_apps[app_name]
            self.save_state()

    def refresh_ui_loop(self):
        current_time = time.time()
        for app in list(self.blocked_apps.keys()):
            if current_time >= self.blocked_apps[app]["end_time"]: del self.blocked_apps[app]
        for app in list(self.block_ui_elements.keys()):
            if app not in self.blocked_apps or self.blocked_apps[app]["hidden"]:
                self.block_ui_elements[app]['frame'].destroy()
                del self.block_ui_elements[app]
        for app, data in self.blocked_apps.items():
            if data["hidden"]: continue 
            rem = int(data["end_time"] - current_time)
            text = f"🚫 {app}  |  Còn: {rem//60:02d}:{rem%60:02d}"
            if app in self.block_ui_elements: self.block_ui_elements[app]['label'].configure(text=text)
            else:
                f = ctk.CTkFrame(self.scrollable_blocked_list)
                f.pack(fill="x", pady=4, padx=10)
                l = ctk.CTkLabel(f, text=text, font=ctk.CTkFont(weight="bold"))
                l.pack(side="left", padx=15, pady=10)
                ctk.CTkButton(f, text="Mở khóa", width=60, height=28, fg_color="#28a745", command=lambda a=app: self.unblock_app(a)).pack(side="right", padx=15, pady=10)
                self.block_ui_elements[app] = {'frame': f, 'label': l}
                
        if self.apps_frame.winfo_ismapped(): self.update_running_apps_ui()
        self.after(1000, self.refresh_ui_loop)

    # --- LÕI GIÁM SÁT NGẦM ---
    def system_core_monitor_thread(self):
        while True:
            current_time = time.time()
            running_apps = set()
            try: current_user = psutil.Process().username()
            except: current_user = None

            for proc in psutil.process_iter(['name', 'username']):
                try:
                    name = proc.info['name']
                    uname = proc.info['username']
                    if name and (current_user is None or uname == current_user):
                        name_lower = name.lower()
                        running_apps.add(name_lower)
                        
                        if self.activity_logging_active and name_lower not in self.logged_apps_cache and name_lower not in ['explorer.exe', 'searchapp.exe', 'taskmgr.exe']:
                            self.logged_apps_cache.add(name_lower)
                            try:
                                with open(LOG_FILE, "a", encoding="utf-8") as lf:
                                    time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                    lf.write(f"[{time_str}] Đã mở: {name}\n")
                            except: pass
                except: pass
                
            self.logged_apps_cache.intersection_update(running_apps)

            for app, data in list(self.blocked_apps.items()):
                if current_time < data["end_time"] and app.lower() in running_apps:
                    self.terminate_processes_by_name(app)

            for app, end_time in list(self.scheduled_kills.items()):
                if current_time >= end_time:
                    self.terminate_processes_by_name(app)
                    del self.scheduled_kills[app]
                    self.post_to_ui(self.save_state)

            if self.smart_shutdown_active and self.smart_shutdown_app:
                if self.smart_shutdown_app.lower() not in running_apps:
                    self.smart_shutdown_active = False
                    self.smart_shutdown_app = ""
                    self.post_to_ui(self.launch_smart_shutdown_task)

            if self.auto_env.get("active"):
                current_hm = time.strftime("%H:%M")
                if current_hm == self.auto_env["time"]:
                    if not self.auto_env_triggered:
                        self.post_to_ui(self.apply_environment_now)
                        self.auto_env_triggered = True
                else:
                    self.auto_env_triggered = False

            if self.game_booster_active:
                game_list = ['valorant.exe', 'league of legends.exe', 'cs2.exe', 'dota2.exe', 'gta5.exe', 'pubg.exe']
                is_gaming = any(g in running_apps for g in game_list)
                if is_gaming: self.optimize_ram(silent=True)
                    
            if self.usb_guard_active:
                try:
                    current_drives = {d.device for d in psutil.disk_partitions()}
                    new_drives = current_drives - self.known_drives
                    if new_drives:
                        self.known_drives = current_drives
                        ctypes.windll.user32.LockWorkStation()
                        self.speak("Phát hiện thiết bị ngoại vi bất thường. Đã khóa hệ thống.")
                except: pass

            time.sleep(1.5)

    # ==================== TRANG KHÔNG GIAN LÀM VIỆC ====================
    def setup_workspace_frame(self):
        ctk.CTkLabel(self.workspace_frame, text="🚀 Tự Động Hóa Không Gian", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        
        env_card = ctk.CTkFrame(self.workspace_frame, corner_radius=15, fg_color=("gray85", "gray15"))
        env_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(env_card, text="🌙 Môi Trường Chăm Sóc Mắt & Giấc Ngủ", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        
        if not HAS_SBC or not HAS_PYCAW:
            ctk.CTkLabel(env_card, text="⚠️ Thiếu thư viện điều khiển. Hãy cài screen-brightness-control và pycaw", text_color="#dc3545").pack(pady=5)
            
        row_slider1 = ctk.CTkFrame(env_card, fg_color="transparent")
        row_slider1.pack(fill="x", pady=5, padx=20)
        ctk.CTkLabel(row_slider1, text="Độ Sáng Màn Hình:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        self.slider_env_bright = ctk.CTkSlider(row_slider1, from_=0, to=100, number_of_steps=100, command=self.on_brightness_change)
        self.slider_env_bright.pack(side="left", fill="x", expand=True, padx=10)
        self.slider_env_bright.set(self.auto_env.get("bright", 30))

        row_slider2 = ctk.CTkFrame(env_card, fg_color="transparent")
        row_slider2.pack(fill="x", pady=5, padx=20)
        ctk.CTkLabel(row_slider2, text="Âm Lượng Tổng:   ", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        self.slider_env_vol = ctk.CTkSlider(row_slider2, from_=0, to=100, number_of_steps=100, command=self.on_volume_change)
        self.slider_env_vol.pack(side="left", fill="x", expand=True, padx=10)
        self.slider_env_vol.set(self.auto_env.get("vol", 30))

        row_env_btn = ctk.CTkFrame(env_card, fg_color="transparent")
        row_env_btn.pack(fill="x", pady=10, padx=20)
        ctk.CTkButton(row_env_btn, text="⚙️ Mở Cài Đặt Ánh Sáng Đêm", fg_color="#fd7e14", hover_color="#e06b12", command=lambda: os.system("start ms-settings:nightlight")).pack(side="left", padx=10)

        row_env_auto = ctk.CTkFrame(env_card, fg_color="transparent")
        row_env_auto.pack(fill="x", pady=(5,15), padx=20)
        self.chk_auto_env = ctk.CTkCheckBox(row_env_auto, text="Tự động thiết lập độ sáng & âm lượng trên vào lúc (HH:MM):", command=self.save_env_config, font=ctk.CTkFont(weight="bold"))
        self.chk_auto_env.pack(side="left", padx=10)
        if self.auto_env.get("active"): self.chk_auto_env.select()
        self.entry_env_time = ctk.CTkEntry(row_env_auto, width=80, justify="center")
        self.entry_env_time.pack(side="left", padx=5)
        self.entry_env_time.insert(0, self.auto_env.get("time", "22:00"))
        
        launch_card = ctk.CTkFrame(self.workspace_frame, corner_radius=15, fg_color=("gray85", "gray15"))
        launch_card.pack(fill="both", expand=True, padx=20, pady=(10, 20))
        ctk.CTkLabel(launch_card, text="⚡ Khởi Chạy Hàng Loạt (App Launcher)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        
        row_launch_btn = ctk.CTkFrame(launch_card, fg_color="transparent")
        row_launch_btn.pack(fill="x", pady=10, padx=20)
        ctk.CTkButton(row_launch_btn, text="➕ Thêm App/File", fg_color="#28a745", command=self.add_workspace_app).pack(side="left", padx=10)
        ctk.CTkButton(row_launch_btn, text="🚀 MỞ TẤT CẢ", font=ctk.CTkFont(weight="bold"), fg_color="#dc3545", command=self.launch_workspace_apps).pack(side="left", padx=10)
        ctk.CTkButton(row_launch_btn, text="🌐 Mở 2 Trình Duyệt Song Song", fg_color="#6f42c1", command=self.launch_split_browsers).pack(side="right", padx=10)

        self.scrollable_workspace_list = ctk.CTkScrollableFrame(launch_card, fg_color="transparent")
        self.scrollable_workspace_list.pack(fill="both", expand=True, padx=15, pady=(5, 15))
        self.refresh_workspace_list_ui()

    def on_brightness_change(self, value):
        if HAS_SBC:
            try:
                sbc.set_brightness(int(value))
                self.save_env_config()
            except: pass

    def on_volume_change(self, value):
        if HAS_PYCAW:
            try:
                import comtypes
                comtypes.CoInitialize() 
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume_ctrl = cast(interface, POINTER(IAudioEndpointVolume))
                volume_ctrl.SetMasterVolumeLevelScalar(int(value) / 100.0, None)
                self.save_env_config()
            except: pass

    def apply_environment_now(self):
        vol = int(self.slider_env_vol.get())
        bright = int(self.slider_env_bright.get())
        if HAS_SBC:
            try: sbc.set_brightness(bright)
            except: pass
        if HAS_PYCAW:
            try:
                import comtypes
                comtypes.CoInitialize()
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume_ctrl = cast(interface, POINTER(IAudioEndpointVolume))
                volume_ctrl.SetMasterVolumeLevelScalar(vol / 100.0, None)
            except: pass

    def save_env_config(self):
        self.auto_env["active"] = self.chk_auto_env.get() == 1
        self.auto_env["time"] = self.entry_env_time.get()
        self.auto_env["vol"] = int(self.slider_env_vol.get())
        self.auto_env["bright"] = int(self.slider_env_bright.get())
        self.save_state()

    def add_workspace_app(self):
        filepath = filedialog.askopenfilename(title="Chọn phần mềm hoặc file", filetypes=[("All Files", "*.*"), ("Executables", "*.exe")])
        if filepath:
            if filepath not in self.workspace_apps:
                self.workspace_apps.append(filepath)
                self.save_state()
                self.refresh_workspace_list_ui()

    def remove_workspace_app(self, filepath):
        if filepath in self.workspace_apps:
            self.workspace_apps.remove(filepath)
            self.save_state()
            self.refresh_workspace_list_ui()

    def refresh_workspace_list_ui(self):
        for w in self.scrollable_workspace_list.winfo_children(): w.destroy()
        for path in self.workspace_apps:
            f = ctk.CTkFrame(self.scrollable_workspace_list)
            f.pack(fill="x", pady=3)
            name = os.path.basename(path)
            ctk.CTkLabel(f, text=name, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=8)
            ctk.CTkButton(f, text="Xóa", width=60, fg_color="#dc3545", command=lambda p=path: self.remove_workspace_app(p)).pack(side="right", padx=10, pady=8)

    def launch_workspace_apps(self):
        if not self.workspace_apps: return messagebox.showwarning("Trống", "Chưa có ứng dụng nào trong danh sách!")
        for app in self.workspace_apps:
            try: os.startfile(app)
            except: pass

    def launch_split_browsers(self):
        try:
            os.system('start chrome --new-window "https://google.com"')
            time.sleep(0.5)
            os.system('start chrome --new-window "https://youtube.com"')
        except: messagebox.showerror("Lỗi", "Không tìm thấy Chrome. Hãy mở thủ công.")

    # ==================== TRANG GIÁM SÁT ====================
    def setup_monitor_frame(self):
        ctk.CTkLabel(self.monitor_frame, text="📊 Giám Sát Hệ Thống Real-time", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        
        speed_card = ctk.CTkFrame(self.monitor_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"), border_width=1, border_color="#17a2b8")
        speed_card.pack(fill="x", padx=20, pady=10)
        row_speed = ctk.CTkFrame(speed_card, fg_color="transparent")
        row_speed.pack(fill="x", padx=15, pady=15)
        self.btn_speedtest = ctk.CTkButton(row_speed, text="🌐 Bắt Đầu Đo Tốc Độ Mạng Nhanh", height=40, font=ctk.CTkFont(weight="bold"), fg_color="#17a2b8", command=self.run_speedtest)
        self.btn_speedtest.pack(side="left", padx=10)
        self.lbl_speed_result = ctk.CTkLabel(row_speed, text="Đợi lệnh kiểm tra...", font=ctk.CTkFont(size=14, weight="bold"), text_color="gray")
        self.lbl_speed_result.pack(side="left", padx=15)

        hw_card = ctk.CTkFrame(self.monitor_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        hw_card.pack(fill="x", padx=20, pady=10)
        self.lbl_cpu = ctk.CTkLabel(hw_card, text="CPU Usage: 0%", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_cpu.pack(pady=(15, 5))
        self.bar_cpu = ctk.CTkProgressBar(hw_card, width=500, height=12, progress_color="#ffcc00")
        self.bar_cpu.pack(pady=(0, 15))
        
        self.lbl_ram = ctk.CTkLabel(hw_card, text="RAM Usage: 0%", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_ram.pack(pady=(5, 5))
        self.bar_ram = ctk.CTkProgressBar(hw_card, width=500, height=12, progress_color="#00d2ff")
        self.bar_ram.pack(pady=(0, 15))
        
        self.lbl_bat = ctk.CTkLabel(hw_card, text="Pin Laptop: Đang tính toán...", font=ctk.CTkFont(size=16, weight="bold"))
        self.lbl_bat.pack(pady=(5, 5))
        self.bar_bat = ctk.CTkProgressBar(hw_card, width=500, height=12, progress_color="#28a745")
        self.bar_bat.pack(pady=(0, 20))

        net_card = ctk.CTkFrame(self.monitor_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        net_card.pack(fill="x", padx=20, pady=10)
        row_net = ctk.CTkFrame(net_card, fg_color="transparent")
        row_net.pack(fill="x", pady=15, padx=15)
        
        f_left = ctk.CTkFrame(row_net, fg_color="transparent")
        f_left.pack(side="left", expand=True)
        ctk.CTkLabel(f_left, text="Băng Thông Mạng Real-time", text_color="gray", font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(0,5))
        self.lbl_net = ctk.CTkLabel(f_left, text="↓ 0.0 MB/s   |   ↑ 0.0 MB/s", font=ctk.CTkFont(size=20, weight="bold"), text_color="#28a745")
        self.lbl_net.pack()

        f_right = ctk.CTkFrame(row_net, fg_color="transparent")
        f_right.pack(side="right", expand=True)
        ctk.CTkLabel(f_right, text="Tốc Độ Đọc/Ghi Ổ Cứng", text_color="gray", font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(0,5))
        self.lbl_disk_io = ctk.CTkLabel(f_right, text="📖 0.0 MB/s   |   📝 0.0 MB/s", font=ctk.CTkFont(size=20, weight="bold"), text_color="#00d2ff")
        self.lbl_disk_io.pack()
        
        self.lbl_proc = ctk.CTkLabel(net_card, text="Số Tiến trình (Processes): Đang tải...", text_color="gray", font=ctk.CTkFont(size=13, weight="bold"))
        self.lbl_proc.pack(pady=(0, 15))

    def run_speedtest(self):
        self.btn_speedtest.configure(state="disabled", text="⏳ Đang đo... (Mất ~10s)")
        self.lbl_speed_result.configure(text="Đang kết nối server thử nghiệm...", text_color="#ffcc00")
        
        def test_thread():
            try:
                test_url = "http://speedtest.ftp.otenet.gr/files/test10Mb.db"
                start_time = time.time()
                with urllib.request.urlopen(test_url, timeout=15) as request:
                    downloaded_bytes = 0
                    while True:
                        chunk = request.read(256 * 1024)
                        if not chunk:
                            break
                        downloaded_bytes += len(chunk)
                end_time = time.time()
                
                duration = end_time - start_time
                if duration == 0: duration = 0.01
                
                mbps = (downloaded_bytes * 8) / duration / 1_000_000
                
                res = f"Tải xuống ước tính: {mbps:.2f} Mbps (Đo nhanh)"
                self.post_to_ui(lambda result=res: self.lbl_speed_result.configure(text=result, text_color="#28a745"))
            except Exception as e:
                self.post_to_ui(lambda: self.lbl_speed_result.configure(text="Lỗi kết nối hoặc mạng quá chậm", text_color="#ff4d4d"))
            finally:
                self.post_to_ui(lambda: self.btn_speedtest.configure(state="normal", text="🌐 Bắt Đầu Đo Lại Mạng"))
                
        threading.Thread(target=test_thread, daemon=True).start()

    # ==================== TRANG CÔNG CỤ & CÀI ĐẶT ====================
    def setup_system_frame(self):
        ctk.CTkLabel(self.system_frame, text="🛠️ Công Cụ Tối Ưu & Cài Đặt", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)
        
        info_card = ctk.CTkFrame(self.system_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        info_card.pack(fill="x", padx=20, pady=10)
        sys_info = f"💻 HĐH: {platform.system()} {platform.release()}  |  🧠 CPU: {platform.processor()}"
        ctk.CTkLabel(info_card, text=sys_info, justify="left", font=ctk.CTkFont(size=14, weight="bold"), text_color="#00d2ff").pack(padx=20, pady=15, anchor="w")
        
        other_card = ctk.CTkFrame(self.system_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        other_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(other_card, text="Tính Năng Thông Minh & Bảo Mật", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        
        row_sw = ctk.CTkFrame(other_card, fg_color="transparent")
        row_sw.pack(fill="x", padx=15, pady=5)
        self.switch_topmost = ctk.CTkSwitch(row_sw, text="📌 Ghim ứng dụng luôn nổi", command=self.toggle_topmost, progress_color="#28a745", font=ctk.CTkFont(weight="bold"))
        self.switch_topmost.pack(side="left", padx=10, pady=5)
        self.switch_autostart = ctk.CTkSwitch(row_sw, text="💻 Khởi động cùng Windows", command=self.toggle_autostart, progress_color="#28a745", font=ctk.CTkFont(weight="bold"))
        self.switch_autostart.pack(side="left", padx=20, pady=5)
        ctk.CTkButton(row_sw, text="🔒 Khóa Máy Tức Thì (Win+L)", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#ff4d4d", hover_color="#cc0000", command=lambda: ctypes.windll.user32.LockWorkStation()).pack(side="right", padx=10)

        util_card = ctk.CTkFrame(self.system_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        util_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(util_card, text="Tiện Ích Nhanh & Chế Độ Năng Lượng", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)
        
        btn_box = ctk.CTkFrame(util_card, fg_color="transparent")
        btn_box.pack(pady=(5, 10), fill="x", padx=15)
        ctk.CTkButton(btn_box, text="🚀 Tối Ưu RAM", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#28a745", command=lambda: threading.Thread(target=self.optimize_ram, args=(False,), daemon=True).start()).pack(side="left", padx=5)
        ctk.CTkButton(btn_box, text="🗑 Xóa Rác", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#dc3545", command=self.clean_temp_files_ui).pack(side="left", padx=5)
        ctk.CTkButton(btn_box, text="🌐 Xóa Cache DNS", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#fd7e14", command=self.flush_dns).pack(side="left", padx=5)
        ctk.CTkButton(btn_box, text="📡 Khôi Phục Mạng", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#17a2b8", command=self.renew_ip).pack(side="left", padx=5)
        ctk.CTkButton(btn_box, text="🔑 Đổi Pass", height=35, font=ctk.CTkFont(weight="bold"), fg_color="#6f42c1", command=self.prompt_old_password).pack(side="left", padx=5)

        power_box = ctk.CTkFrame(util_card, fg_color="transparent")
        power_box.pack(pady=(0, 15), fill="x", padx=15)
        ctk.CTkLabel(power_box, text="Chế độ PIN:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        ctk.CTkButton(power_box, text="⚡ Hiệu Năng Cao", height=30, fg_color="#333333", hover_color="#ffcc00", command=lambda: os.system("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")).pack(side="left", padx=5)
        ctk.CTkButton(power_box, text="⚖️ Cân Bằng", height=30, fg_color="#333333", hover_color="#00d2ff", command=lambda: os.system("powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e")).pack(side="left", padx=5)
        ctk.CTkButton(power_box, text="🔋 Tiết Kiệm Pin", height=30, fg_color="#333333", hover_color="#28a745", command=lambda: os.system("powercfg /setactive a1841308-3541-4fab-bc81-f71556f20b4a")).pack(side="left", padx=5)

        startup_card = ctk.CTkFrame(self.system_frame, corner_radius=15, fg_color=("gray85", "#1e1e1e"))
        startup_card.pack(fill="both", expand=True, padx=20, pady=10)
        head_startup = ctk.CTkFrame(startup_card, fg_color="transparent")
        head_startup.pack(fill="x", pady=(15, 5))
        ctk.CTkLabel(head_startup, text="Quản Lý Ứng Dụng Khởi Động", font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=20)
        ctk.CTkButton(head_startup, text="🔄 Tải Lại", width=80, height=30, command=self.load_startup_apps).pack(side="right", padx=20)
        self.scrollable_startup_list = ctk.CTkScrollableFrame(startup_card, fg_color="transparent")
        self.scrollable_startup_list.pack(fill="both", expand=True, padx=15, pady=(0, 15))

    # ==================== TRANG CHẨN ĐOÁN & BẢO TRÌ ====================
    def setup_maintenance_frame(self):
        ctk.CTkLabel(self.maintenance_frame, text="🛡️ Chẩn Đoán & Bảo Trì Hệ Thống", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(15, 10), anchor="w", padx=20)

        admin_card = ctk.CTkFrame(self.maintenance_frame, corner_radius=15, fg_color=("gray85", "gray15"))
        admin_card.pack(fill="x", padx=20, pady=10)
        
        is_adm = self.is_admin()
        status_text = "✅ Đã cấp quyền Administrator (Sẵn sàng quét sâu)" if is_adm else "❌ Chưa có quyền Administrator (Nhiều chức năng bị giới hạn)"
        status_color = "#28a745" if is_adm else "#dc3545"
        
        ctk.CTkLabel(admin_card, text=status_text, text_color=status_color, font=ctk.CTkFont(size=15, weight="bold")).pack(side="left", padx=20, pady=20)
        if not is_adm:
            ctk.CTkButton(admin_card, text="🔑 Cấp Quyền Admin Ngay", font=ctk.CTkFont(weight="bold"), fg_color="#ffc107", text_color="black", hover_color="#e0a800", command=self.restart_as_admin).pack(side="right", padx=20, pady=20)

        disk_card = ctk.CTkFrame(self.maintenance_frame, corner_radius=15, fg_color=("gray85", "gray15"))
        disk_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(disk_card, text="💾 Dọn Dẹp Ổ Đĩa (Giải phóng dung lượng)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15,5), anchor="w", padx=20)
        disk_btn_frame = ctk.CTkFrame(disk_card, fg_color="transparent")
        disk_btn_frame.pack(pady=(5, 15), fill="x", padx=15)
        ctk.CTkButton(disk_btn_frame, text="Dọn Rác Ổ C:", height=35, fg_color="#17a2b8", command=lambda: os.system("start cleanmgr /d C:")).pack(side="left", padx=10)
        ctk.CTkButton(disk_btn_frame, text="Dọn Rác Ổ D:", height=35, fg_color="#17a2b8", command=lambda: os.system("start cleanmgr /d D:")).pack(side="left", padx=10)

        virus_card = ctk.CTkFrame(self.maintenance_frame, corner_radius=15, fg_color=("gray85", "gray15"))
        virus_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(virus_card, text="🦠 Quét Phần Mềm Độc Hại (Windows MRT)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15,5), anchor="w", padx=20)
        virus_btn_frame = ctk.CTkFrame(virus_card, fg_color="transparent")
        virus_btn_frame.pack(pady=(5, 15), fill="x", padx=15)
        ctk.CTkButton(virus_btn_frame, text="Quét Nhanh / Mở MRT", height=35, fg_color="#28a745", command=lambda: os.system("start mrt")).pack(side="left", padx=10)
        ctk.CTkButton(virus_btn_frame, text="Quét Toàn Bộ Ổ Cứng (Chạy Ẩn)", height=35, fg_color="#dc3545", command=lambda: os.system("start mrt /f")).pack(side="left", padx=10)

        sys_card = ctk.CTkFrame(self.maintenance_frame, corner_radius=15, fg_color=("gray85", "gray15"))
        sys_card.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(sys_card, text="🛠️ Sửa Lỗi Cấp Thấp & Cập Nhật", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15,5), anchor="w", padx=20)
        sys_btn_frame = ctk.CTkFrame(sys_card, fg_color="transparent")
        sys_btn_frame.pack(pady=5, fill="x", padx=15)
        ctk.CTkButton(sys_btn_frame, text="Kiểm tra RAM (mdsched)", height=35, fg_color="#fd7e14", hover_color="#e06b12", command=lambda: os.system("start mdsched.exe")).pack(side="left", padx=10)
        ctk.CTkButton(sys_btn_frame, text="Sửa file Windows hỏng (SFC)", height=35, command=lambda: os.system("start cmd /k sfc /scannow")).pack(side="left", padx=10)
        
        up_btn_frame = ctk.CTkFrame(sys_card, fg_color="transparent")
        up_btn_frame.pack(pady=(5, 15), fill="x", padx=15)
        ctk.CTkButton(up_btn_frame, text="Cập Nhật Toàn Bộ Phần Mềm Trong Hệ Thống (Winget)", height=35, fg_color="#6f42c1", hover_color="#59339d", command=lambda: os.system("start cmd /k winget upgrade --all")).pack(side="left", padx=10)

    def clean_temp_files(self, silent=False):
        try:
            temp_dir = tempfile.gettempdir()
            freed_count = 0
            for item in os.listdir(temp_dir):
                path = os.path.join(temp_dir, item)
                try:
                    if os.path.isfile(path): 
                        os.unlink(path)
                        freed_count += 1
                    elif os.path.isdir(path): 
                        shutil.rmtree(path)
                        freed_count += 1
                except: pass
            if not silent:
                self.post_to_ui(lambda count=freed_count: messagebox.showinfo("Thành công", f"Đã dọn dẹp {count} tệp/thư mục trong Temp."))
        except Exception as e:
            if not silent:
                self.post_to_ui(lambda error=str(e): messagebox.showerror("Lỗi", f"Không thể truy cập thư mục Temp: {error}"))

    def clean_temp_files_ui(self):
        threading.Thread(target=self.clean_temp_files, kwargs={"silent": False}, daemon=True).start()

    def renew_ip(self):
        os.system("ipconfig /renew")
        messagebox.showinfo("Thành công", "Đã gửi lệnh khôi phục kết nối mạng (Renew IP)!")

    def load_startup_apps(self):
        for widget in self.scrollable_startup_list.winfo_children(): widget.destroy()
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ)
            idx = 0
            while True:
                try:
                    name, value, _ = winreg.EnumValue(key, idx)
                    frame = ctk.CTkFrame(self.scrollable_startup_list)
                    frame.pack(fill="x", pady=4, padx=5)
                    ctk.CTkLabel(frame, text=name, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=15, pady=10)
                    
                    if name != "PCMasterHub": ctk.CTkButton(frame, text="Xóa Khỏi Startup", width=110, height=30, fg_color="#ff4d4d", hover_color="#cc0000", command=lambda n=name: self.remove_startup_app(n)).pack(side="right", padx=15, pady=10)
                    else: ctk.CTkLabel(frame, text="(Hệ thống PC Master)", text_color="gray").pack(side="right", padx=15)
                    idx += 1
                except OSError: break
            winreg.CloseKey(key)
        except Exception: pass

    def remove_startup_app(self, name):
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn ngăn '{name}' tự động khởi động cùng Windows?"):
            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
                winreg.DeleteValue(key, name)
                winreg.CloseKey(key)
                self.load_startup_apps()
                messagebox.showinfo("Thành công", f"Đã loại bỏ '{name}' khỏi quá trình khởi động!")
            except Exception as e: messagebox.showerror("Lỗi", f"Không thể xóa: {e}")

    def optimize_ram(self, silent=False):
        freed = 0
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['pid'] == os.getpid(): continue
                handle = ctypes.windll.kernel32.OpenProcess(0x01F0FFF, False, proc.info['pid'])
                if handle:
                    ctypes.windll.psapi.EmptyWorkingSet(handle)
                    ctypes.windll.kernel32.CloseHandle(handle)
                    freed += 1
            except: pass
        if not silent:
            self.post_to_ui(lambda count=freed: messagebox.showinfo("Hoàn tất", f"Đã gửi yêu cầu tối ưu RAM cho {count} tiến trình."))

    def flush_dns(self):
        os.system("ipconfig /flushdns")
        messagebox.showinfo("Thành công", "Đã xóa bộ nhớ cache DNS mạng!")

    def update_hardware_monitor(self):
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        if hasattr(self, "lbl_home_status"):
            try:
                self.lbl_home_status.configure(text=f"CPU {cpu:.0f}%  ·  RAM {ram.percent:.0f}%  ·  {len(psutil.pids())} tiến trình")
            except Exception:
                pass
        
        if hasattr(self, 'lbl_cpu'):
            self.lbl_cpu.configure(text=f"CPU Usage: {cpu}%")
        if hasattr(self, 'bar_cpu'):
            self.bar_cpu.set(cpu / 100)
            
        if hasattr(self, 'lbl_ram'):
            self.lbl_ram.configure(text=f"RAM Usage: {ram.percent}% ({ram.used / (1024**3):.1f}GB / {ram.total / (1024**3):.1f}GB)")
        if hasattr(self, 'bar_ram'):
            self.bar_ram.set(ram.percent / 100)
        
        if hasattr(psutil, 'sensors_battery'):
            bat = psutil.sensors_battery()
            if bat:
                plugged = "🔌 Đang cắm sạc" if bat.power_plugged else "🔋 Đang dùng pin"
                if hasattr(self, 'lbl_bat'):
                    self.lbl_bat.configure(text=f"Pin Laptop: {bat.percent}% ({plugged})", text_color="#ffffff")
                if hasattr(self, 'bar_bat'):
                    self.bar_bat.set(bat.percent / 100)
                    
                if bat.percent < 20 and not bat.power_plugged:
                    self.bar_bat.configure(progress_color="#dc3545")
                    self.lbl_bat.configure(text_color="#dc3545")
                else: 
                    self.bar_bat.configure(progress_color="#28a745")
                
                if bat.percent <= 15 and not bat.power_plugged and not getattr(self, 'has_warned_battery', False):
                    self.has_warned_battery = True
                    os.system("shutdown /h") 
            else:
                if hasattr(self, 'lbl_bat'):
                    self.lbl_bat.configure(text="Pin Laptop: Máy bàn (Không có pin)")
                if hasattr(self, 'bar_bat'):
                    self.bar_bat.set(1)

        current_net_io = psutil.net_io_counters()
        dl_speed = (current_net_io.bytes_recv - getattr(self, 'last_net_io', current_net_io).bytes_recv) / 1024 / 1024
        up_speed = (current_net_io.bytes_sent - getattr(self, 'last_net_io', current_net_io).bytes_sent) / 1024 / 1024
        self.last_net_io = current_net_io
        if hasattr(self, 'lbl_net'):
            self.lbl_net.configure(text=f"↓ {dl_speed:.1f} MB/s   |   ↑ {up_speed:.1f} MB/s")

        try:
            current_disk_io = psutil.disk_io_counters()
            read_speed = (current_disk_io.read_bytes - getattr(self, 'last_disk_io', current_disk_io).read_bytes) / 1024 / 1024
            write_speed = (current_disk_io.write_bytes - getattr(self, 'last_disk_io', current_disk_io).write_bytes) / 1024 / 1024
            self.last_disk_io = current_disk_io
            if hasattr(self, 'lbl_disk_io'):
                self.lbl_disk_io.configure(text=f"📖 {read_speed:.1f} MB/s   |   📝 {write_speed:.1f} MB/s")
        except: pass
        
        try:
            proc_count = len(psutil.pids())
            if hasattr(self, 'lbl_proc'):
                self.lbl_proc.configure(text=f"Số Tiến trình (Processes): {proc_count}")
        except: pass

        self.after(1000, self.update_hardware_monitor)

    def select_frame(self, frame_name):
        self.home_frame.grid_forget()
        self.timer_frame.grid_forget()
        self.apps_frame.grid_forget()
        self.block_frame.grid_forget()
        self.workspace_frame.grid_forget()
        self.vip_frame.grid_forget()
        self.monitor_frame.grid_forget()
        self.system_frame.grid_forget()
        self.maintenance_frame.grid_forget()

        if frame_name == "home":
            self.home_frame.grid(row=0, column=1, sticky="nsew")
        elif frame_name == "timer":
            self.timer_frame.grid(row=0, column=1, sticky="nsew")
        elif frame_name == "apps":
            self.apps_frame.grid(row=0, column=1, sticky="nsew")
            self.load_running_apps()
        elif frame_name == "block":
            self.block_frame.grid(row=0, column=1, sticky="nsew")
        elif frame_name == "workspace":
            self.workspace_frame.grid(row=0, column=1, sticky="nsew")
        elif frame_name == "vip":
            self.vip_frame.grid(row=0, column=1, sticky="nsew")
        elif frame_name == "monitor":
            self.monitor_frame.grid(row=0, column=1, sticky="nsew")
        elif frame_name == "system":
            self.system_frame.grid(row=0, column=1, sticky="nsew")
            self.load_startup_apps()
        elif frame_name == "maintenance":
            self.maintenance_frame.grid(row=0, column=1, sticky="nsew")

    def toggle_topmost(self): 
        val = self.switch_topmost.get()
        is_top = (str(val) == "1" or val is True or val == 1)
        self.attributes("-topmost", is_top)

    def change_appearance_mode(self, new_appearance_mode: str):
        mode = {"Tối": "Dark", "Sáng": "Light"}.get(new_appearance_mode, new_appearance_mode)
        ctk.set_appearance_mode(mode)

if __name__ == "__main__":
    app = ModernPowerApp()
    app.mainloop()