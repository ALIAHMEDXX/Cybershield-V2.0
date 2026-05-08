import os
import sys
import hashlib
import json
import threading
import subprocess
import time
import shutil
import customtkinter as ctk
from datetime import datetime
import psutil
import tkinter as tk
import tkinter.messagebox as mb
from concurrent.futures import ThreadPoolExecutor  # ✅ FIX 1: كانت ناقصة

try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False

try:
    import pystray
    from PIL import Image, ImageDraw
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

C_BG       = "#060A10"
C_BG2      = "#0A1020"
C_BG3      = "#0D1828"
C_CYAN     = "#00E5FF"
C_MAGENTA  = "#FF00FF"
C_PURPLE   = "#7B2FFF"
C_GREEN    = "#00FF88"
C_RED      = "#FF2244"
C_ORANGE   = "#FF6B00"
C_YELLOW   = "#FFE000"
C_BORDER   = "#1A2A3A"
C_TEXT     = "#C8E0F0"
C_TEXT_DIM = "#4A6070"

F_HEADING = ("Consolas", 15, "bold")
F_LABEL_B = ("Consolas", 12, "bold")
F_MONO    = ("Consolas", 11)
F_BIG     = ("Consolas", 36, "bold")
F_MED     = ("Consolas", 20, "bold")

# ── Paths ──────────────────────────────────────────────────
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR     = os.path.join(os.environ.get("APPDATA", BASE_DIR), "CyberShield")
LOG_FILE     = os.path.join(DATA_DIR, "scan_logs.txt")
QUARANTINE   = os.path.join(DATA_DIR, "Quarantine")
LICENSE_FILE = os.path.join(DATA_DIR, ".license")
os.makedirs(DATA_DIR,   exist_ok=True)
os.makedirs(QUARANTINE, exist_ok=True)

# ══════════════════════════════════════════════════════════
#  SERIAL KEY
# ══════════════════════════════════════════════════════════
MASTER_SERIAL = "TEAM50-CYBER-2024-SHIELD"
MAX_ATTEMPTS  = 3
_attempt_count = 0

def _hash(s): return hashlib.sha256(s.strip().upper().encode()).hexdigest()
VALID_HASH = _hash(MASTER_SERIAL)

def is_activated():
    try:
        with open(LICENSE_FILE) as f:
            return json.load(f).get("hash") == VALID_HASH
    except Exception:
        return False

def save_activation():
    try:
        with open(LICENSE_FILE, "w") as f:
            json.dump({"hash": VALID_HASH, "date": str(datetime.now())}, f)
    except Exception:
        pass

def show_serial_window():
    global _attempt_count
    result = {"ok": False}
    win = ctk.CTk()
    win.geometry("560x460")
    win.resizable(False, False)
    win.title("CYBER SHIELD — Activation")
    win.configure(fg_color=C_BG)
    win.update_idletasks()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    win.geometry(f"560x460+{(sw-560)//2}+{(sh-460)//2}")

    ctk.CTkFrame(win, height=4, fg_color=C_CYAN, corner_radius=0).pack(fill="x")
    ctk.CTkLabel(win, text="◈", font=("Consolas",64,"bold"), text_color=C_CYAN).pack(pady=(20,0))
    ctk.CTkLabel(win, text="TEAM 50  //  CYBER SHIELD  v2.0",
                 font=("Consolas",16,"bold"), text_color=C_CYAN).pack()
    ctk.CTkLabel(win, text="Product Activation Required",
                 font=F_MONO, text_color=C_TEXT_DIM).pack(pady=(4,16))

    ef = ctk.CTkFrame(win, fg_color=C_BG2, corner_radius=8, border_width=1, border_color=C_BORDER)
    ef.pack(fill="x", padx=60, pady=(0,8))
    ctk.CTkLabel(ef, text="Enter Serial Key:", font=F_LABEL_B,
                 text_color=C_TEXT_DIM).pack(anchor="w", padx=16, pady=(12,2))
    sv = ctk.StringVar()
    entry = ctk.CTkEntry(ef, textvariable=sv, font=("Consolas",14,"bold"),
                         text_color=C_CYAN, fg_color=C_BG, border_color=C_CYAN,
                         border_width=1, height=42, justify="center",
                         placeholder_text="XXXXX-XXXXX-XXXX-XXXXXX")
    entry.pack(fill="x", padx=16, pady=(0,14))
    entry.focus()

    att_lbl = ctk.CTkLabel(win, text=f"Attempts remaining: {MAX_ATTEMPTS}",
                            font=F_MONO, text_color=C_TEXT_DIM)
    att_lbl.pack(pady=(0,4))
    st_lbl = ctk.CTkLabel(win, text="", font=F_LABEL_B, text_color=C_RED)
    st_lbl.pack(pady=(0,10))

    def activate():
        global _attempt_count
        if _hash(sv.get()) == VALID_HASH:
            save_activation(); result["ok"] = True
            st_lbl.configure(text="✔  ACTIVATED SUCCESSFULLY", text_color=C_GREEN)
            entry.configure(border_color=C_GREEN)
            win.after(900, win.destroy)
        else:
            _attempt_count += 1
            rem = MAX_ATTEMPTS - _attempt_count
            att_lbl.configure(text=f"Attempts remaining: {rem}",
                               text_color=C_RED if rem<=1 else C_TEXT_DIM)
            entry.configure(border_color=C_RED); sv.set("")
            if _attempt_count >= MAX_ATTEMPTS:
                st_lbl.configure(text="✕  LOCKED — Too many attempts", text_color=C_RED)
                btn.configure(state="disabled"); entry.configure(state="disabled")
                win.after(2500, win.destroy)
            else:
                st_lbl.configure(text=f"✕  INVALID KEY ({rem} left)", text_color=C_RED)
                _shake(win)

    def _shake(w, n=0):
        if n >= 6: return
        w.geometry(f"+{w.winfo_x()+(8 if n%2==0 else -8)}+{w.winfo_y()}")
        w.after(40, lambda: _shake(w, n+1))

    btn = ctk.CTkButton(win, text="⬡  ACTIVATE", command=activate,
                        fg_color=C_BG2, hover_color=C_BG3, text_color=C_CYAN,
                        border_width=2, border_color=C_CYAN,
                        font=("Consolas",14,"bold"), height=44, width=200, corner_radius=6)
    btn.pack(pady=4)
    win.bind("<Return>", lambda e: activate())
    ctk.CTkButton(win, text="Exit", command=win.destroy, fg_color="transparent",
                  text_color=C_TEXT_DIM, hover_color=C_BG2, font=F_MONO, height=28).pack()
    win.mainloop()
    return result["ok"]

