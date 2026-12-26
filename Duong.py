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

        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        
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

        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#141414")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(9, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="💎 PC MASTER", font=ctk.CTkFont(size=26, weight="bold"), text_color="#00e5ff")
        self.logo_label.grid(row=0, column=0, padx=15, pady=(30, 25))

        btn_kwargs = {"height": 45, "corner_radius": 12, "anchor": "w", "font": ctk.CTkFont(size=14, weight="bold"), "hover_color": "#2c2c2c"}
        
        self.btn_tab_timer = ctk.CTkButton(self.sidebar_frame, text="⏱️  Hẹn Giờ Hệ Thống", fg_color="transparent", command=lambda: self.select_frame("timer"), **btn_kwargs)
        self.btn_tab_timer.grid(row=1, column=0, padx=15, pady=5, sticky="ew")

        self.btn_tab_apps = ctk.CTkButton(self.sidebar_frame, text="🧹  Quản Lý & Đóng App", fg_color="transparent", command=lambda: self.select_frame("apps"), **btn_kwargs)
        self.btn_tab_apps.grid(row=2, column=0, padx=15, pady=5, sticky="ew")
        
        block_kwargs = btn_kwargs.copy()
        block_kwargs.update({"text_color": "#ff4d4d", "hover_color": "#c82333"})
        self.btn_tab_block = ctk.CTkButton(self.sidebar_frame, text="🚫  Chặn Ứng Dụng", fg_color="transparent", command=lambda: self.select_frame("block"), **block_kwargs)
        self.btn_tab_block.grid(row=3, column=0, padx=15, pady=5, sticky="ew")

        workspace_kwargs = btn_kwargs.copy()
        workspace_kwargs.update({"text_color": "#b366ff", "hover_color": "#59339d"})
        self.btn_tab_workspace = ctk.CTkButton(self.sidebar_frame, text="🚀  Không Gian Làm Việc", fg_color="transparent", command=lambda: self.select_frame("workspace"), **workspace_kwargs)
        self.btn_tab_workspace.grid(row=4, column=0, padx=15, pady=5, sticky="ew")

        vip_kwargs = btn_kwargs.copy()
        vip_kwargs.update({"fg_color": "#ffcc00", "hover_color": "#e6b800", "text_color": "#1a1a1a"})
        self.btn_tab_vip = ctk.CTkButton(self.sidebar_frame, text="👑  Tính Năng VIP PRO", command=lambda: self.select_frame("vip"), **vip_kwargs)
        self.btn_tab_vip.grid(row=5, column=0, padx=15, pady=15, sticky="ew")

        self.btn_tab_monitor = ctk.CTkButton(self.sidebar_frame, text="📊  Giám Sát Hệ Thống", fg_color="transparent", command=lambda: self.select_frame("monitor"), **btn_kwargs)
        self.btn_tab_monitor.grid(row=6, column=0, padx=15, pady=5, sticky="ew")
        
        self.btn_tab_system = ctk.CTkButton(self.sidebar_frame, text="🛠️  Công Cụ & Cài Đặt", fg_color="transparent", command=lambda: self.select_frame("system"), **btn_kwargs)
        self.btn_tab_system.grid(row=7, column=0, padx=15, pady=5, sticky="ew")

        maintenance_kwargs = btn_kwargs.copy()
        maintenance_kwargs.update({"text_color": "#ff8c00", "hover_color": "#e06b12"})
        self.btn_tab_maintenance = ctk.CTkButton(self.sidebar_frame, text="🛡️  Chẩn Đoán & Bảo Trì", fg_color="transparent", command=lambda: self.select_frame("maintenance"), **maintenance_kwargs)
        self.btn_tab_maintenance.grid(row=8, column=0, padx=15, pady=5, sticky="ew")

        self.appearance_mode_menu = ctk.CTkOptionMenu(self.sidebar_frame, values=["Dark", "Light"], command=self.change_appearance_mode, fg_color="#2b2b2b", button_color="#3c3c3c")
        self.appearance_mode_menu.grid(row=10, column=0, padx=20, pady=20, sticky="ew")

        self.lock_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.setup_lock_frame()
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
        self.select_frame("timer")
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
        self.save_state() 
        icon.stop()
        self.quit()
        os._exit(0) 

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
                                if name not in app_dict: app_dict[name] = {"pid": proc.info['pid'], "mem": mem_usage, "c_time": c_time}
                                else:
                                    app_dict[name]["mem"] += mem_usage