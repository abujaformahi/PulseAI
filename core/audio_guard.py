"""core/audio_guard.py - Detects active audio & microphone sessions with ultra-fast caching"""
import time
from typing import Set
import comtypes
import psutil
from pycaw.pycaw import (
    AudioUtilities,
    IAudioMeterInformation,
    IAudioSessionManager2,
    IAudioSessionControl2,
    ISimpleAudioVolume
)

_cached_audio_pids: Set[int] = set()
_last_audio_check: float = 0.0

def resolve_audio_root_pid(pid: int) -> int:
    """Traces child processes (e.g. browser utility/audio services) up to root windowed process."""
    try:
        proc = psutil.Process(pid)
        name = proc.name().lower()
        cur = proc
        for _ in range(5):
            parent = cur.parent()
            if parent and parent.name().lower() == name:
                cur = parent
            else:
                break
        return cur.pid
    except Exception:
        return pid

def get_active_audio_pids() -> Set[int]:
    global _cached_audio_pids, _last_audio_check
    now = time.time()
    if (now - _last_audio_check) < 0.6 and _cached_audio_pids:
        return set(_cached_audio_pids)

    active_audio_pids: Set[int] = set()
    try:
        comtypes.CoInitialize()
        # 1. Output audio sessions (Speakers / Headphones)
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if not session.Process:
                continue
            pid = session.ProcessId
            if not pid or pid <= 4:
                continue
            try:
                vol = session._ctl.QueryInterface(ISimpleAudioVolume)
                # If muted or master volume is 0, it is NOT an audible stream
                if vol.GetMute() or vol.GetMasterVolume() <= 0.01:
                    continue
                meter = session._ctl.QueryInterface(IAudioMeterInformation)
                peak = meter.GetPeakValue()
                # Must actually be producing audible sound wave (> 0.0005)
                if peak > 0.0005:
                    active_audio_pids.add(pid)
                    root_pid = resolve_audio_root_pid(pid)
                    if root_pid > 4:
                        active_audio_pids.add(root_pid)
            except Exception:
                pass

        # 2. Input audio sessions (Microphone / WebRTC Call Capture)
        try:
            mic = AudioUtilities.GetMicrophone()
            if mic:
                o = mic.Activate(IAudioSessionManager2._iid_, comtypes.CLSCTX_ALL, None)
                mgr = o.QueryInterface(IAudioSessionManager2)
                enum = mgr.GetSessionEnumerator()
                for i in range(enum.GetCount()):
                    s = enum.GetSession(i)
                    if s.GetState() == 1:
                        ctl = s.QueryInterface(IAudioSessionControl2)
                        m_pid = ctl.GetProcessId()
                        if m_pid > 4:
                            active_audio_pids.add(m_pid)
                            m_root = resolve_audio_root_pid(m_pid)
                            if m_root > 4:
                                active_audio_pids.add(m_root)
        except Exception:
            pass
    except Exception:
        pass
    finally:
        try:
            comtypes.CoUninitialize()
        except Exception:
            pass

    _cached_audio_pids = set(active_audio_pids)
    _last_audio_check = now
    return active_audio_pids