if not is_activated():
    if not show_serial_window():
        sys.exit(0)

# ══════════════════════════════════════════════════════════
#  KEYWORDS
# ══════════════════════════════════════════════════════════
KEYWORDS = [
    "password","pass","secret","private","bank","account","visa","mastercard",
    "credit","cvv","token","api_key","login","username","email","phone",
    "passport","backup","credentials","wallet","crypto","seed","mnemonic",
    "ssh","rsa","private_key","auth","bearer","jwt","autorun"
]

# ══════════════════════════════════════════════════════════
#  STATE
# ══════════════════════════════════════════════════════════
scan_running       = False
tray_thread        = None
total_scans_done   = 0
threats_blocked    = 0
quarantine_count   = 0
scan_history       = []
_known_usb         = set()
_auto_scan_enabled = True
_drive_lock        = threading.Lock()
_scan_lock         = threading.Lock()

_arduino        = None
_arduino_lock   = threading.Lock()
_arduino_port   = None
_arduino_status = "SEARCHING"
ARDUINO_BAUD    = 9600
ARDUINO_HELLO   = "CYBERSHIELD_HELLO"
ARDUINO_ACK     = "CYBERSHIELD_OK"

# ══════════════════════════════════════════════════════════
#  ARDUINO
# ══════════════════════════════════════════════════════════
def _try_port(port):
    """
    يحاول الاتصال بـ Arduino Nano على البورت المحدد.
    الـ Nano بيعمل reset لما تفتح الـ Serial —
    لازم تنتظر 2 ثانية قبل ما تبعت أي حاجة.
    """
    global _arduino, _arduino_port, _arduino_status
    s = None
    try:
        s = serial.Serial(port, ARDUINO_BAUD, timeout=2)
        # ✅ الـ Nano بيعمل reset عند فتح الـ port — انتظر 2 ثانية
        time.sleep(2.0)
        s.reset_input_buffer()

        # ابعت الـ handshake
        s.write((ARDUINO_HELLO + "\n").encode())
        s.flush()

        # انتظر الرد مرتين (أحياناً أول readline بيجيب garbage)
        for _ in range(2):
            line = s.readline().decode(errors="ignore").strip()
            if line == ARDUINO_ACK:
                with _arduino_lock:
                    _arduino = s
                    _arduino_port = port
                    _arduino_status = "CONNECTED"
                return True

        s.close()
    except Exception as e:
        try:
            if s: s.close()
        except Exception: pass
    return False

def _send_arduino(cmd):
    """بعت أمر للـ Arduino بأمان."""
    with _arduino_lock:
        if _arduino and _arduino.is_open:
            try:
                _arduino.write((cmd + "\n").encode())
                _arduino.flush()
            except Exception:
                pass

def _arduino_watcher():
    global _arduino, _arduino_port, _arduino_status
    while True:
        time.sleep(3)
        with _arduino_lock:
            alive = _arduino is not None and _arduino.is_open
        if alive:
            try:
                with _arduino_lock: _arduino.write(b"PING\n")
            except Exception:
                with _arduino_lock:
                    try: _arduino.close()
                    except Exception: pass
                    _arduino=None; _arduino_port=None; _arduino_status="DISCONNECTED"
                try: app.after(0, _refresh_arduino_ui)
                except Exception: pass
        else:
            if not SERIAL_AVAILABLE:
                with _arduino_lock: _arduino_status="NO_LIB"
                try: app.after(0, _refresh_arduino_ui)
                except Exception: pass
                time.sleep(10); continue
            for p in [x.device for x in serial.tools.list_ports.comports()]:
                if _try_port(p):
                    try: app.after(0, _refresh_arduino_ui)
                    except Exception: pass
                    break
            else:
                with _arduino_lock: _arduino_status="SEARCHING"
                try: app.after(0, _refresh_arduino_ui)
                except Exception: pass

# ══════════════════════════════════════════════════════════
#  USB DETECTION
# ══════════════════════════════════════════════════════════
def is_usb(p):
    if "removable" in p.opts.lower(): return True
    if os.name == "nt":
        import ctypes
        try: return ctypes.windll.kernel32.GetDriveTypeW(p.device.rstrip("\\")+"\\")==2
        except Exception: return False
    mp = p.mountpoint
    return mp.startswith("/media") or mp.startswith("/run/media") or mp.startswith("/Volumes")

def get_usb_drives():
    out=[]
    try:
        for p in psutil.disk_partitions(all=False):
            if is_usb(p):
                try:
                    u=psutil.disk_usage(p.mountpoint)
                    out.append({"device":p.device,"mountpoint":p.mountpoint,
                                "size_gb":round(u.total/(1024**3),1)})
                except Exception: pass
    except Exception: pass
    return out

def get_usb_mounts(): return {d["mountpoint"] for d in get_usb_drives()}

# ══════════════════════════════════════════════════════════
#  SCAN LOGIC
# ══════════════════════════════════════════════════════════
def analyse_single_file(fpath, real_mp):
    try:
        fname = os.path.basename(fpath)
        fsize = os.path.getsize(fpath)
        hits = []

        if fname.lower() == "autorun.inf":
            hits.append("autorun_exploit")

        if fsize > 0:
            try:
                with open(fpath, "rb") as f:
                    chunk = f.read(8192)
                    content = chunk.decode(errors="ignore").lower()
                    hits.extend([kw for kw in KEYWORDS if kw in content])
            except Exception: pass

        hits.extend([kw for kw in KEYWORDS if kw in fname.lower()])
        hits = list(set(hits))

        return {
            "name": os.path.relpath(fpath, real_mp),
            "path": os.path.abspath(fpath),
            "status": "SUSPICIOUS" if hits else "SAFE",
            "hits": hits,
            "size": fsize
        }
    except Exception:
        return None

def analyse_usb(mountpoint):
    results = []
    real_mp = os.path.realpath(mountpoint)
    file_list = []

    try:
        for dirpath, _, fnames in os.walk(real_mp):
            for fname in fnames:
                fpath = os.path.join(dirpath, fname)
                if QUARANTINE not in fpath:
                    file_list.append(fpath)

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(analyse_single_file, fp, real_mp) for fp in file_list]
            for future in futures:
                res = future.result()
                if res: results.append(res)
    except Exception: pass
    return results

