"""core/spatial_guard.py - Visible split-screen window protection with fast caching"""
import time
from typing import Set
import win32gui
import win32process

_cached_visible_pids: Set[int] = set()
_last_spatial_check: float = 0.0

def get_visible_pids() -> Set[int]:
    global _cached_visible_pids, _last_spatial_check
    now = time.time()
    if (now - _last_spatial_check) < 0.6 and _cached_visible_pids:
        return set(_cached_visible_pids)

    visible_pids: Set[int] = set()

    def enum_cb(hwnd, extra):
        if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
            return True
        rect = win32gui.GetWindowRect(hwnd)
        width = rect[2] - rect[0]
        height = rect[3] - rect[1]
        if width > 150 and height > 150:
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                if pid:
                    visible_pids.add(pid)
            except Exception:
                pass
        return True

    try:
        win32gui.EnumWindows(enum_cb, None)
    except Exception:
        pass

    _cached_visible_pids = set(visible_pids)
    _last_spatial_check = now
    return visible_pids
