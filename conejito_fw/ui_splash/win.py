"""Anzeige des Startbilds unter Windows: Layered Window (echter weicher Schatten, abgerundete Ecken) über ctypes, in einem eigenen Faden
mit eigener Nachrichtenschleife. Kein tkinter und kein Qt: Es gibt keine Tcl-Objekte, die ein fremder Faden freigeben könnte (das war die
Ursache des Absturzes 0x80000003 in CLAUDIA 3.1.4).

Minimieren legt das Fenster in die Taskleiste, Schließen blendet nur das Startbild aus (das Programm lädt weiter). Ziehen am Fenster verschiebt es."""
from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes
from typing import Any, Callable, Dict, Optional

from . import render

WM_DESTROY, WM_CLOSE, WM_TIMER, WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_NCLBUTTONDOWN, WM_MOUSELEAVE = 0x0002, 0x0010, 0x0113, 0x0200, 0x0201, 0x00A1, 0x02A3
WS_POPUP, WS_MINIMIZEBOX, WS_SYSMENU = 0x80000000, 0x00020000, 0x00080000
WS_EX_LAYERED, WS_EX_TOPMOST, WS_EX_APPWINDOW = 0x00080000, 0x00000008, 0x00040000
HTCAPTION, ULW_ALPHA, SW_SHOWNOACTIVATE, SW_MINIMIZE, SW_HIDE = 2, 2, 4, 6, 0
TME_LEAVE = 0x00000002
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM) if hasattr(ctypes, "WINFUNCTYPE") else None


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte), ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", ctypes.c_void_p), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class TRACKMOUSEEVENT(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("hwndTrack", wintypes.HWND), ("dwHoverTime", wintypes.DWORD)]


def _api() -> Any:
    u, g, k = ctypes.windll.user32, ctypes.windll.gdi32, ctypes.windll.kernel32
    u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.DefWindowProcW.restype = LRESULT
    u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
    u.CreateWindowExW.restype = wintypes.HWND
    u.UpdateLayeredWindow.argtypes = [wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT), ctypes.POINTER(wintypes.SIZE), wintypes.HDC,
                                      ctypes.POINTER(wintypes.POINT), wintypes.COLORREF, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
    u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.SendMessageW.restype = LRESULT
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    # Jedes Handle (HWND, HDC) braucht eine Typangabe: ohne sie wandelt ctypes es in ein 32-Bit-int um und wirft auf 64-Bit-Windows
    # "argument 1: OverflowError: int too long to convert". Dann schlägt der Startbildschirm fehl und das Fenster schließt nicht.
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.ShowWindow.restype = wintypes.BOOL
    u.DestroyWindow.argtypes = [wintypes.HWND]
    u.DestroyWindow.restype = wintypes.BOOL
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.GetWindowRect.restype = wintypes.BOOL
    u.GetDC.argtypes = [wintypes.HWND]
    u.GetDC.restype = wintypes.HDC
    u.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    u.ReleaseDC.restype = ctypes.c_int
    u.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
    u.SetTimer.restype = ctypes.c_size_t
    g.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    g.GetDeviceCaps.restype = ctypes.c_int
    g.CreateCompatibleDC.argtypes = [wintypes.HDC]
    g.CreateCompatibleDC.restype = wintypes.HDC
    g.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
    g.CreateDIBSection.restype = wintypes.HBITMAP
    g.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    g.SelectObject.restype = wintypes.HGDIOBJ
    g.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    g.DeleteDC.argtypes = [wintypes.HDC]
    k.GetModuleHandleW.restype = wintypes.HMODULE
    return u, g, k