def do_quarantine(filepath, filename):
    global quarantine_count, threats_blocked
    try:
        filepath = os.path.abspath(filepath)

        if not os.path.exists(filepath):
            return False

        safe_name = str(filename).replace("\\", "_").replace("/", "_")
        safe_name = safe_name.rstrip("_")
        target = os.path.join(QUARANTINE, safe_name + ".quar")

        if os.path.exists(target):
            base, _ = os.path.splitext(safe_name)
            target = os.path.join(QUARANTINE, f"{base}_{int(time.time())}.quar")

        shutil.move(filepath, target)
        quarantine_count += 1
        threats_blocked += 1
        return True
    except Exception as e:
        print(f"[Quarantine Error] {filepath} → {e}")
        return False

# ══════════════════════════════════════════════════════════
#  TRAY ICON
# ══════════════════════════════════════════════════════════
def create_tray_icon():
    if not TRAY_AVAILABLE: return
    img=Image.new("RGB",(64,64),(6,10,16))
    d=ImageDraw.Draw(img)
    d.ellipse((4,4,60,60),outline=(0,229,255),width=3)
    d.text((14,22),"T50",fill=(0,229,255))
    pystray.Icon("CS",img,"CYBER SHIELD",pystray.Menu(
        pystray.MenuItem("Open",  lambda i,it: app.after(0,app.deiconify)),
        pystray.MenuItem("Exit",  lambda i,it: (i.stop(), app.after(0,app.destroy)))
    )).run()

def on_close():
    global tray_thread
    if stay_bg_var.get() and TRAY_AVAILABLE:
        app.withdraw()
        if tray_thread is None or not tray_thread.is_alive():
            tray_thread=threading.Thread(target=create_tray_icon,daemon=True)
            tray_thread.start()
    else:
        app.destroy()

# ══════════════════════════════════════════════════════════
#  ROOT WINDOW
# ══════════════════════════════════════════════════════════
app=ctk.CTk()
app.geometry("1400x900"); app.minsize(1200,780)
app.title("TEAM 50 // CYBER SHIELD v2.0")
app.configure(fg_color=C_BG)

def sep(p,color=C_BORDER,pady=(4,4)):
    ctk.CTkFrame(p,height=1,fg_color=color).pack(fill="x",pady=pady)

# ── Topbar ──
topbar=ctk.CTkFrame(app,height=56,fg_color="#070D16",corner_radius=0)
topbar.pack(fill="x",side="top"); topbar.pack_propagate(False)
ctk.CTkLabel(topbar,text="⬡  TEAM 50  //  CYBER SHIELD  v2.0",
             font=("Consolas",17,"bold"),text_color=C_CYAN).pack(side="left",padx=24)
ctk.CTkLabel(topbar,text="  ✔ ACTIVATED  ",font=("Consolas",10,"bold"),
             text_color=C_BG,fg_color=C_CYAN,corner_radius=4).pack(side="left",padx=4)
top_right=ctk.CTkFrame(topbar,fg_color="transparent"); top_right.pack(side="right",padx=20)
clock_lbl=ctk.CTkLabel(top_right,text="",font=F_LABEL_B,text_color=C_TEXT_DIM)
clock_lbl.pack(side="right",padx=(16,0))
threat_badge=ctk.CTkLabel(top_right,text="  ● SECURE  ",font=F_LABEL_B,
                           text_color=C_BG,fg_color=C_GREEN,corner_radius=4)
threat_badge.pack(side="right",padx=4)
arduino_badge=ctk.CTkLabel(top_right,text="  ⬡ ARD: SEARCHING  ",
                            font=("Consolas",10,"bold"),text_color=C_BG,
                            fg_color=C_TEXT_DIM,corner_radius=4)
arduino_badge.pack(side="right",padx=4)

# ── Body + Sidebar ──
body=ctk.CTkFrame(app,fg_color=C_BG,corner_radius=0); body.pack(fill="both",expand=True)
sidebar=ctk.CTkFrame(body,width=220,fg_color="#070D16",corner_radius=0)
sidebar.pack(side="left",fill="y"); sidebar.pack_propagate(False)
ctk.CTkLabel(sidebar,text="",font=("Consolas",5)).pack(pady=6)
ctk.CTkLabel(sidebar,text="◈",font=("Consolas",52,"bold"),text_color=C_CYAN).pack(pady=(10,0))
ctk.CTkLabel(sidebar,text="CYBER SHIELD",font=("Consolas",11,"bold"),text_color=C_CYAN).pack()
ctk.CTkLabel(sidebar,text="TEAM  50",font=("Consolas",9),text_color=C_TEXT_DIM).pack(pady=(0,16))
sep(sidebar)

nav_buttons={}
def nstyle(active=False):
    return {"fg_color":C_BG3 if active else "transparent","text_color":C_CYAN if active else C_TEXT,
            "hover_color":C_BG3,"anchor":"w","corner_radius":4,"font":F_LABEL_B,"height":40}
def make_nav(label,key,icon):
    b=ctk.CTkButton(sidebar,text=f" {icon}  {label}",command=lambda:switch_view(key),**nstyle())
    b.pack(fill="x",padx=10,pady=2); nav_buttons[key]=b
make_nav("Dashboard",   "dashboard",   "◉")
make_nav("USB Scanner", "scanner",    "⬡")
make_nav("Threats",     "threats",    "⚠")
make_nav("Quarantine",  "quarantine", "⊘")
make_nav("Scan History","history",    "▤")
make_nav("Settings",    "settings",   "⚙")
sep(sidebar)
sbf=ctk.CTkFrame(sidebar,fg_color="transparent"); sbf.pack(fill="x",padx=14,pady=10)
def sbstat(p,title):
    r=ctk.CTkFrame(p,fg_color="transparent"); r.pack(fill="x",pady=2)
    ctk.CTkLabel(r,text=title,font=F_MONO,text_color=C_TEXT_DIM,anchor="w").pack(side="left")
    l=ctk.CTkLabel(r,text="0",font=F_LABEL_B,text_color=C_CYAN,anchor="e"); l.pack(side="right"); return l
