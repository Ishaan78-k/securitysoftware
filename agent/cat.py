"""Desktop study cat. Drag to move, click to wake, right-click for menu. It monitors nothing."""
import json, random, time, tkinter as tk
from datetime import date
from pathlib import Path

FLAG, STATS = Path.home() / ".secureexam_active", Path.home() / ".secureexam_study.json"
THEMES = {"Orange": "#f97316", "Grey": "#8b8f99", "Black": "#2b2b33"}
KEY = "#00ff01"
root = tk.Tk()
root.overrideredirect(True)
root.attributes("-topmost", True)
root.attributes("-transparentcolor", KEY)
root.geometry("160x140+200+500")
c = tk.Canvas(root, width=160, height=140, bg=KEY, highlightthickness=0)
c.pack()
s = {"color": THEMES["Orange"], "end": 0, "mode": "", "pose": "sit", "frame": 0}
stats = json.loads(STATS.read_text()) if STATS.exists() else {}

def start(mode, minutes):
    s.update(end=time.time() + minutes * 60, mode=mode, pose="type" if mode == "Study" else "sit")

def draw():
    c.delete("all")
    col, f = s["color"], s["frame"] % 2
    c.create_oval(40, 70, 120, 125, fill=col, outline="")
    c.create_oval(50, 30, 110, 85, fill=col, outline="")
    c.create_polygon(54, 45, 58, 18, 76, 34, fill=col)
    c.create_polygon(106, 45, 102, 18, 84, 34, fill=col)
    c.create_line(115, 110, 145, 90 + 12 * f, width=10, fill=col, capstyle="round")
    for x in (67, 93):
        if s["pose"] == "sleep": c.create_line(x - 5, 55, x + 5, 55, fill="white", width=2)
        else: c.create_oval(x - 4, 50, x + 4, 60, fill="white", outline="")
    if s["pose"] == "type": c.create_rectangle(45, 115, 115, 130, fill="#ddd")
    for i, x in enumerate((58, 92)):
        lift = 6 * ((f + i) % 2) if s["pose"] in ("type", "walk") else 0
        c.create_oval(x, 112 - lift, x + 14, 124 - lift, fill="white", outline="")
    left = int(s["end"] - time.time())
    text = f"{s['mode']} {left // 60}:{left % 60:02}" if s["mode"] else f"Today: {stats.get(str(date.today()), 0)} sessions"
    c.create_rectangle(25, 0, 135, 16, fill="white", outline="")
    c.create_text(80, 8, text=text)

def loop():
    if FLAG.exists() and time.time() - FLAG.stat().st_mtime < 20:
        root.withdraw()
    else:
        if root.state() == "withdrawn": root.deiconify()
        s["frame"] += 1
        if s["mode"] and time.time() >= s["end"]:
            if s["mode"] == "Study":
                stats[str(date.today())] = stats.get(str(date.today()), 0) + 1
                STATS.write_text(json.dumps(stats))
                start("Break", 5)
            else: s.update(mode="", pose="sit")
            root.bell()
        if not s["mode"] and s["frame"] % 20 == 0: s["pose"] = random.choice(["sit", "walk", "sleep"])
        if s["pose"] == "walk": root.geometry(f"+{max(0, root.winfo_x() + 4) % root.winfo_screenwidth()}+{root.winfo_y()}")
        draw()
    root.after(500, loop)

menu = tk.Menu(root, tearoff=0)
menu.add_command(label="Start 25 min study", command=lambda: start("Study", 25))
menu.add_command(label="Stop timer", command=lambda: s.update(mode="", pose="sit"))
for name, color in THEMES.items(): menu.add_command(label=f"{name} theme", command=lambda v=color: s.update(color=v))
menu.add_command(label="Quit", command=root.destroy)
drag = {}
c.bind("<Button-1>", lambda e: (drag.update(x=e.x, y=e.y), s.update(pose="sit")))
c.bind("<B1-Motion>", lambda e: root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}"))
c.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
loop()
root.mainloop()
