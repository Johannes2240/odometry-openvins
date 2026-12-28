"""Records only the RViz window (not the rest of the screen) to an MP4 in real time. Run on Windows.
usage: python record_rviz.py out.mp4 [released|fixed]   needs: pip install opencv-python numpy"""
import ctypes, os, subprocess, sys, time, threading
import cv2, numpy as np
from ctypes import wintypes as w
u, g = ctypes.windll.user32, ctypes.windll.gdi32; u.SetProcessDPIAware()
for f in (u.GetWindowDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject): f.restype = ctypes.c_void_p
g.CreateCompatibleDC.argtypes = [ctypes.c_void_p]; g.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
g.SelectObject.argtypes = [ctypes.c_void_p]*2; u.PrintWindow.argtypes = [w.HWND, ctypes.c_void_p, w.UINT]
g.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT]
def find():
    hit = []
    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def cb(h, _):
        b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(h, b, 300)
        if u.IsWindowVisible(h) and "part3.rviz" in b.value and "RViz" in b.value: hit.append(h)
        return True
    u.EnumWindows(cb, 0); return hit[0] if hit else None
here = os.path.dirname(os.path.abspath(__file__)); sh = "/mnt/" + here[0].lower() + here[2:].replace("\\", "/") + "/demo_rviz.sh"
env = dict(os.environ, HOLD="12", WSLENV="HOLD"); done = [None]
p = subprocess.Popen(["wsl", "-d", "Ubuntu-22.04", "--", "bash", sh, sys.argv[2] if len(sys.argv) > 2 else "released"], stdout=subprocess.PIPE, text=True, env=env)
def watch():
    for l in p.stdout:
        print(l, end="", flush=True)
        if l.startswith("Finished"): done[0] = time.time()
threading.Thread(target=watch, daemon=True).start()
while not (h := find()):
    if p.poll() is not None: sys.exit("demo stopped before RViz opened")
    time.sleep(.2)
time.sleep(3); r = w.RECT(); u.GetWindowRect(h, ctypes.byref(r)); W, H = r.right-r.left, r.bottom-r.top; m = 34
dc = u.GetWindowDC(None); mem = g.CreateCompatibleDC(dc); bmp = g.CreateCompatibleBitmap(dc, W, H); g.SelectObject(mem, bmp)
hdr = np.zeros(10, np.int32); hdr[0], hdr[1], hdr[2] = 40, W, -H; hdr[3] = 1 | (32 << 16); buf = np.zeros((H, W, 4), np.uint8)
FPS = 10; cw, ch = (W-2*m)//2*2, (H-2*m)//2*2; out = cv2.VideoWriter(sys.argv[1], cv2.CAP_MSMF, cv2.VideoWriter_fourcc(*"H264"), FPS, (cw, ch))
assert out.isOpened(), "no H.264 encoder"
t0 = time.time(); n = 0; bad = 0
while not (done[0] and time.time() - done[0] > 6) and p.poll() is None:
    if u.PrintWindow(h, mem, 2): g.GetDIBits(mem, bmp, 0, H, buf.ctypes.data, hdr.ctypes.data, 0)
    else: bad += 1
    f = np.ascontiguousarray(buf[m:m+ch, m:m+cw, :3])
    while n <= (time.time() - t0) * FPS: out.write(f); n += 1   # repeat a frame if late, so playback stays real time
    time.sleep(max(0, t0 + n / FPS - time.time()))
out.release(); print("frames", n, "seconds", n / FPS, "failed captures", bad); p.wait()