sb_total=sbstat(sbf,"Total scans"); sb_block=sbstat(sbf,"Blocked"); sb_quar=sbstat(sbf,"Quarantined")
sep(sidebar)
arduino_sb=ctk.CTkLabel(sidebar,text="⬡  ARD: SEARCHING",font=F_MONO,text_color=C_TEXT_DIM)
arduino_sb.pack(pady=8)
ctk.CTkLabel(sidebar,text="",font=("Consolas",2)).pack(expand=True)
stay_bg_var=ctk.BooleanVar(value=True)
ctk.CTkSwitch(sidebar,text="Run in background",variable=stay_bg_var,font=F_MONO,
              progress_color=C_CYAN,button_color=C_CYAN,text_color=C_TEXT_DIM).pack(padx=14,pady=(0,14))

main_area=ctk.CTkFrame(body,fg_color=C_BG,corner_radius=0)
main_area.pack(side="right",fill="both",expand=True)
views={}
def make_view(k):
    f=ctk.CTkScrollableFrame(main_area,fg_color=C_BG,scrollbar_button_color=C_BG3)
    views[k]=f; return f
v_dash=make_view("dashboard"); v_scan=make_view("scanner"); v_threats=make_view("threats")
v_quar=make_view("quarantine"); v_hist=make_view("history"); v_settings=make_view("settings")

def switch_view(key):
    for f in views.values(): f.pack_forget()
    views[key].pack(fill="both",expand=True,padx=20,pady=10)
    for k,b in nav_buttons.items(): b.configure(**nstyle(k==key))
    if key == "quarantine":
        refresh_quarantine()
    elif key == "history":
        refresh_history()

def stitle(p,text,color=C_CYAN):
    r=ctk.CTkFrame(p,fg_color="transparent"); r.pack(fill="x",pady=(14,4))
    ctk.CTkLabel(r,text=f"▸ {text}",font=F_HEADING,text_color=color).pack(side="left")
    ctk.CTkFrame(r,height=1,fg_color=color).pack(side="left",fill="x",expand=True,padx=(10,0))

# ══════════════════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════════════════
stitle(v_dash,"SYSTEM OVERVIEW")
mg=ctk.CTkFrame(v_dash,fg_color="transparent"); mg.pack(fill="x")
def mcard(p,title,val,color,col):
    c=ctk.CTkFrame(p,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=color)
    c.grid(row=0,column=col,sticky="nsew",padx=6,pady=4); p.columnconfigure(col,weight=1)
    ctk.CTkFrame(c,height=3,fg_color=color,corner_radius=0).pack(fill="x")
    ctk.CTkLabel(c,text=title,font=F_MONO,text_color=C_TEXT_DIM).pack(pady=(10,0))
    v=ctk.CTkLabel(c,text=val,font=F_BIG,text_color=color); v.pack(pady=(4,14)); return v
d_files=mcard(mg,"USB FILES","—",C_CYAN,0); d_threats=mcard(mg,"THREATS","—",C_RED,1)
d_safe=mcard(mg,"SAFE FILES","—",C_GREEN,2); d_blocked=mcard(mg,"TOTAL BLOCKED","0",C_MAGENTA,3)

stitle(v_dash,"ARDUINO HARDWARE")
ap=ctk.CTkFrame(v_dash,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_BORDER)
ap.pack(fill="x",pady=4)
ai=ctk.CTkFrame(ap,fg_color="transparent"); ai.pack(fill="x",padx=20,pady=14)
ard_icon=ctk.CTkLabel(ai,text="⬡",font=("Consolas",42,"bold"),text_color=C_TEXT_DIM)
ard_icon.pack(side="left",padx=(0,20))
ac=ctk.CTkFrame(ai,fg_color="transparent"); ac.pack(side="left",fill="x",expand=True)
ard_st=ctk.CTkLabel(ac,text="Searching for Arduino...",font=F_MED,text_color=C_TEXT_DIM); ard_st.pack(anchor="w")
ard_port_lbl=ctk.CTkLabel(ac,text="Port: —",font=F_MONO,text_color=C_TEXT_DIM); ard_port_lbl.pack(anchor="w")
ctk.CTkLabel(ac,text="GREEN=SAFE  |  RED+BUZZER=THREAT  |  BLINK=SCANNING",
             font=F_MONO,text_color=C_TEXT_DIM).pack(anchor="w",pady=(4,0))
ard_pill=ctk.CTkLabel(ai,text="  ◌ SEARCHING  ",font=F_LABEL_B,text_color=C_BG,
                       fg_color=C_TEXT_DIM,corner_radius=4)
ard_pill.pack(side="right",padx=10)

def _refresh_arduino_ui():
    with _arduino_lock: st=_arduino_status; port=_arduino_port
    if st=="CONNECTED":      col=C_GREEN;    pill=f"  ✔ {port}  "; txt=f"Arduino Connected — {port}"
    elif st=="DISCONNECTED": col=C_RED;      pill="  ✕ DISCONNECTED  "; txt="Disconnected — Reconnecting..."
    elif st=="NO_LIB":       col=C_YELLOW;   pill="  ⚠ NO pyserial  "; txt="pip install pyserial"
    else:                    col=C_TEXT_DIM; pill="  ◌ SEARCHING  "; txt="Searching for Arduino..."
    ard_icon.configure(text_color=col); ard_st.configure(text=txt,text_color=col)
    ard_port_lbl.configure(text=f"Port: {port or '—'}")
    ard_pill.configure(text=pill,fg_color=col,text_color=C_BG)
    arduino_badge.configure(text=f"  ⬡ {st}  ",fg_color=col,text_color=C_BG)
    arduino_sb.configure(text=f"⬡  ARD: {st}",text_color=col)

stitle(v_dash,"USB DEVICE")
up=ctk.CTkFrame(v_dash,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_BORDER)
up.pack(fill="x",pady=4)
ur=ctk.CTkFrame(up,fg_color="transparent"); ur.pack(fill="x",padx=20,pady=14)
usb_icon=ctk.CTkLabel(ur,text="◫",font=("Consolas",42,"bold"),text_color=C_TEXT_DIM)
usb_icon.pack(side="left",padx=(0,20))
uc=ctk.CTkFrame(ur,fg_color="transparent"); uc.pack(side="left",fill="x",expand=True)
def irow(p,label,init="—"):
    r=ctk.CTkFrame(p,fg_color="transparent"); r.pack(fill="x",pady=2)
    ctk.CTkLabel(r,text=f"{label}:",font=F_MONO,text_color=C_TEXT_DIM,width=120,anchor="w").pack(side="left")
    v=ctk.CTkLabel(r,text=init,font=F_LABEL_B,text_color=C_TEXT,anchor="w"); v.pack(side="left"); return v