class SplashWindow:
    """start() zeigt das Startbild (wartet höchstens 'wait' Sekunden, bis es steht), status(text), progress(pct), done() schließt es,
    sobald min_seconds um sind. Fehler werden in .failed vermerkt; der Programmstart wird nie gestört."""

    def __init__(self, theme: Dict[str, Any], name: str, logo: str, min_seconds: float = 2.0, max_seconds: float = 90.0,
                 on_close: Optional[Callable[[], None]] = None) -> None:
        render.check_theme(theme)                                       # Farben müssen vom Projekt kommen
        self.theme, self.name, self.logo = theme, name, logo
        self.min_seconds, self.max_seconds, self.on_close = min_seconds, max_seconds, on_close
        self.failed = ""
        self._status, self._pct, self._hover = "", 4.0, ""
        self._close, self._made = threading.Event(), threading.Event()
        self._t0 = time.monotonic()
        self._hwnd = None
        self._thread = threading.Thread(target=self._run, name="fw-splash", daemon=True)

    def start(self, wait: float = 2.0) -> "SplashWindow":
        self._thread.start()
        self._made.wait(wait)
        return self

    def status(self, text: str) -> None:
        self._status = text

    def done(self) -> None:
        self._close.set()

    def visible_for(self) -> float:
        return time.monotonic() - self._t0

    # ---------------------------------------------------------------- im eigenen Faden
    def _paint(self) -> None:
        im = render.render(self.theme, self.name, self.logo, self._pct, self._status, self._scale, self._hover)
        w, h = im.size
        bmi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        bits = ctypes.c_void_p()
        hbm = self._g.CreateDIBSection(self._mem, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        if not hbm:
            raise OSError("CreateDIBSection")
        data = im.tobytes("raw", "BGRa")                                   # vormultipliziertes Alpha, wie UpdateLayeredWindow es verlangt
        ctypes.memmove(bits, data, len(data))
        old = self._g.SelectObject(self._mem, hbm)
        size, src = wintypes.SIZE(w, h), wintypes.POINT(0, 0)
        self._u.UpdateLayeredWindow(self._hwnd, self._screen, ctypes.byref(self._pos), ctypes.byref(size), self._mem, ctypes.byref(src), 0,
                                    ctypes.byref(BLENDFUNCTION(0, 0, 255, 1)), ULW_ALPHA)
        self._g.SelectObject(self._mem, old)
        self._g.DeleteObject(hbm)

    def _hit(self, lparam: int) -> str:
        x, y = ctypes.c_short(lparam & 0xFFFF).value, ctypes.c_short((lparam >> 16) & 0xFFFF).value
        for key, (x0, y0, x1, y1) in self._geo.items():
            if x0 <= x < x1 and y0 <= y < y1:
                return key
        return ""

    def _proc(self, hwnd: Any, msg: int, wp: int, lp: int) -> int:
        try:
            if msg == WM_TIMER:
                el = self.visible_for()
                if el > self.max_seconds or (self._close.is_set() and el >= self.min_seconds):
                    self._u.DestroyWindow(hwnd)
                    return 0
                self._pct = max(self._pct, 96.0) if self._close.is_set() else self._pct + (92.0 - self._pct) * 0.05
                self._paint()
                return 0
            if msg == WM_MOUSEMOVE:
                hv = self._hit(lp)
                if hv != self._hover:
                    self._hover = hv
                    self._u.TrackMouseEvent(ctypes.byref(TRACKMOUSEEVENT(ctypes.sizeof(TRACKMOUSEEVENT), TME_LEAVE, hwnd, 0)))
                    self._paint()
                return 0
            if msg == WM_MOUSELEAVE:
                self._hover = ""
                return 0
            if msg == WM_LBUTTONDOWN:
                hv = self._hit(lp)
                if hv == "min":
                    self._u.ShowWindow(hwnd, SW_MINIMIZE)
                elif hv == "close":
                    self._u.ShowWindow(hwnd, SW_HIDE)
                    if self.on_close:
                        self.on_close()
                else:
                    self._u.ReleaseCapture()
                    self._u.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)
                    r = wintypes.RECT()
                    self._u.GetWindowRect(hwnd, ctypes.byref(r))
                    self._pos = wintypes.POINT(r.left, r.top)
                return 0
            if msg == WM_DESTROY:
                self._u.PostQuitMessage(0)
                return 0
        except Exception as e:                                           # noqa: BLE001
            self.failed = "%s: %s" % (type(e).__name__, e)
            self._u.DestroyWindow(hwnd)
            return 0
        return self._u.DefWindowProcW(hwnd, msg, wp, lp)

    def _run(self) -> None:
        try:
            self._u, self._g, k = _api()
            try:
                self._u.SetProcessDPIAware()                             # dasselbe macht pywebview (winforms) später ohnehin
            except (AttributeError, OSError):
                pass
            screen = self._u.GetDC(None)
            dpi = ctypes.windll.gdi32.GetDeviceCaps(screen, 88) or 96   # LOGPIXELSX
            self._u.ReleaseDC(None, screen)
            self._scale = max(1.0, dpi / 96.0)
            self._geo = render.geometry(self._scale)
            w, h = render.size(self._scale)
            sw, sh = self._u.GetSystemMetrics(0), self._u.GetSystemMetrics(1)
            self._pos = wintypes.POINT(max(0, (sw - w) // 2), max(0, (sh - h) // 2 - 20))
            hinst = k.GetModuleHandleW(None)
            self._wndproc = WNDPROC(self._proc)                          # Verweis halten, sonst räumt Python den Rückruf weg
            cls = "ConejitoFwSplash%d" % id(self)
            wc = WNDCLASSW(0, ctypes.cast(self._wndproc, ctypes.c_void_p), 0, 0, hinst, None, self._u.LoadCursorW(None, 32512), None, None, cls)
            if not self._u.RegisterClassW(ctypes.byref(wc)):
                raise OSError("RegisterClassW")
            self._hwnd = self._u.CreateWindowExW(WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_APPWINDOW, cls, self.name, WS_POPUP | WS_MINIMIZEBOX | WS_SYSMENU,
                                                 self._pos.x, self._pos.y, w, h, None, None, hinst, None)
            if not self._hwnd:
                raise OSError("CreateWindowExW")
            self._screen = self._u.GetDC(None)
            self._mem = self._g.CreateCompatibleDC(self._screen)
            self._paint()
            self._u.ShowWindow(self._hwnd, SW_SHOWNOACTIVATE)
            self._made.set()
            self._u.SetTimer(self._hwnd, 1, 60, None)
            msg = wintypes.MSG()
            while self._u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                self._u.TranslateMessage(ctypes.byref(msg))
                self._u.DispatchMessageW(ctypes.byref(msg))
            self._g.DeleteDC(self._mem)
            self._u.ReleaseDC(None, self._screen)
            self._u.UnregisterClassW(cls, hinst)
        except Exception as e:                                           # noqa: BLE001  (der Start darf nie an der Anzeige scheitern)
            self.failed = "%s: %s" % (type(e).__name__, e)
        finally:
            self._made.set()
