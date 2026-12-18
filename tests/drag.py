"""Native Windows drag regression. Run on an idle desktop with the resident app closed."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import time

import win32api as api
import win32con as k
import win32gui as win
import win32process as proc


def hit(hwnd, point):
    x, y = point
    return win.SendMessage(hwnd, k.WM_NCHITTEST, 0, (x & 65535) | ((y & 65535) << 16))


def check(hwnd, pid):
    assert win.GetClassName(hwnd) == 'Zed::Window'
    assert proc.GetWindowThreadProcessId(hwnd)[1] == pid and win.IsWindowVisible(hwnd)
    assert not any(api.GetAsyncKeyState(v) & 32768 for v in (1, 2, 4, 16, 17, 18, 91, 92))


def move_to(hwnd, pid, x, y):
    check(hwnd, pid)
    scale = ctypes.windll.user32.GetDpiForWindow(hwnd) / 96
    p = win.ClientToScreen(hwnd, (round(x * scale), round(y * scale)))
    assert win.WindowFromPoint(p) == hwnd
    api.SetCursorPos(p)
    time.sleep(.09)
    assert api.GetCursorPos() == p and win.WindowFromPoint(p) == hwnd, (p, api.GetCursorPos(), win.WindowFromPoint(p), hwnd)
    return p


def drag(hwnd, pid, x, dx, dy):
    before = win.GetWindowRect(hwnd)
    p = move_to(hwnd, pid, x, 25)
    code = hit(hwnd, p)
    check(hwnd, pid)
    assert api.GetCursorPos() == p and win.WindowFromPoint(p) == hwnd
    api.mouse_event(k.MOUSEEVENTF_LEFTDOWN, 0, 0)
    try:
        time.sleep(.06)
        for i in range(1, 9):
            assert api.GetCursorPos() == p and win.WindowFromPoint(p) == hwnd, (
                i, code, p, api.GetCursorPos(), hwnd, win.WindowFromPoint(p), win.GetWindowRect(hwnd)
            )
            p = (p[0] + dx // 8, p[1] + dy // 8)
            api.SetCursorPos(p)
            time.sleep(.03)
    finally:
        api.mouse_event(k.MOUSEEVENTF_LEFTUP, 0, 0)
    time.sleep(.2)
    after = win.GetWindowRect(hwnd)
    print('drag', x, 'hit', code, before, '->', after)
    assert after == tuple(v + d for v, d in zip(before, (dx, dy, dx, dy))), 'header drag did not move the window as requested'
    assert code == k.HTCAPTION


def wait_idle():
    for _ in range(300):
        if api.GetTickCount() - api.GetLastInputInfo() > 1800 and not any(
            api.GetAsyncKeyState(v) & 32768 for v in (1, 2, 4, 16, 17, 18, 91, 92)
        ):
            return
        time.sleep(.1)
    raise AssertionError('Desktop is busy')


def run(exe):
    ctypes.windll.user32.SetProcessDPIAware()
    wait_idle()
    assert not win.FindWindow('Zed::Window', 'localTranslate'), 'Quit the resident app first'
    app = subprocess.Popen([str(exe)], cwd=os.environ['WINDIR'])
    saved = None
    try:
        for _ in range(100):
            h = win.FindWindow('Zed::Window', 'localTranslate')
            if h and win.IsWindowVisible(h):
                break
            time.sleep(.05)
        time.sleep(.6)
        wait_idle()
        check(h, app.pid)
        saved = api.GetCursorPos()
        drag(h, app.pid, 184, 64, 16)
        for x, y in [(335, 25), (367, 25), (120, 73)]:
            assert hit(h, move_to(h, app.pid, x, y)) == k.HTCLIENT, (x, y)
        print('PASS settings, close and input remain client controls')
        drag(h, app.pid, 65, -64, -16)
        print('PASS native drag on blank space and language label')
    finally:
        if saved is not None and win.WindowFromPoint(api.GetCursorPos()) == h:
            api.SetCursorPos(saved)
        if app.poll() is None:
            app.terminate()
            app.wait(5)


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'out' / 'localTranslate.exe')