usb_dev=irow(uc,"Device"); usb_size=irow(uc,"Size"); usb_last=irow(uc,"Last scan")
usb_pill=ctk.CTkLabel(ur,text="  ✕ DISCONNECTED  ",font=F_LABEL_B,text_color=C_BG,
                       fg_color=C_TEXT_DIM,corner_radius=4); usb_pill.pack(side="right",padx=10)

stitle(v_dash,"THREAT LEVEL")
gf=ctk.CTkFrame(v_dash,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_BORDER)
gf.pack(fill="x",pady=4)
gi=ctk.CTkFrame(gf,fg_color="transparent"); gi.pack(fill="x",padx=20,pady=16)
threat_lbl=ctk.CTkLabel(gi,text="LOW",font=("Consolas",32,"bold"),text_color=C_GREEN)
threat_lbl.pack(side="left",padx=(0,20))
gr=ctk.CTkFrame(gi,fg_color="transparent"); gr.pack(side="left",fill="x",expand=True)
risk_pct_lbl=ctk.CTkLabel(gr,text="Risk: 0%",font=F_LABEL_B,text_color=C_TEXT_DIM); risk_pct_lbl.pack(anchor="w")
risk_bar=ctk.CTkProgressBar(gr,height=16,corner_radius=4,progress_color=C_GREEN); risk_bar.pack(fill="x",pady=6); risk_bar.set(0)
threat_desc=ctk.CTkLabel(gr,text="All systems nominal.",font=F_MONO,text_color=C_TEXT_DIM); threat_desc.pack(anchor="w")

stitle(v_dash,"QUICK ACTIONS")
qa=ctk.CTkFrame(v_dash,fg_color="transparent"); qa.pack(fill="x",pady=4)
def qbtn(p,text,color,cmd,col):
    b=ctk.CTkButton(p,text=text,command=cmd,fg_color=C_BG2,hover_color=C_BG3,
                    text_color=color,font=F_LABEL_B,border_width=1,border_color=color,
                    corner_radius=6,height=46)
    b.grid(row=0,column=col,sticky="nsew",padx=6); p.columnconfigure(col,weight=1)

# ══════════════════════════════════════════════════════════
#  SCANNER CORE LOGIC
# ══════════════════════════════════════════════════════════
def update_stats():
    sb_total.configure(text=str(total_scans_done))
    sb_block.configure(text=str(threats_blocked))
    sb_quar.configure(text=str(quarantine_count))
    d_blocked.configure(text=str(threats_blocked))

def _update_usb_dashboard(drives):
    """✅ FIX 2: تحديث USB section في الـ Dashboard"""
    if drives:
        d = drives[0]
        usb_dev.configure(text=d["device"], text_color=C_TEXT)
        usb_size.configure(text=f"{d['size_gb']} GB", text_color=C_TEXT)
        usb_icon.configure(text_color=C_CYAN)
        usb_pill.configure(text="  ✔ CONNECTED  ", fg_color=C_GREEN, text_color=C_BG)
    else:
        usb_dev.configure(text="—", text_color=C_TEXT_DIM)
        usb_size.configure(text="—", text_color=C_TEXT_DIM)
        usb_last.configure(text="—", text_color=C_TEXT_DIM)
        usb_icon.configure(text_color=C_TEXT_DIM)
        usb_pill.configure(text="  ✕ DISCONNECTED  ", fg_color=C_TEXT_DIM, text_color=C_BG)

def start_scan(mountpoint, device_name):
    global scan_running, total_scans_done
    if scan_running: return
    scan_running = True

    # ✅ FIX 3: تحديث scan_dir_lbl قبل بدء الفحص
    app.after(0, lambda: scan_dir_lbl.configure(text=f"Target: {mountpoint}"))

    def run():
        global total_scans_done
        _send_arduino("SCAN_START")
        app.after(0, lambda: scan_st_lbl.configure(text="SCANNING...", text_color=C_ORANGE))
        app.after(0, lambda: scan_prog.set(0.1))

        results = analyse_usb(mountpoint)
        sus = [r for r in results if r["status"] == "SUSPICIOUS"]
        safe_files = [r for r in results if r["status"] == "SAFE"]

        total_scans_done += 1
        scan_history.append((
            datetime.now().strftime("%H:%M:%S"),
            len(results), len(safe_files), len(sus)
        ))

        app.after(0, lambda: finalize_scan(results, sus, mountpoint, device_name))

    threading.Thread(target=run, daemon=True).start()

def finalize_scan(results, sus, mountpoint, device_name):
    global scan_running
    scan_running = False
    scan_prog.set(1.0)
    scan_st_lbl.configure(text="SCAN COMPLETE", text_color=C_GREEN)
    scan_cnt_lbl.configure(text=f"Files scanned: {len(results)}")

    d_files.configure(text=str(len(results)))
    d_threats.configure(text=str(len(sus)))
    d_safe.configure(text=str(len(results)-len(sus)))

    # ✅ FIX 4: تحديث USB last scan
    usb_dev.configure(text=device_name, text_color=C_TEXT)
    usb_last.configure(text=datetime.now().strftime("%Y-%m-%d %H:%M"), text_color=C_TEXT)

    update_stats()
    refresh_history()
    update_threats_view(sus, results)

    # ✅ FIX 5: تحديث result_list في Scanner view
    populate_result_list(results)

    if sus:
        _send_arduino("THREAT")
        threat_badge.configure(text="  ● THREAT  ", fg_color=C_RED)
        show_threat_popup(sus, results)
    else:
        _send_arduino("SAFE")
        threat_badge.configure(text="  ● SECURE  ", fg_color=C_GREEN)

def go_scan():
    drives=get_usb_drives()
    if not drives:
        mb.showwarning("No USB","لا يوجد USB متوصل.")
        return
    switch_view("scanner")
    start_scan(drives[0]["mountpoint"], drives[0]["device"])

qbtn(qa,"⬡  SCAN USB NOW",    C_CYAN,    go_scan,                          0)
qbtn(qa,"⊘  VIEW QUARANTINE", C_MAGENTA,lambda:switch_view("quarantine"),  1)
qbtn(qa,"▤  SCAN HISTORY",    C_PURPLE, lambda:switch_view("history"),     2)
qbtn(qa,"⚙  SETTINGS",        C_YELLOW, lambda:switch_view("settings"),    3)

