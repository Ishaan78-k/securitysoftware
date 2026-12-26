"""Visible monitoring agent. Acts only while your examination is active. Close the window to stop."""
import ctypes, io, os, platform, subprocess, sys, time, tkinter as tk
from tkinter import messagebox, simpledialog
from pathlib import Path

import httpx
from PIL import ImageGrab

RESTRICTED = {"msedge.exe", "opera.exe", "firefox.exe", "brave.exe", "whatsapp.exe", "whatsapp.root.exe", "telegram.exe", "discord.exe", "anydesk.exe", "teamviewer.exe"}
FLAG = Path.home() / ".secureexam_active"
root = tk.Tk()
root.title("SecureExam Agent")
HOME = Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent
CONFIG = HOME / "server.txt"

def ask(prompt, **kw):
    value = simpledialog.askstring("SecureExam Agent", prompt, parent=root, **kw)
    if not value:
        sys.exit()
    return value.strip()

server = CONFIG.read_text().strip() if CONFIG.exists() else ask("Server address, e.g. http://192.168.1.10:8000")
api = httpx.Client(base_url=server.rstrip("/") + "/api", timeout=15, trust_env=False)
try:
    r = api.post("/auth/login", json={"email": ask("Student email"), "password": ask("Password", show="*")})
    r.raise_for_status()
except Exception as e:
    messagebox.showerror("Sign in failed", str(e)[:200])
    sys.exit(1)
api.headers["Authorization"] = f"Bearer {r.json()['token']}"

def front():
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    window = u.GetForegroundWindow()
    pid = ctypes.c_ulong()
    u.GetWindowThreadProcessId(window, ctypes.byref(pid))
    title = ctypes.create_unicode_buffer(300)
    u.GetWindowTextW(window, title, 300)
    handle = k.OpenProcess(0x1000, False, pid.value)
    path = ctypes.create_unicode_buffer(500)
    size = ctypes.c_ulong(500)
    ok = handle and k.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
    if handle:
        k.CloseHandle(handle)
    name = path.value.split("\\")[-1].lower() if ok else ""
    return pid.value, name, title.value

def outside(mode):
    pid, name, title = front()
    if pid == os.getpid() or name in ("", "explorer.exe"):
        return None
    if name == "chrome.exe":
        return None if "SecureExam" in title else "another Chrome tab or window"
    return None if mode == "practical" and name == "code.exe" else name

def usb():
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    return {f"{chr(65 + i)}:" for i in range(26) if mask >> i & 1 and ctypes.windll.kernel32.GetDriveTypeW(f"{chr(65 + i)}:\\") == 2}

def apps():
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, creationflags=0x08000000).stdout
    return {line.split('","')[0].strip('"').lower() for line in out.splitlines()} & RESTRICTED

warned = {}

def block(sid, running):
    for name in list(warned):
        if name not in running:
            del warned[name]
    for name in running:
        left = 10 - int(time.time() - warned.setdefault(name, time.time()))
        if left > 0:
            label.config(text=f"{name} is not allowed.\nSave your work. Closing in {left} s.", fg="red")
            root.state("normal")
        else:
            done = subprocess.run(["taskkill", "/IM", name, "/T", "/F"], capture_output=True, creationflags=0x08000000)
            send(sid, "RESTRICTED_APP", f"{'closed' if done.returncode == 0 else 'could not close'} {name}")
            del warned[name]

root.attributes("-topmost", True)
root.resizable(False, False)
label = tk.Label(root, width=42, height=4, text="Connecting")
label.pack()
seen = {"session": None, "usb": set(), "apps": set()}

def send(sid, kind, detail):
    api.post(f"/my/sessions/{sid}/events", json={"event_type": kind, "detail": detail}).raise_for_status()

def capture(shot):
    try:
        buf = io.BytesIO()
        ImageGrab.grab().save(buf, "PNG")
        api.post(f"/agent/screenshots/{shot}", content=buf.getvalue()).raise_for_status()
        if "CAPTURE ON" not in label.cget("text"):
            label.config(text="Screenshot taken and sent to your teacher")
    except Exception as e:
        label.config(text=f"Screenshot failed\n{str(e)[:60]}")
    finally:
        if root.state() == "iconic":
            root.deiconify()

def hide_then_capture(shot):
    root.iconify()
    root.after(500, capture, shot)

def tick():
    delay = 1000
    try:
        state = api.get("/agent/state", params={"device": platform.node()}).raise_for_status().json()
        sid = state["session_id"]
        if sid != seen["session"]:
            seen.update(session=sid, usb=set(), apps=set())
            warned.clear()
        if sid:
            FLAG.touch()
            label.config(text="MONITORING ACTIVE\nUSB storage, restricted apps,\nteacher-requested screenshots", fg="red")
            drives, running = usb(), apps()
            for d in drives - seen["usb"]: send(sid, "USB_CONNECTED", d)
            for d in seen["usb"] - drives: send(sid, "USB_REMOVED", d)
            for a in running - seen["apps"]: send(sid, "RESTRICTED_APP", a)
            seen.update(usb=drives, apps=running)
            block(sid, running)
            other = outside(state["mode"])
            if other and other != seen.get("other"):
                send(sid, "APP_SWITCH", other)
            seen["other"] = other
            if state["live"]:
                label.config(text="SCREEN CAPTURE ON\nabout every 10 seconds\nuntil your teacher stops it")
                if root.state() == "iconic":
                    root.state("normal")
            for shot in state["shots"][:1]:
                api.post(f"/agent/screenshots/{shot}/accepted").raise_for_status()
                if state["live"] or state["instant"]:
                    capture(shot)
                else:
                    label.config(text="Your teacher requested a screenshot.\nCapturing your screen now.")
                    root.state("normal")
                    root.after(1000, hide_then_capture, shot)
                    delay = 5000
        else:
            FLAG.unlink(missing_ok=True)
            label.config(text="Not monitoring (no active examination)", fg="black")
    except Exception as e:
        label.config(text=f"Connection problem\n{str(e)[:60]}")
    root.after(delay, tick)

tick()
root.mainloop()
FLAG.unlink(missing_ok=True)
