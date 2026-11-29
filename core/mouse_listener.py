"""
core/mouse_listener.py - Ultra-Smooth, Zero-Lag Window Wake Listener for PulseAI
Uses native Windows WinEvent hooks (EVENT_SYSTEM_FOREGROUND) instead of intrusive WH_MOUSE_LL.
Guarantees 0.0ms mouse cursor latency and eliminates all mouse jitter/stutter across the OS.
"""
import time
import threading
import ctypes
from ctypes import wintypes
from typing import Callable, Dict, Tuple, Optional
import win32gui
import win32process
import psutil

EVENT_SYSTEM_FOREGROUND = 0x0003
WINEVENT_OUTOFCONTEXT = 0x0000

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WINEVENTPROC = ctypes.WINFUNCTYPE(
    None,
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.HWND,
    wintypes.LONG,
    wintypes.LONG,
    wintypes.DWORD,
    wintypes.DWORD
)

# Module State
_wake_callback: Optional[Callable[[int, Optional[int]], None]] = None
_get_frozen_dict_fn: Optional[Callable[[], Dict[int, str]]] = None
_hook: Optional[wintypes.HANDLE] = None
_winevent_proc_ref = None
_listener_thread_id: Optional[int] = None
_last_wake_time: Dict[int, float] = {}
_pid_name_cache: Dict[int, str] = {}


def _get_proc_name_fast(p: int) -> str:
    name = _pid_name_cache.get(p)
    if name is None:
        try:
            name = psutil.Process(p).name().lower()
            _pid_name_cache[p] = name
            if len(_pid_name_cache) > 1024:
                keys = list(_pid_name_cache.keys())[:256]
                for k in keys:
                    _pid_name_cache.pop(k, None)
        except Exception:
            name = ""
    return name


def find_frozen_pid_at_point(x: int, y: int, frozen_dict: Dict[int, str]) -> Tuple[Optional[int], Optional[int]]:
    """Legacy helper maintained for backward compatibility."""
    if not frozen_dict:
        return None, None
    try:
        hwnd = win32gui.WindowFromPoint((x, y))
        if hwnd:
            root_hwnd = win32gui.GetAncestor(hwnd, 2) or hwnd
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid in frozen_dict:
                return pid, root_hwnd
    except Exception:
        pass
    return None, None


def _handle_window_activation(hwnd: int):
    """Checks if the activated window belongs to a suspended/frozen app and wakes it instantly."""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return

    frozen_dict = _get_frozen_dict_fn() if _get_frozen_dict_fn else {}
    if not frozen_dict:
        return

    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if not pid:
            return

        target_pid = None
        if pid in frozen_dict:
            target_pid = pid
        else:
            p_name = _get_proc_name_fast(pid)
            if p_name:
                for f_pid, f_name in frozen_dict.items():
                    f_lower = f_name.lower()
                    if f_lower == p_name or f_lower.startswith(p_name):
                        target_pid = f_pid
                        break

        if target_pid:
            now = time.time()
            if (now - _last_wake_time.get(target_pid, 0.0)) > 0.35:
                _last_wake_time[target_pid] = now
                if _wake_callback:
                    threading.Thread(
                        target=_wake_callback,
                        args=(target_pid, hwnd),
                        daemon=True
                    ).start()
    except Exception:
        pass


def _win_event_callback(hWinEventHook, event, hwnd, idObject, idChild, dwEventThread, dwmsEventTime):
    if event == EVENT_SYSTEM_FOREGROUND and hwnd:
        _handle_window_activation(hwnd)


def _listener_loop():
    global _hook, _winevent_proc_ref, _listener_thread_id
    _listener_thread_id = kernel32.GetCurrentThreadId()
    _winevent_proc_ref = WINEVENTPROC(_win_event_callback)

    _hook = user32.SetWinEventHook(
        EVENT_SYSTEM_FOREGROUND,
        EVENT_SYSTEM_FOREGROUND,
        0,
        _winevent_proc_ref,
        0,
        0,
        WINEVENT_OUTOFCONTEXT
    )

    if not _hook:
        return

    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

    if _hook:
        user32.UnhookWinEvent(_hook)
        _hook = None


def start_mouse_listener(wake_callback: Callable[[int, Optional[int]], None], get_frozen_dict_fn: Callable[[], Dict[int, str]]):
    """Starts the zero-latency window wake listener without touching mouse input stream."""
    global _wake_callback, _get_frozen_dict_fn
    _wake_callback = wake_callback
    _get_frozen_dict_fn = get_frozen_dict_fn

    thread = threading.Thread(target=_listener_loop, name="PulseAI_WakeListener", daemon=True)
    thread.start()
    return thread


def stop_mouse_listener():
    """Stops the hook cleanly and exits the message loop."""
    global _hook, _listener_thread_id
    if _hook:
        try:
            user32.UnhookWinEvent(_hook)
            _hook = None
        except Exception:
            pass
    if _listener_thread_id:
        try:
            WM_QUIT = 0x0012
            user32.PostThreadMessageW(_listener_thread_id, WM_QUIT, 0, 0)
        except Exception:
            pass