# ══════════════════════════════════════════════════════════
#  SCANNER VIEW UI
# ══════════════════════════════════════════════════════════
stitle(v_scan,"USB SCANNER",C_CYAN)
st2=ctk.CTkFrame(v_scan,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_CYAN)
st2.pack(fill="x",pady=4)
sti=ctk.CTkFrame(st2,fg_color="transparent"); sti.pack(fill="x",padx=20,pady=16)
scan_circle=ctk.CTkButton(sti,text="◈\nSCAN\nNOW",command=go_scan,
                           width=160,height=160,corner_radius=80,border_width=3,
                           border_color=C_CYAN,fg_color=C_BG,text_color=C_CYAN,
                           hover_color="#0A1828",font=("Consolas",18,"bold"))
scan_circle.pack(side="left",padx=(0,30))
ssc=ctk.CTkFrame(sti,fg_color="transparent"); ssc.pack(side="left",fill="x",expand=True)
scan_st_lbl=ctk.CTkLabel(ssc,text="READY TO SCAN",font=("Consolas",20,"bold"),text_color=C_CYAN); scan_st_lbl.pack(anchor="w")
scan_prog=ctk.CTkProgressBar(ssc,height=12,corner_radius=4,progress_color=C_CYAN); scan_prog.pack(fill="x",pady=10); scan_prog.set(0)
scan_dir_lbl=ctk.CTkLabel(ssc,text="Target: —",font=F_MONO,text_color=C_TEXT_DIM); scan_dir_lbl.pack(anchor="w")
scan_cnt_lbl=ctk.CTkLabel(ssc,text="Files scanned: 0",font=F_LABEL_B,text_color=C_TEXT); scan_cnt_lbl.pack(anchor="w",pady=(6,0))

stitle(v_scan,"SCAN RESULTS",C_CYAN)
rh=ctk.CTkFrame(v_scan,fg_color=C_BG3,corner_radius=6); rh.pack(fill="x",pady=(0,2))
for ct,cw in [("FILENAME",300),("SIZE",100),("STATUS",120),("KEYWORDS HIT",300),("ACTION",120)]:
    ctk.CTkLabel(rh,text=ct,font=F_LABEL_B,text_color=C_TEXT_DIM,width=cw,anchor="w").pack(side="left",padx=8,pady=6)
result_list=ctk.CTkFrame(v_scan,fg_color=C_BG2,corner_radius=6); result_list.pack(fill="x")

# ✅ FIX 5: دالة تملأ result_list بعد كل scan
def populate_result_list(results):
    # امسح الـ widgets القديمة
    for widget in result_list.winfo_children():
        widget.destroy()

    if not results:
        ctk.CTkLabel(result_list, text="  No files scanned.", font=F_MONO,
                     text_color=C_TEXT_DIM).pack(pady=10)
        return

    for r in results:
        is_sus = r["status"] == "SUSPICIOUS"
        row_color = "#1A0A0A" if is_sus else C_BG2
        row_border = C_RED if is_sus else C_BORDER

        row = ctk.CTkFrame(result_list, fg_color=row_color, corner_radius=4,
                           border_width=1, border_color=row_border)
        row.pack(fill="x", padx=4, pady=2)

        # Filename
        name_short = r["name"][-38:] if len(r["name"]) > 40 else r["name"]
        ctk.CTkLabel(row, text=name_short, font=F_MONO,
                     text_color=C_RED if is_sus else C_TEXT,
                     width=300, anchor="w").pack(side="left", padx=8, pady=6)

        # Size
        size_kb = round(r["size"] / 1024, 1)
        ctk.CTkLabel(row, text=f"{size_kb} KB", font=F_MONO,
                     text_color=C_TEXT_DIM, width=100, anchor="w").pack(side="left", padx=4)

        # Status
        st_color = C_RED if is_sus else C_GREEN
        ctk.CTkLabel(row, text=r["status"], font=F_LABEL_B,
                     text_color=st_color, width=120, anchor="w").pack(side="left", padx=4)

        # Keywords
        kw_text = ", ".join(r["hits"])[:40] if r["hits"] else "—"
        ctk.CTkLabel(row, text=kw_text, font=F_MONO,
                     text_color=C_ORANGE if r["hits"] else C_TEXT_DIM,
                     width=300, anchor="w").pack(side="left", padx=4)

        # Action button
        if is_sus:
            def make_quar_cmd(file_r=r):
                def cmd():
                    if do_quarantine(file_r["path"], file_r["name"]):
                        refresh_quarantine()
                        update_stats()
                        populate_result_list([x for x in results if x["path"] != file_r["path"]])
                        mb.showinfo("✔", f"تم نقل الملف للـ Quarantine.")
                    else:
                        mb.showerror("Error", "فشل نقل الملف.")
                return cmd
            ctk.CTkButton(row, text="⊘ Quarantine", command=make_quar_cmd(),
                          fg_color=C_BG3, text_color=C_RED, border_width=1,
                          border_color=C_RED, font=F_MONO, height=28, width=110).pack(side="left", padx=4)
        else:
            ctk.CTkLabel(row, text="✔ Clean", font=F_MONO,
                         text_color=C_GREEN, width=110, anchor="w").pack(side="left", padx=4)

# ══════════════════════════════════════════════════════════
#  THREATS VIEW
# ══════════════════════════════════════════════════════════
stitle(v_threats,"THREAT ANALYSIS",C_RED)
ts=ctk.CTkFrame(v_threats,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_RED); ts.pack(fill="x",pady=4)
ti=ctk.CTkFrame(ts,fg_color="transparent"); ti.pack(fill="x",padx=20,pady=14)
thr_cnt=ctk.CTkLabel(ti,text="0",font=("Consolas",56,"bold"),text_color=C_RED); thr_cnt.pack(side="left",padx=(0,20))
tif=ctk.CTkFrame(ti,fg_color="transparent"); tif.pack(side="left")
thr_lvl=ctk.CTkLabel(tif,text="THREAT LEVEL: LOW",font=F_MED,text_color=C_GREEN); thr_lvl.pack(anchor="w")
thr_risk=ctk.CTkLabel(tif,text="Leak risk: 0%",font=F_LABEL_B,text_color=C_TEXT_DIM); thr_risk.pack(anchor="w")
thr_blk=ctk.CTkLabel(tif,text="Blocked: 0",font=F_LABEL_B,text_color=C_TEXT_DIM); thr_blk.pack(anchor="w")
stitle(v_threats,"SUSPICIOUS FILES",C_RED)
threats_box=ctk.CTkTextbox(v_threats,height=360,fg_color=C_BG2,text_color=C_RED,font=("Consolas",12),border_width=1,border_color=C_BORDER)
threats_box.pack(fill="x",pady=4)

