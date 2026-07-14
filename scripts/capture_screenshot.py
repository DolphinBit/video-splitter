"""Capture screenshot of running Video Splitter GUI window using Win32 API."""
import subprocess
import time
import os
import sys
import ctypes
from ctypes import wintypes

# === 启动 GUI ===
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
gui_proc = subprocess.Popen(
    [sys.executable, os.path.join(SKILL_DIR, "scripts", "split_video_gui.py")],
    cwd=SKILL_DIR,
)
time.sleep(2.0)  # 等待窗口完全渲染

# === Win32 API 找窗口 ===
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# 尝试中英文标题
hwnd = None
for title in ["视频分段工具", "Video Splitter"]:
    hwnd = user32.FindWindowW(None, title)
    if hwnd:
        break

if not hwnd:
    # 回退：枚举所有顶层窗口找匹配的
    found_hwnd = []

    def enum_callback(h, _):
        length = user32.GetWindowTextLengthW(h)
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(h, buf, length + 1)
            t = buf.value
            if "视频分段" in t or "Video Splitter" in t:
                found_hwnd.append(h)
                return False
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(WNDENUMPROC(enum_callback), 0)
    if found_hwnd:
        hwnd = found_hwnd[0]

if not hwnd:
    print("ERROR: Could not find GUI window")
    gui_proc.terminate()
    sys.exit(1)

# 把窗口带到前台
user32.SetForegroundWindow(hwnd)
time.sleep(0.3)

# 获取窗口矩形
class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]
rect = RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))

# 加上一些边距
PAD = 8
bbox = (rect.left - PAD, rect.top - PAD, rect.right + PAD, rect.bottom + PAD)

from PIL import ImageGrab
img = ImageGrab.grab(bbox=bbox)

# 保存
assets_dir = os.path.join(SKILL_DIR, "assets")
os.makedirs(assets_dir, exist_ok=True)
out_path = os.path.join(assets_dir, "screenshot.png")
img.save(out_path)
print(f"Screenshot saved: {out_path}")
print(f"Window size: {rect.right - rect.left}x{rect.bottom - rect.top}")

gui_proc.terminate()
gui_proc.wait()
print("Done.")
