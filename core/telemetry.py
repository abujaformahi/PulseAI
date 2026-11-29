"""core/telemetry.py - Context-Aware LRU telemetry"""
import time
import psutil
import win32gui
import win32process
from typing import Dict, Any, List

PID_LAST_ACTIVE_TIME: Dict[int, float] = {}

def get_active_window_pid() -> int | None:
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return None
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if pid:
            PID_LAST_ACTIVE_TIME[pid] = time.time()
        return pid
    except Exception:
        return None

def get_system_telemetry(interval: float | None = None) -> Dict[str, Any]:
    mem = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=interval)
    battery = psutil.sensors_battery()
    on_battery = False
    if battery is not None:
        on_battery = not battery.power_plugged
    return {
        "ram_percent": mem.percent,
        "ram_available_gb": round(mem.available / (1024 ** 3), 2),
        "cpu_percent": cpu,
        "on_battery": on_battery
    }