def update_threats_view(sus_files, all_results):
    total = len(all_results)
    sus_count = len(sus_files)
    risk_pct = int((sus_count / total * 100) if total > 0 else 0)

    thr_cnt.configure(text=str(sus_count))
    thr_risk.configure(text=f"Leak risk: {risk_pct}%")
    thr_blk.configure(text=f"Blocked: {threats_blocked}")

    if sus_count == 0:
        thr_lvl.configure(text="THREAT LEVEL: LOW", text_color=C_GREEN)
    elif sus_count <= 3:
        thr_lvl.configure(text="THREAT LEVEL: MEDIUM", text_color=C_YELLOW)
    else:
        thr_lvl.configure(text="THREAT LEVEL: HIGH", text_color=C_RED)

    threats_box.configure(state="normal")
    threats_box.delete("0.0", "end")
    if not sus_files:
        threats_box.insert("end", "  ✔  No threats detected.\n")
    else:
        for r in sus_files:
            threats_box.insert("end", f"  ⚠  {r['name']}\n")
            threats_box.insert("end", f"      🔑 Keywords: {', '.join(r['hits'])}\n")
            threats_box.insert("end", f"      📁 Path: {r['path']}\n\n")
    threats_box.configure(state="disabled")

    risk_bar.set(min(risk_pct / 100, 1.0))
    risk_pct_lbl.configure(text=f"Risk: {risk_pct}%")
    risk_color = C_GREEN if risk_pct == 0 else C_YELLOW if risk_pct < 30 else C_RED
    risk_bar.configure(progress_color=risk_color)
    threat_lbl.configure(
        text="LOW" if risk_pct == 0 else "MEDIUM" if risk_pct < 30 else "HIGH",
        text_color=risk_color
    )

# ══════════════════════════════════════════════════════════
#  QUARANTINE VIEW
# ══════════════════════════════════════════════════════════
stitle(v_quar,"QUARANTINE VAULT",C_MAGENTA)
qi=ctk.CTkFrame(v_quar,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_MAGENTA); qi.pack(fill="x",pady=4)
qii=ctk.CTkFrame(qi,fg_color="transparent"); qii.pack(fill="x",padx=20,pady=14)
quar_cnt=ctk.CTkLabel(qii,text="0 files isolated",font=F_MED,text_color=C_MAGENTA); quar_cnt.pack(side="left")
ctk.CTkLabel(qii,text=f"Vault: {QUARANTINE}",font=F_MONO,text_color=C_TEXT_DIM).pack(side="right")
quar_box=ctk.CTkTextbox(v_quar,height=400,fg_color=C_BG2,text_color=C_MAGENTA,font=("Consolas",12),border_width=1,border_color=C_BORDER)
quar_box.pack(fill="x",pady=4)

def refresh_quarantine():
    quar_box.configure(state="normal")
    quar_box.delete("0.0","end")
    if not os.path.exists(QUARANTINE):
        quar_box.insert("end","  [ Vault folder not found ]\n")
        quar_box.configure(state="disabled")
        return
    files=[f for f in os.listdir(QUARANTINE) if f.endswith(".quar")]
    quar_cnt.configure(text=f"{len(files)} files isolated")
    if not files:
        quar_box.insert("end","  [ Empty — No files quarantined yet ]\n")
    else:
        for f in files:
            try:
                sz=os.path.getsize(os.path.join(QUARANTINE,f))
                quar_box.insert("end",f"  ⊘  {f:<50}  {sz:>8} bytes\n")
            except: pass
    quar_box.configure(state="disabled")

# ══════════════════════════════════════════════════════════
#  HISTORY VIEW
# ══════════════════════════════════════════════════════════
stitle(v_hist,"SCAN HISTORY",C_PURPLE)
hist_box=ctk.CTkTextbox(v_hist,height=500,fg_color=C_BG2,text_color=C_TEXT,font=("Consolas",12),border_width=1,border_color=C_BORDER)
hist_box.pack(fill="x",pady=4)

def refresh_history():
    hist_box.configure(state="normal")  # ✅ FIX 6: كان بدون state="normal" — يسبب خطأ
    hist_box.delete("0.0","end")
    if not scan_history:
        hist_box.insert("end","  No scans yet.\n")
    else:
        hist_box.insert("end",f"  {'TIME':<12}  {'TOTAL':>6}  {'SAFE':>6}  {'THREATS':>8}\n")
        hist_box.insert("end","  "+"─"*40+"\n")
        for t,tot,safe,sus in reversed(scan_history):
            color_tag = "threat" if sus > 0 else "safe"
            hist_box.insert("end",f"  {t:<12}  {tot:>6}  {safe:>6}  {sus:>8}\n")
    hist_box.configure(state="disabled")

# ══════════════════════════════════════════════════════════
#  SETTINGS VIEW
# ══════════════════════════════════════════════════════════
stitle(v_settings,"SETTINGS",C_YELLOW)
def srow(p,label,wb):
    r=ctk.CTkFrame(p,fg_color=C_BG2,corner_radius=6,border_width=1,border_color=C_BORDER); r.pack(fill="x",pady=4)
    i=ctk.CTkFrame(r,fg_color="transparent"); i.pack(fill="x",padx=20,pady=12)
    ctk.CTkLabel(i,text=label,font=F_LABEL_B,text_color=C_TEXT,width=240,anchor="w").pack(side="left")
    wb(i)
auto_scan_var=ctk.BooleanVar(value=True)
def _sw(p): ctk.CTkSwitch(p,text="",variable=stay_bg_var,progress_color=C_CYAN,button_color=C_CYAN).pack(side="right")
def _sw2(p):
    def t():
        global _auto_scan_enabled; _auto_scan_enabled=auto_scan_var.get()
    ctk.CTkSwitch(p,text="",variable=auto_scan_var,command=t,progress_color=C_YELLOW,button_color=C_YELLOW).pack(side="right")
srow(v_settings,"Run in background on close",_sw)
srow(v_settings,"Auto-scan on USB insert",_sw2)
stitle(v_settings,"ARDUINO",C_YELLOW)
af2=ctk.CTkFrame(v_settings,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_BORDER); af2.pack(fill="x",pady=4)
ai2=ctk.CTkFrame(af2,fg_color="transparent"); ai2.pack(fill="x",padx=20,pady=14)
ctk.CTkLabel(ai2,text="Auto-detects & reconnects on any COM port.",font=F_MONO,text_color=C_TEXT_DIM).pack(side="left")
def test_ard():
    _send_arduino("TEST"); mb.showinfo("Test","TEST sent to Arduino.")
ctk.CTkButton(ai2,text="Test Arduino",command=test_ard,fg_color=C_BG3,text_color=C_CYAN,
              border_width=1,border_color=C_CYAN,font=F_LABEL_B,height=32).pack(side="right")
stitle(v_settings,"LICENSE",C_YELLOW)
lf=ctk.CTkFrame(v_settings,fg_color=C_BG2,corner_radius=8,border_width=1,border_color=C_BORDER); lf.pack(fill="x",pady=4)
li=ctk.CTkFrame(lf,fg_color="transparent"); li.pack(fill="x",padx=20,pady=14)
ctk.CTkLabel(li,text=f"Serial: {MASTER_SERIAL[:8]}••••••••••",font=F_MONO,text_color=C_TEXT_DIM).pack(side="left")
def deactivate():
    try: os.remove(LICENSE_FILE)
    except Exception: pass
    mb.showinfo("Reset","License removed. Restart app."); app.destroy()
ctk.CTkButton(li,text="Deactivate",command=deactivate,fg_color=C_BG3,text_color=C_RED,
              border_width=1,border_color=C_RED,font=F_LABEL_B,height=32).pack(side="right")

# ══════════════════════════════════════════════════════════
#  THREAT POPUP
# ══════════════════════════════════════════════════════════
def show_threat_popup(sus_files, all_results):
    if not sus_files: return
    popup=ctk.CTkToplevel(app)
    popup.title("⚠ THREATS DETECTED")
    popup.geometry("620x520"); popup.configure(fg_color=C_BG)
    popup.attributes("-topmost",True); popup.resizable(False,False); popup.grab_set()
    popup.update_idletasks()
    popup.geometry(f"+{app.winfo_x()+app.winfo_width()//2-310}+{app.winfo_y()+app.winfo_height()//2-260}")
    ctk.CTkFrame(popup,height=4,fg_color=C_RED,corner_radius=0).pack(fill="x")
    ctk.CTkLabel(popup,text="⚠",font=("Consolas",52,"bold"),text_color=C_RED).pack(pady=(14,0))
    ctk.CTkLabel(popup,text=f"تم اكتشاف  {len(sus_files)}  ملف مشبوه",
                 font=("Consolas",15,"bold"),text_color=C_RED).pack()
    ctk.CTkLabel(popup,text="اختر الإجراء — البرنامج لن يتصرف بدون إذنك",
                 font=F_MONO,text_color=C_TEXT_DIM).pack(pady=(4,10))
    lb=ctk.CTkTextbox(popup,height=200,fg_color=C_BG2,text_color=C_RED,
                      font=("Consolas",11),border_width=1,border_color=C_BORDER)
    lb.pack(fill="x",padx=20,pady=(0,14))
    for r in sus_files:
        lb.insert("end",f"  ⚠  {r['name']}\n      🔑 {', '.join(r['hits'])}\n\n")
    lb.configure(state="disabled")
    br=ctk.CTkFrame(popup,fg_color="transparent"); br.pack(pady=6)

    # snapshot of sus_files at popup creation time
    _sus_snapshot = list(sus_files)

    def q_all():
        c = 0
        for r in _sus_snapshot:
            path = r["path"]
            if os.path.exists(path):
                if do_quarantine(path, r["name"]):
                    c += 1
            else:
                print(f"[Skip] File not found: {path}")
        _send_arduino("SAFE")
        refresh_quarantine()
        update_stats()
        if c == len(_sus_snapshot):
            threat_badge.configure(text="  ● SECURE  ", fg_color=C_GREEN)
        popup.destroy()
        mb.showinfo("✔ Done", f"تم نقل {c} من {len(_sus_snapshot)} ملف للـ Quarantine.")

    def ignore():
        _send_arduino("IGNORED")
        mb.showwarning("Ignored","تم التجاهل."); popup.destroy()

    ctk.CTkButton(br,text=f"⊘  QUARANTINE ALL ({len(sus_files)})",command=q_all,
                  fg_color=C_BG2,hover_color=C_BG3,text_color=C_RED,
                  border_width=2,border_color=C_RED,font=("Consolas",13,"bold"),
                  height=46,width=260).pack(side="left",padx=6)
    ctk.CTkButton(br,text="✓  IGNORE",command=ignore,
                  fg_color=C_BG2,hover_color=C_BG3,text_color=C_TEXT_DIM,
                  border_width=1,border_color=C_BORDER,font=("Consolas",12),
                  height=46,width=110).pack(side="left",padx=6)

# ══════════════════════════════════════════════════════════
#  WATCHERS
# ══════════════════════════════════════════════════════════
def usb_watcher():
    global _known_usb
    _known_usb = get_usb_mounts()
    # ✅ FIX 7: تحديث USB dashboard عند البدء
    drives = get_usb_drives()
    app.after(0, lambda: _update_usb_dashboard(drives))

    while True:
        time.sleep(2)
        current = get_usb_mounts()
        new_drives = current - _known_usb
        removed_drives = _known_usb - current

        if new_drives or removed_drives:
            # ✅ FIX 7 cont: تحديث USB panel عند وصل/فصل
            cur_drives = get_usb_drives()
            app.after(0, lambda d=cur_drives: _update_usb_dashboard(d))

        if new_drives and _auto_scan_enabled:
            for drv in new_drives:
                app.after(0, lambda d=drv: start_scan(d, "Auto-Detected"))

        _known_usb = current

def clock_watcher():
    while True:
        now = datetime.now().strftime("%H:%M:%S")
        try: app.after(0, lambda t=now: clock_lbl.configure(text=t))
        except: break
        time.sleep(1)

# ── Start Threads ──
threading.Thread(target=_arduino_watcher, daemon=True).start()
threading.Thread(target=usb_watcher, daemon=True).start()
threading.Thread(target=clock_watcher, daemon=True).start()

app.protocol("WM_DELETE_WINDOW", on_close)
switch_view("dashboard")
refresh_quarantine()
update_stats()

app.mainloop()
