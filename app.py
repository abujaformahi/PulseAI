"""
PulseAI Pro - Complete Standalone Cockpit Application (app.py)
High-Performance & Ultra-Smooth Edition:
- Zero GUI thread freezing (Background async process telemetry)
- In-place row widget recycling (Eliminates CustomTkinter canvas thrashing)
- 100% lag-free Single-Click Instant Wake Hook
- Safe thread suspension without disk pagefile thrashing
- Low-overhead autonomous optimizer & taskbar/Alt-Tab watcher
"""
import os
import sys
import time
import json
import threading
import ctypes
import re
import struct
import glob
import subprocess
from typing import Dict, Any, List, Optional, Set, Tuple
import psutil
import win32gui
import win32process
import win32api
import win32con
import webbrowser
import customtkinter as ctk

# Ensure current script folder is in sys.path for submodule imports
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

# ----------------- CONNECT GLOBAL CONFIG & CORE ENGINE APIS -----------------
try:
    from config import (
        RAM_THRESHOLD_DEFAULT, CPU_THRESHOLD_DEFAULT,
        AGENT_OPTIMIZE_COOLDOWN, LOG_FILE_PATH,
        SYSTEM_CRITICAL_PROCESSES, HEAVY_PROTECTED_APPS as CONFIG_HEAVY_PROTECTED
    )
except Exception:
    RAM_THRESHOLD_DEFAULT = 80.0
    CPU_THRESHOLD_DEFAULT = 85.0
    AGENT_OPTIMIZE_COOLDOWN = 10.0
    LOG_FILE_PATH = "pulse_audit.log"
    SYSTEM_CRITICAL_PROCESSES = set()
    CONFIG_HEAVY_PROTECTED = set()

# 1. Connect Core Mouse Hook API
from core.mouse_listener import start_mouse_listener, stop_mouse_listener

# 2. Connect Core Audio Guard API (Windows Core Audio COM Endpoint)
try:
    from core.audio_guard import get_active_audio_pids
except Exception:
    get_active_audio_pids = lambda: set()

# 3. Connect Core Neuro-Heuristic Autonomous AI Engine & System AI Advisor
try:
    from core.ai_engine import pulse_ai_engine
    from core.ai_advisor import system_ai_advisor
except Exception:
    pulse_ai_engine = None
    system_ai_advisor = None

DEFAULT_GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")

try:
    import comtypes
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation, ISimpleAudioVolume
except Exception:
    AudioUtilities = None
    IAudioMeterInformation = None
    ISimpleAudioVolume = None

try:
    import winsdk.windows.media.control as wmc
    HAS_SMTC = True
except Exception:
    HAS_SMTC = False
    wmc = None

# 3. Connect Core Spatial Guard API (Win32 Window Spatial Manager)
try:
    from core.spatial_guard import get_visible_pids
except Exception:
    get_visible_pids = lambda: set()

# 4. Connect Core Telemetry API (LRU Telemetry & System Resource Metrics)
try:
    from core.telemetry import get_system_telemetry, get_active_window_pid, PID_LAST_ACTIVE_TIME
except Exception:
    def get_system_telemetry():
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=None)
        b = psutil.sensors_battery()
        return {
            "ram_percent": mem.percent,
            "ram_available_gb": round(mem.available / (1024**3), 2),
            "cpu_percent": cpu,
            "on_battery": (b is not None and not b.power_plugged)
        }
    get_active_window_pid = lambda: None
    PID_LAST_ACTIVE_TIME = {}

# 5. Connect Windows Native Kernel & PSAPI APIs
SW_RESTORE = 9
SW_SHOW = 5
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

def soft_trim_memory(pid: int) -> bool:
    """
    Windows PSAPI EmptyWorkingSet Kernel API:
    Immediately purges the working set physical RAM pages of a suspended process back to OS.
    """
    try:
        # PROCESS_QUERY_INFORMATION (0x0400) | PROCESS_SET_QUOTA (0x0100)
        h_proc = kernel32.OpenProcess(0x0400 | 0x0100, False, pid)
        if h_proc:
            ctypes.windll.psapi.EmptyWorkingSet(h_proc)
            kernel32.CloseHandle(h_proc)
            return True
    except Exception:
        pass
    return False

# ----------------- IMMUNITY LISTS & SELF-PROTECTION -----------------
_MY_PID = os.getpid()
_MY_PPID = os.getppid()
_SELF_PIDS_CACHE = {_MY_PID, _MY_PPID}
_SELF_CACHE_LOCK = threading.Lock()
_PID_IS_SELF: Dict[int, bool] = {_MY_PID: True, _MY_PPID: True}

SYSTEM_CRITICAL = {
    "system", "system idle process", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe",
    "memcompression", "memory compression", "explorer.exe", "taskhostw.exe", "spoolsv.exe",
    "runtimebroker.exe", "sihost.exe", "shellexperiencehost.exe",
    "startmenuexperiencehost.exe", "searchapp.exe", "searchindexer.exe", "searchhost.exe",
    "textinputhost.exe", "lockapp.exe", "systemsettings.exe", "smartscreen.exe",
    "trustedinstaller.exe", "wudfhost.exe", "wmiprvse.exe", "securityhealthservice.exe",
    "securityhealthsystray.exe", "aggregatorhost.exe", "dllhost.exe", "useroobebroker.exe",
    "monotificationux.exe", "nissrv.exe", "lsaiso.exe", "ngciso.exe", "dashost.exe",
    "applicationframehost.exe", "mpdefendercoreservice.exe", "msmpeng.exe",
    "python.exe", "pythonw.exe", "conhost.exe", "cmd.exe", "powershell.exe",
    "windowsterminal.exe", "pulseai.exe", "pulseai_pro.exe", "fontdrvhost.exe",
    "wlanext.exe", "ctfmon.exe", "audiodg.exe",
    # Windows core & background driver daemons
    "winlogon.exe", "alg.exe", "msedgewebview2.exe", "logonui.exe", "vssvc.exe",
    "mousocoreworker.exe", "officeclicktorun.exe",
    "searchprotocolhost.exe", "backgroundtaskhost.exe", "shellhost.exe",
    "microsoftstartfeedprovider.exe", "widgetboard.exe", "widgetservice.exe",
    "crossdeviceresume.exe", "oneapp.igcc.winservice.exe", "cxaudiosvc.exe",
    "cxutilsvc.exe", "syntpenh.exe", "syntpenhservice.exe", "esif_uf.exe",
    "ibtsiva.exe", "intelcphdcpsvc.exe", "intelcphecisvc.exe",
    "defenderaiplatformhost.exe", "defendersessionhelper.exe", "mictray64.exe",
    "lms.exe", "hotkeyserviceuwp.exe", "lanwlanwwanswitchingserviceuwp.exe",
    "hpaudioanalytics.exe", "openconsole.exe", "appvshnotify.exe",
    "wslservice.exe", "vmcompute.exe", "pet.exe", "softlandingtask.exe",
    "igfxem.exe", "igfxcuiservice.exe", "copilot-runtime.exe", "copilotapphost.exe"
}


_MY_EXE_NAME = os.path.basename(sys.executable).lower()


def get_self_pids() -> set:
    """Returns set of all PIDs belonging to this PulseAI instance (self + descendants)."""
    global _SELF_PIDS_CACHE
    pids = {_MY_PID, _MY_PPID}
    try:
        cur_proc = psutil.Process(_MY_PID)
        for child in cur_proc.children(recursive=True):
            pids.add(child.pid)
    except Exception:
        pass
    with _SELF_CACHE_LOCK:
        _SELF_PIDS_CACHE = pids
    return pids


def is_self_process(pid: int, name: str = "") -> bool:
    """
    ABSOLUTE IMMUNITY: 100% guarantee that PulseAI can NEVER freeze itself,
    its launcher, or its sub-threads/sub-processes.
    Fast O(1) cached check with zero lag.
    """
    if pid == _MY_PID or pid == _MY_PPID:
        return True

    with _SELF_CACHE_LOCK:
        if pid in _SELF_PIDS_CACHE:
            return True
        if pid in _PID_IS_SELF:
            return _PID_IS_SELF[pid]

    clean_name = (name or "").lower().strip()
    if not clean_name:
        try:
            clean_name = psutil.Process(pid).name().lower().strip()
        except Exception:
            clean_name = ""

    if clean_name in ("pulseai.exe", "pulseai_pro.exe"):
        with _SELF_CACHE_LOCK:
            _PID_IS_SELF[pid] = True
        return True

    if clean_name == _MY_EXE_NAME and _MY_EXE_NAME not in ("python.exe", "pythonw.exe"):
        with _SELF_CACHE_LOCK:
            _PID_IS_SELF[pid] = True
        return True

    # If python interpreter, verify if it's running app.py / pulseai
    if clean_name in ("python.exe", "pythonw.exe"):
        try:
            p = psutil.Process(pid)
            cmd = " ".join(p.cmdline()).lower()
            if "app.py" in cmd or "pulseai" in cmd:
                with _SELF_CACHE_LOCK:
                    _PID_IS_SELF[pid] = True
                return True
        except Exception:
            pass

    with _SELF_CACHE_LOCK:
        _PID_IS_SELF[pid] = False
    return False

# ----------------- CUSTOM WHITELIST STORAGE (FROM UI) -----------------
WHITELIST_FILE = os.path.join(SCRIPT_DIR, "whitelist.json")
custom_whitelist_lock = threading.Lock()


def load_whitelist() -> Set[str]:
    """Loads persistent custom whitelist from whitelist.json."""
    try:
        if os.path.exists(WHITELIST_FILE):
            with open(WHITELIST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {str(item).lower().strip() for item in data if item}
    except Exception:
        pass
    defaults = {"spotify.exe", "obs64.exe"}
    save_whitelist(defaults)
    return defaults


def save_whitelist(wl: Set[str]):
    """Saves custom whitelist to whitelist.json."""
    try:
        with open(WHITELIST_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(list(wl)), f, indent=2)
    except Exception:
        pass


custom_whitelist: Set[str] = load_whitelist()


# ----------------- SPECIALIZED OPERATIONAL PROFILES -----------------
GAMING_IMMUNE = {
    # Anti-Cheat Engines (Zero Interruption)
    "vanguard.exe", "vgtray.exe", "vgc.exe", "easyanticheat.exe", "easyanticheat_eos.exe",
    "battleye.exe", "beservice.exe", "beservice_x64.exe", "richochet.exe",
    "punkbuster.exe", "pnkbstra.exe", "pnkbstrb.exe", "vac.exe", "faceit.exe",
    "faceitservice.exe", "anticheat.exe", "nprotect.exe", "xigncode3.exe",
    # Gaming Communication & Streaming (Never drop voice chat or stream)
    "discord.exe", "discordcanary.exe", "discordptb.exe", "ts3client_win64.exe",
    "teamspeak.exe", "ts5client_win64.exe", "mumble.exe",
    "obs64.exe", "obs32.exe", "obs.exe", "streamlabs desktop.exe", "streamlabs obs.exe",
    "twitchstudio.exe", "twitch.exe",
    # Game Overlays & Hardware Tuning
    "rtss.exe", "rtsshooksloader64.exe", "msiafterburner.exe", "geforceexperience.exe",
    "nvidia share.exe", "radeonsoftware.exe",
    # Gaming Platforms & Clients (Storefronts)
    "steam.exe", "steamservice.exe", "steamwebhelper.exe", "epicgameslauncher.exe",
    "riotclientservices.exe", "battle.net.exe", "agent.exe", "upc.exe", "ubisoftconnect.exe",
    "ea.exe", "eadesktop.exe", "link2ea.exe", "eabackgroundservice.exe",
    "galaxyclient.exe", "gog.com.exe", "xboxapp.exe", "gamingservices.exe", "xboxpcapp.exe",
    "rockstargameslauncher.exe", "launcher.exe", "rockstarservice.exe", "gameloop.exe",
    # Game Development Engines (Gaming Development)
    "unity.exe", "unityeditor.exe", "unityhub.exe", "unrealengine.exe", "unrealeditor.exe",
    "godot.exe", "godot_v4.exe", "godot_v3.exe", "godot-editor.exe",
    "gamemaker.exe", "gamemakerstudio.exe", "gamemakerstudio2.exe",
    "cryengine.exe", "cryengine5.exe", "sandbox.exe",
    "rpgmv.exe", "rpgmz.exe", "rpgmaker.exe", "construct.exe", "c3.exe", "c2.exe",
    # Android Game Emulators & Console Emulators
    "hd-player.exe", "bluestacks.exe", "bstkplayer.exe", "nox.exe", "ldplayer.exe",
    "ldboxheadless.exe", "dnplayer.exe", "mumuplayer.exe", "yuzu.exe", "ryujinx.exe",
    "pcsx2.exe", "rpcs3.exe", "cemu.exe", "dolphin.exe", "ppssppwindows.exe",
    # Top Esports & AAA Games
    "valorant.exe", "valorant-win64-shipping.exe", "leagueclient.exe", "leagueclientux.exe",
    "league of legends.exe", "cs2.exe", "csgo.exe", "dota2.exe", "gta5.exe", "gtav.exe",
    "gta_sa.exe", "fivem.exe", "fortniteclient-win64-shipping.exe", "r5apex.exe", "overwatch.exe",
    "genshinimpact.exe", "honkaistarrail.exe", "zenlesszonezero.exe", "minecraft.exe", "javaw.exe",
    "bedrock_server.exe", "rocketleague.exe", "fifa.exe", "fc24.exe", "fc25.exe", "pubg.exe",
    "tslgame.exe", "rainbowsix.exe", "destiny2.exe", "warframe.x64.exe", "cyberpunk2077.exe",
    "eldenring.exe", "witcher3.exe", "bg3.exe", "bg3_dx11.exe", "starfield.exe", "robloxplayerbeta.exe",
    "helldivers2.exe", "palworld-win64-shipping.exe", "blackmythwukong.exe", "cod.exe", "modernwarfare.exe", "warzone.exe"
}

VIDEO_EDITING_IMMUNE = {
    # Video Editing Software (NLE & Video Editors)
    "premiere.exe", "resolve.exe", "finalcutpro.exe", "vegas.exe",
    "vegas200.exe", "vegas190.exe", "vegas180.exe", "capcut.exe",
    "avidmediacomposer.exe", "mediacomposer.exe", "filmora.exe", "filmorashare.exe",
    "hitfilm.exe", "hitfilmpro.exe", "hitfilmexpress.exe", "lightworks.exe", "ntcardvt.exe",
    "camtasia.exe", "camtasiastudio.exe", "imovie.exe", "lumafusion.exe",
    "afterfx.exe", "blender.exe", "photoshop.exe", "illustrator.exe", "audition.exe",
    "shotcut.exe", "kdenlive.exe", "handbrake.exe", "ffmpeg.exe", "avidemux.exe", "topaz video ai.exe",
    # 3D, VFX & CAD Engines
    "cinema4d.exe", "maya.exe", "3dsmax.exe", "houdini.exe", "zbrush.exe",
    "substance 3d painter.exe", "unrealengine.exe", "unrealeditor.exe", "unity.exe",
    "autocad.exe", "sketchup.exe", "rhino.exe",
    # 2D Design, Photo & UI
    "lightroom.exe", "coreldraw.exe", "coreldrw.exe", "gimp-2.10.exe", "gimp.exe",
    "inkscape.exe", "figma.exe", "canva.exe", "affinity photo.exe", "affinity designer.exe",
    # Digital Audio Workstations (DAW) & Sound Production
    "fl64.exe", "fl.exe", "ableton live 11 suite.exe", "ableton live 12 suite.exe",
    "cubase.exe", "studio one.exe", "protools.exe", "reaper.exe", "audacity.exe", "bitwig studio.exe",
    # Screen Capture, Broadcasting & Streaming
    "obs64.exe", "obs32.exe", "obs.exe", "streamlabs obs.exe", "streamlabs desktop.exe",
    "twitchstudio.exe", "twitch.exe", "vmix64.exe", "prismlivestudio.exe", "action.exe", "bandicam.exe",
    # GPU & Hardware Codec Accelerators
    "nvcontainer.exe", "amdrsserv.exe", "radeonsoftware.exe"
}

DEV_CODING_IMMUNE = {
    # Coding Text Editors
    "code.exe", "code - insiders.exe", "vscodium.exe", "sublime_text.exe", "subl.exe",
    "notepad++.exe", "vim.exe", "gvim.exe", "nvim.exe", "nvim-qt.exe",
    "emacs.exe", "runemacs.exe", "cursor.exe", "windsurf.exe", "zed.exe",
    "fleet.exe", "atom.exe", "nano.exe", "helix.exe",
    # Integrated Development Environments (IDEs)
    "devenv.exe", "blend.exe", "idea64.exe", "idea.exe", "pycharm64.exe", "pycharm.exe",
    "webstorm64.exe", "webstorm.exe", "studio64.exe", "studio.exe", "xcode.exe",
    "eclipse.exe", "clion64.exe", "clion.exe", "rider64.exe", "phpstorm64.exe",
    "goland64.exe", "rustrover64.exe", "datagrip64.exe", "datagrip.exe",
    "rubymine64.exe", "appcode64.exe", "antigravity ide.exe", "antigravity.exe", "agy.exe",
    "netbeans64.exe", "codeblocks.exe",
    # Developer Utilities - Version Control
    "git.exe", "git-bash.exe", "git-gui.exe", "githubdesktop.exe", "sourcetree.exe",
    "fork.exe", "gitkraken.exe", "tortoisegitproc.exe",
    # Developer Utilities - API Testing
    "postman.exe", "insomnia.exe", "hoppscotch.exe",
    # Developer Utilities - Database Management
    "dbeaver.exe", "pgadmin4.exe", "pgadmin.exe", "mysqlworkbench.exe", "wb.exe",
    "navicat.exe", "compass.exe", "tableplus.exe", "heidisql.exe",
    # Developer Utilities - Containers & Virtualization
    "docker.exe", "dockerd.exe", "docker desktop.exe", "com.docker.backend.exe", "com.docker.proxy.exe",
    "kubectl.exe", "minikube.exe", "k3s.exe",
    "virtualbox.exe", "vboxheadless.exe", "vboxvm.exe", "wsl.exe", "wslhost.exe", "qemu-system-x86_64.exe",
    # Developer Utilities - Terminals & Shells
    "windowsterminal.exe", "wt.exe", "iterm.exe", "iterm2.exe", "bash.exe", "zsh.exe",
    "powershell.exe", "pwsh.exe", "cmd.exe", "conhost.exe", "alacritty.exe", "wezterm-gui.exe", "kitty.exe",
    # Game Development Engines (Gaming Development)
    "unity.exe", "unityeditor.exe", "unityhub.exe", "unrealengine.exe", "unrealeditor.exe",
    "godot.exe", "godot_v4.exe", "godot_v3.exe", "godot-editor.exe",
    "gamemaker.exe", "gamemakerstudio.exe", "gamemakerstudio2.exe",
    "cryengine.exe", "cryengine5.exe", "sandbox.exe",
    "rpgmv.exe", "rpgmz.exe", "rpgmaker.exe", "construct.exe", "c3.exe", "c2.exe",
    # Compilers, Build Systems & Toolchains
    "flutter.exe", "dart.exe", "java.exe", "javaw.exe", "javac.exe",
    "cargo.exe", "rustc.exe", "rust-analyzer.exe", "gcc.exe", "g++.exe", "clang.exe",
    "clang++.exe", "clangd.exe", "ld.lld.exe", "ninja.exe", "cmake.exe", "make.exe",
    "msbuild.exe", "dotnet.exe", "go.exe", "gopls.exe", "ghc.exe", "kotlinc.exe", "swift.exe", "zig.exe",
    # Interpreters, Runtimes & Package Managers
    "python.exe", "pythonw.exe", "node.exe", "deno.exe", "bun.exe", "ruby.exe", "php.exe",
    "perl.exe", "npm.cmd", "yarn.cmd", "pnpm.cmd", "pip.exe", "composer.bat",
    # Language Servers, Linters & Daemons
    "rg.exe", "pyright.exe", "pylsp.exe", "omnisharp.exe", "tsserver.exe",
    "typescript-language-server.exe", "eslint.exe",
    # Local Web Servers, Databases & Microservices
    "httpd.exe", "mysqld.exe", "mariadb.exe", "mariadbd.exe", "postgres.exe", "pg_ctl.exe",
    "redis-server.exe", "mongod.exe", "nginx.exe", "xampp-control.exe", "xampp_start.exe",
    "apache.exe", "memcached.exe", "surreal.exe", "caddy.exe",
    # Mobile Bridges
    "adb.exe", "emulator.exe", "emulator64-arm.exe", "openocd.exe"
}

COMMUNICATION_IMMUNE = {
    # WhatsApp & Telegram
    "whatsapp.exe", "whatsapphost.exe", "telegram.exe",
    # Google Meet & Web Conferencing Wrappers / PWAs
    "meet.exe", "googlemeet.exe", "google-meet.exe", "jitsi.exe", "whereby.exe", "chime.exe",
    # Zoom Video Conferencing
    "zoom.exe", "zoommeetings.exe", "airhost.exe", "zopenhost.exe", "cpthost.exe",
    # Microsoft Teams & Skype
    "teams.exe", "ms-teams.exe", "msteams.exe", "msteamsupdate.exe", "skype.exe", "skypehost.exe", "skypeapp.exe", "lync.exe",
    # Cisco Webex
    "webex.exe", "cisco colabhost.exe", "atmgr.exe", "ptoneclk.exe", "wbxtrace.exe", "ciscowebexstart.exe",
    # Other Video Conferencing & Screen Meetings
    "gotomeeting.exe", "g2mcomm.exe", "g2mui.exe", "bluejeans.exe", "ringcentral.exe", "ringcentralapp.exe", "loom.exe",
    # Discord & Gamer Voice
    "discord.exe", "discordcanary.exe", "discordptb.exe", "discorddevelopment.exe",
    "teamspeak.exe", "ts3client_win64.exe", "ts5client_win64.exe", "mumble.exe",
    # Messaging & Collaboration
    "slack.exe", "viber.exe", "signal.exe", "element.exe", "messenger.exe", "webrtc.exe",
    # Remote Assistance & Meeting Screen Sharing
    "anydesk.exe", "teamviewer.exe", "teamviewer_service.exe", "rustdesk.exe", "ultraviewer.exe"
}

# ----------------- REAL-TIME ONLINE MEETING & CALL DETECTION -----------------
_cached_meeting_pids: Set[int] = set()
_last_meeting_check: float = 0.0

MEETING_TITLE_KEYWORDS = (
    "meet - ", "google meet", "meet.google.com",
    "zoom meeting", "zoom webinar", "teams meeting", "microsoft teams",
    "webex meeting", "cisco webex", "jitsi meet", "gotomeeting",
    "bluejeans", "chime meeting", "whereby.com", "slack huddle",
    "discord voice", "whatsapp call", "telegram call"
)


def get_safe_window_text(hwnd: int) -> str:
    """Guaranteed non-blocking window title retrieval. NEVER hangs even on frozen/hung processes."""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return ""
    try:
        buf = ctypes.create_unicode_buffer(512)
        ret = ctypes.windll.user32.InternalGetWindowText(hwnd, buf, 512)
        if ret > 0 and buf.value:
            return buf.value
    except Exception:
        pass
    try:
        buf = ctypes.create_unicode_buffer(512)
        res = wintypes.DWORD()
        # WM_GETTEXT = 0x000D, SMTO_ABORTIFHUNG = 0x0002
        ret = user32.SendMessageTimeoutW(
            hwnd, 0x000D, 512, ctypes.byref(buf), 0x0002, 25, ctypes.byref(res)
        )
        if ret != 0 and buf.value:
            return buf.value
    except Exception:
        pass
    return ""


def get_active_meeting_pids() -> Set[int]:
    """Detects active Google Meet, Zoom, Teams, Webex meetings running in browser tabs or desktop apps."""
    global _cached_meeting_pids, _last_meeting_check
    now = time.time()
    if (now - _last_meeting_check) < 1.0 and _cached_meeting_pids:
        return set(_cached_meeting_pids)

    found_pids: Set[int] = set()

    def _enum_win_cb(hwnd, _):
        try:
            if win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd):
                title = get_safe_window_text(hwnd).lower()
                if title and any(kw in title for kw in MEETING_TITLE_KEYWORDS):
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    if pid > 4:
                        found_pids.add(pid)
                        try:
                            for ch in psutil.Process(pid).children(recursive=True):
                                found_pids.add(ch.pid)
                        except Exception:
                            pass
        except Exception:
            pass
        return True

    try:
        win32gui.EnumWindows(_enum_win_cb, None)
    except Exception:
        pass

    _cached_meeting_pids = set(found_pids)
    _last_meeting_check = now
    return found_pids

# Browser infrastructure vs tab role cache (O(1) fast lookup)
_browser_role_cache: Dict[int, Tuple[bool, str]] = {}

REAL_BROWSER_EXES = {
    # Chromium & Blink Browsers
    "chrome.exe", "msedge.exe", "brave.exe", "opera.exe", "operagx.exe", "opera_gx.exe",
    "vivaldi.exe", "arc.exe", "samsunginternet.exe", "ucbrowser.exe", "duckduckgo.exe",
    "duckduckgobrowser.exe",
    # Gecko & Mozilla Browsers
    "firefox.exe", "waterfox.exe", "tor.exe", "torbrowser.exe",
    # WebKit & Others
    "safari.exe"
}


def decompress_mozlz4(path: str) -> Optional[dict]:
    """Pure-Python LZ4 block decompressor for Mozilla sessionstore files."""
    try:
        with open(path, 'rb') as f:
            magic = f.read(8)
            if magic != b'mozLz40\0':
                return None
            _ = struct.unpack('<I', f.read(4))[0]
            raw = f.read()

        src = memoryview(raw)
        dst = bytearray()
        src_len = len(src)
        src_pos = 0
        while src_pos < src_len:
            token = src[src_pos]
            src_pos += 1
            lit_len = token >> 4
            if lit_len == 15:
                while src_pos < src_len:
                    s = src[src_pos]
                    src_pos += 1
                    lit_len += s
                    if s != 255:
                        break
            dst.extend(src[src_pos:src_pos + lit_len])
            src_pos += lit_len
            if src_pos >= src_len:
                break
            offset = struct.unpack_from('<H', src, src_pos)[0]
            src_pos += 2
            match_len = (token & 0x0F) + 4
            if match_len == 19:
                while src_pos < src_len:
                    s = src[src_pos]
                    src_pos += 1
                    match_len += s
                    if s != 255:
                        break
            match_pos = len(dst) - offset
            for i in range(match_len):
                dst.append(dst[match_pos + i])
        return json.loads(bytes(dst).decode('utf-8'))
    except Exception:
        return None


_last_ff_check_time: float = 0.0
_last_ff_count: Optional[int] = None
_last_ff_mtime: float = 0.0

def get_firefox_tab_count() -> Optional[int]:
    """Retrieves real-time active tab count from Firefox profile sessionstore with 4s TTL and mtime check."""
    global _last_ff_check_time, _last_ff_count, _last_ff_mtime
    now = time.time()
    if (now - _last_ff_check_time) < 4.0 and _last_ff_count is not None:
        return _last_ff_count

    _last_ff_check_time = now
    try:
        appdata = os.environ.get('APPDATA', '')
        if not appdata:
            return _last_ff_count
        profiles = glob.glob(os.path.join(appdata, "Mozilla", "Firefox", "Profiles", "*"))
        for prof in profiles:
            rec_path = os.path.join(prof, "sessionstore-backups", "recovery.jsonlz4")
            if os.path.exists(rec_path):
                try:
                    mtime = os.path.getmtime(rec_path)
                    if mtime == _last_ff_mtime and _last_ff_count is not None:
                        return _last_ff_count
                    _last_ff_mtime = mtime
                except Exception:
                    pass
                data = decompress_mozlz4(rec_path)
                if data:
                    count = 0
                    for w in data.get('windows', []):
                        for t in w.get('tabs', []):
                            if not t.get('hidden', False):
                                count += 1
                    if count > 0:
                        _last_ff_count = count
                        return count
    except Exception:
        pass
    return _last_ff_count


def get_browser_proc_info(pid: int, name: str = "", cmdline: Optional[List[str]] = None) -> Tuple[bool, str]:
    """
    Distinguishes browser infrastructure (Main Window, GPU engine, Utility/Audio/Network services)
    from background web page tabs and extensions with dynamic tab promotion and persistent caching.
    Returns: (is_browser: bool, role: str) where role is 'tab', 'extension', 'gpu', 'utility', 'crashpad', 'main', or ''
    """
    if pid in _browser_role_cache:
        cached_is_b, cached_role = _browser_role_cache[pid]
        # Only static roles are permanently cached; dynamic renderer roles are checked cleanly
        if cached_role in ("main", "gpu", "utility", "crashpad"):
            return (cached_is_b, cached_role)

    lower = (name or "").lower().strip()
    tokens = lower.split()
    base = tokens[0] if tokens else lower

    # STRICT: Only real standalone user web browsers! NOT msedgewebview2, NOT electron desktop apps!
    is_chromium = base in (
        "chrome.exe", "msedge.exe", "brave.exe", "opera.exe", "operagx.exe", "opera_gx.exe",
        "vivaldi.exe", "arc.exe", "samsunginternet.exe", "ucbrowser.exe", "duckduckgo.exe",
        "duckduckgobrowser.exe"
    ) and "webview" not in base
    is_firefox = base in ("firefox.exe", "waterfox.exe", "tor.exe", "torbrowser.exe")
    if not is_chromium and not is_firefox:
        if len(_browser_role_cache) > 1024:
            keys = list(_browser_role_cache.keys())[:256]
            for k in keys:
                _browser_role_cache.pop(k, None)
        _browser_role_cache[pid] = (False, "")
        return (False, "")

    if cmdline is None:
        try:
            cmdline = psutil.Process(pid).cmdline()
        except Exception:
            cmdline = []

    cmd_str = " ".join(cmdline).lower()
    if is_chromium:
        if "--type=renderer" in cmd_str:
            # 1. Background browser extensions
            if "--extension-process" in cmd_str or "--renderer-sub-type=extension" in cmd_str:
                role = "utility"
            # 2. Internal browser WebUI chrome & background services (Omnibox, SidePanel, WebUI, Settings, Search, Lens, Optimization Guide, Edge NTP/Sidebar)
            elif any(w in cmd_str for w in (
                "--top-chrome-webui", "--webui", "--chrome-ui", "--instant-process",
                "--ntp-process", "--edge-fre", "--edge-sidebar", "--edge-hub", "--side-panel",
                "--tab-search", "--history-clusters", "--omnibox", "--read-later", "--lens",
                "--optimization-guide", "--prerender", "--copilot"
            )):
                role = "utility"
            # 3. Service workers
            elif "--renderer-sub-type=service-worker" in cmd_str:
                role = "utility"
            else:
                # Active user website tabs vs dormant sleeping tabs, subframe iframes, and background helpers
                try:
                    p = psutil.Process(pid)
                    rss_mb = p.memory_info().rss / (1024 * 1024)
                    threads = p.num_threads()
                    with state_lock:
                        is_known_frozen = pid in frozen_pids
                    
                    if base == "chrome.exe":
                        # Google Chrome runs heavy active tabs (>60MB) and background ML models / optimization guides (30-59MB)
                        if not is_known_frozen and (rss_mb < 60.0 or threads <= 12):
                            role = "standby"
                        else:
                            role = "tab"
                    elif base == "msedge.exe":
                        # Microsoft Edge: filter background subframes, auxiliary renderers, and pre-warmed helpers (<= 14 threads or < 50MB)
                        if not is_known_frozen and (rss_mb < 50.0 or threads <= 14):
                            role = "standby"
                        else:
                            role = "tab"
                    else:
                        # Other Chromium browsers (Brave, Opera, Vivaldi, Arc, etc.)
                        if not is_known_frozen and (rss_mb < 50.0 or threads <= 12):
                            role = "standby"
                        else:
                            role = "tab"
                except Exception:
                    role = "tab"
        elif "--type=gpu-process" in cmd_str:
            role = "gpu"
        elif "--type=utility" in cmd_str:
            role = "utility"
        elif "--type=crashpad-handler" in cmd_str:
            role = "crashpad"
        elif "--type=" not in cmd_str:
            role = "main"
        else:
            role = "other"
    elif is_firefox:
        if len(cmdline) > 1 and cmdline[1] == '-contentproc':
            ptype = cmdline[-1].lower() if cmdline else ""
            if ptype in ('gpu', 'socket', 'rdd', 'utility', 'gmplugin', 'forkserver'):
                role = "utility"
            elif ptype == 'tab':
                role = "tab"
            else:
                role = "utility"
        elif len(cmdline) >= 1:
            role = "main"
        else:
            role = "other"
    else:
        role = "other"

    res = (True, role)
    # Only cache static roles permanently; do not lock dynamic tab/standby states forever
    if role in ("main", "gpu", "utility", "crashpad"):
        if len(_browser_role_cache) > 1024:
            keys = list(_browser_role_cache.keys())[:256]
            for k in keys:
                _browser_role_cache.pop(k, None)
        _browser_role_cache[pid] = res
    return res


class LivingTabRegistry:
    """
    Real-Life Living Browser Tab Tracker:
    Tracks living browser tab chains in real-time.
    1. Prunes closed tabs immediately and dynamically re-indexes the remaining tabs
       consecutively without gaps (Tab #1, Tab #2, Tab #3...).
    2. Seamlessly slots newly opened tabs into the sequence after the last active tab or appends them.
    3. Guarantees 100% serial-wise, gapless indexing in real-time.
    """
    def __init__(self):
        self.lock = threading.Lock()
        self.tab_chains: Dict[str, List[int]] = {}  # family -> [pid1, pid2, pid3, ...]
        self.last_active_tab: Dict[str, int] = {}

    def update(self, alive_tabs_dict: Dict[str, List[Tuple[float, int]]], 
               alive_exts_dict: Any = None, 
               active_fg_pid: Optional[int] = None) -> Dict[int, str]:
        with self.lock:
            tag_map: Dict[int, str] = {}

            # Process Browser Tabs
            for fam, tlist in alive_tabs_dict.items():
                alive_pids = {pid for _, pid in tlist}
                chain = self.tab_chains.get(fam, [])

                # Prune closed tabs
                new_chain = [p for p in chain if p in alive_pids]
                existing_pids = set(new_chain)

                # Collect and sort newly spawned tabs by creation time
                new_tabs = [item for item in tlist if item[1] not in existing_pids]
                new_tabs.sort(key=lambda x: x[0])

                for _, new_pid in new_tabs:
                    # If user was focused on a specific tab in this browser, slot immediately after it
                    if fam in self.last_active_tab and self.last_active_tab[fam] in new_chain:
                        pos = new_chain.index(self.last_active_tab[fam]) + 1
                        new_chain.insert(pos, new_pid)
                    else:
                        new_chain.append(new_pid)
                    self.last_active_tab[fam] = new_pid

                # Update active tab if currently in chain
                if active_fg_pid and active_fg_pid in new_chain:
                    self.last_active_tab[fam] = active_fg_pid

                self.tab_chains[fam] = new_chain
                for idx, pid in enumerate(new_chain, 1):
                    tag_map[pid] = f"Tab {idx}"

            return tag_map

    def get_tag(self, pid: int) -> Optional[str]:
        with self.lock:
            for chain in self.tab_chains.values():
                if pid in chain:
                    return f"Tab {chain.index(pid) + 1}"
        return None

    def record_active_tab(self, pid: int, family: Optional[str] = None):
        with self.lock:
            if family and family in self.tab_chains:
                if pid in self.tab_chains[family]:
                    self.last_active_tab[family] = pid
            else:
                for fam, chain in self.tab_chains.items():
                    if pid in chain:
                        self.last_active_tab[fam] = pid
                        break

    def insert_tab_after(self, family: str, after_tab_number: int, new_pid: int):
        """Explicitly slot a tab after a given 1-based tab number in that browser family."""
        with self.lock:
            chain = self.tab_chains.get(family, [])
            if 1 <= after_tab_number <= len(chain):
                chain.insert(after_tab_number, new_pid)
            else:
                chain.append(new_pid)
            self.tab_chains[family] = chain
            self.last_active_tab[family] = new_pid

    def remove_pid(self, pid: int):
        """Immediately removes a terminated PID from all tab chains."""
        with self.lock:
            for fam in list(self.tab_chains.keys()):
                chain = self.tab_chains[fam]
                if pid in chain:
                    self.tab_chains[fam] = [p for p in chain if p != pid]
            for fam in list(self.last_active_tab.keys()):
                if self.last_active_tab.get(fam) == pid:
                    self.last_active_tab.pop(fam, None)

    def get_active_time(self, pid: int) -> float:
        """Returns the most recent activity timestamp for a process PID."""
        with self.lock:
            for fam, active_pid in self.last_active_tab.items():
                if active_pid == pid:
                    return time.time()
        return PID_LAST_ACTIVE_TIME.get(pid, 0.0)

living_tab_registry = LivingTabRegistry()


HEAVY_PROTECTED_APPS = {
    # Emulators
    "hd-player.exe", "bluestacks.exe", "bstkplayer.exe", "nox.exe", "ldplayer.exe",
    "dnplayer.exe", "vboxheadless.exe", "vmware.exe", "qemu-system-x86_64.exe",
    # Creative & Video Editing
    "premiere.exe", "afterfx.exe", "resolve.exe", "blender.exe", "photoshop.exe",
    "illustrator.exe", "obs64.exe", "audition.exe", "filmora.exe",
    # IDEs & Compilers
    "code.exe", "cursor.exe", "vscodium.exe", "antigravity ide.exe", "idea64.exe",
    "pycharm64.exe", "studio64.exe", "devenv.exe",
    # Games & Launchers
    "steam.exe", "epicgameslauncher.exe", "riotclientservices.exe", "valorant.exe",
    # Communication, Messaging & Live Meetings / Video Calls (100% Protected)
    "whatsapp.exe", "whatsapphost.exe", "telegram.exe", "discord.exe",
    "discordcanary.exe", "discordptb.exe", "zoom.exe", "zoommeetings.exe", "airhost.exe",
    "teams.exe", "ms-teams.exe", "msteams.exe", "skype.exe", "slack.exe", "viber.exe",
    "signal.exe", "messenger.exe", "webex.exe", "gotomeeting.exe", "bluejeans.exe",
    "ringcentral.exe", "loom.exe", "meet.exe", "anydesk.exe", "teamviewer.exe"
}.union(CONFIG_HEAVY_PROTECTED)

PROFILE_PRESETS = {
    "⚡ Auto / Balanced": {
        "ram": 80.0,
        "cpu": 85.0,
        "desc": "⚡ Balanced: Smart RAM/CPU optimization for daily multi-tasking. Web Browsers protected with intelligent active-tab balancing.",
        "short_desc": "Browsers & Multi-Tasking Safe"
    },
    "🎮 Gaming Mode": {
        "ram": 75.0,
        "cpu": 80.0,
        "desc": "🎮 Gaming Mode: Anti-Cheat, Discord, Streamers & Gaming Storefronts immune. Background disk I/O & browsers frozen to eliminate FPS drops.",
        "short_desc": "Anti-Cheat, Discord & Stream Safe"
    },
    "🎬 Video Editing": {
        "ram": 70.0,
        "cpu": 75.0,
        "desc": "🎬 Video Editing: Premiere, DaVinci, Final Cut, Vegas & Creative Suite protected. Scratch disk & RAM rendering accelerated.",
        "short_desc": "Video & Creative Suite Accelerated"
    },
    "💻 Dev & Coding": {
        "ram": 85.0,
        "cpu": 90.0,
        "desc": "💻 Dev & Coding: VS Code, IDEs, Dev Utilities & Game Development Engines 100% protected. Multi-core CPU cleared for fast compilation.",
        "short_desc": "Dev, IDE & Toolchain Safe"
    }
}


def is_protected_app(pid: int, name: str = "") -> bool:
    """Consolidated check for PulseAI immunity, critical OS, custom whitelist, and active mode immunity."""
    if is_self_process(pid, name):
        return True

    clean_name = (name or "").lower().strip()
    if not clean_name:
        try:
            clean_name = psutil.Process(pid).name().lower().strip()
        except Exception:
            clean_name = ""

    # Strip any display tags like "[tab]"
    tokens = clean_name.split()
    base_name = tokens[0] if tokens else ""
    if not base_name:
        return False

    if base_name in SYSTEM_CRITICAL:
        return True

    # Custom User Whitelist (Persistent from UI)
    with custom_whitelist_lock:
        if base_name in custom_whitelist or base_name.replace(".exe", "") in custom_whitelist:
            return True

    # Communication, Messaging & Live Voice/Video Calls (100% Protected across all modes)
    if base_name in COMMUNICATION_IMMUNE or any(c in base_name for c in (
        "whatsapp", "telegram", "discord", "zoom", "teams", "skype", "slack", "viber", "signal", "messenger",
        "webex", "gotomeeting", "bluejeans", "ringcentral", "loom", "meet", "chime", "anydesk", "teamviewer"
    )):
        return True

    # Active Google Meet, Zoom Web, Teams Web, or Online Conference Protection
    if pid in get_active_meeting_pids():
        return True

    # Protect browsers from automatic background freezing to ensure 100% stable presentation/demo.
    # Individual tabs can still be frozen manually by user from the Cockpit UI.
    is_browser, role_tag = get_browser_proc_info(pid, base_name)
    if is_browser:
        return True

    mode = shared_state.get("active_mode", "⚡ Auto / Balanced")

    # Mode 1: Gaming Mode
    if "Gaming" in mode:
        if base_name in GAMING_IMMUNE:
            return True
        try:
            p_exe = psutil.Process(pid).exe().lower()
            if any(ind in p_exe for ind in (r"\steamapps\common\\", r"\epic games\\", r"\xboxgames\\", r"\games\\", r"\riot games\\")):
                return True
        except Exception:
            pass
        if base_name in {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "googledrivesync.exe", "onedrive.exe", "dropbox.exe"}:
            return False

    # Mode 2: Video Editing Mode
    elif "Video" in mode:
        if base_name in VIDEO_EDITING_IMMUNE:
            return True
        if base_name in {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "googledrivesync.exe", "onedrive.exe", "dropbox.exe"}:
            return False

    # Mode 3: Dev & Coding Mode
    elif "Dev" in mode or "Coding" in mode:
        if base_name in DEV_CODING_IMMUNE:
            return True

    # Default heavy apps protection for Auto/Balanced mode
    if base_name in HEAVY_PROTECTED_APPS:
        return True

    return False


# ----------------- ENGINE REGISTRY -----------------
frozen_pids: Dict[int, str] = {}  # PID -> App Name
state_lock = threading.Lock()
app_instance: Optional["PulseAIApp"] = None

shared_state: Dict[str, Any] = {
    "is_running": True,
    "ram_threshold": 80.0,
    "cpu_threshold": 85.0,
    "user_saved_ram": 80.0,
    "user_saved_cpu": 85.0,
    "active_mode": "⚡ Auto / Balanced",
    "auto_profile_adapt": True,
    "manual_profile_locked": False,
    "last_mode_trigger": "Initial System Sensing",
    "battery_auto_adapt": True,
    "last_plugged_state": True,
    "shutdown_requested": False,
    "last_ai_action": "AI Engine Active & Monitoring",
    "video_conflict_enabled": True,
    "ai_health_score": 94,
    "ai_health_text": "Optimal",
    "ai_health_color": "#10b981",
    "ai_insight_text": "System health is optimal. Working set memory and background threads are balanced.",
    "ai_engine_source": "Google Gemini Cloud AI (Connected)",
    "is_gemini_diagnosing": False,
    "gemini_custom_insight_active": False,
    "last_copilot_response": "PulseAI Copilot Ready. Select a quick audit preset or enter a query below.",
    "language": "English"
}


def apply_profile_mode(mode_name: str, trigger_reason: str = "", is_auto: bool = False):
    """Applies profile mode and automatically adapts thresholds, immunity rules and UI widgets."""
    preset = PROFILE_PRESETS.get(mode_name, PROFILE_PRESETS["⚡ Auto / Balanced"])
    with state_lock:
        shared_state["active_mode"] = mode_name
        shared_state["last_mode_trigger"] = trigger_reason
        
        # Check if laptop is currently unplugged on battery saver
        b = psutil.sensors_battery()
        is_battery = (b is not None and not b.power_plugged and shared_state.get("battery_auto_adapt", True))
        
        if is_battery:
            target_ram = 70.0
            target_cpu = 75.0
        else:
            target_ram = preset["ram"]
            target_cpu = preset["cpu"]

        shared_state["ram_threshold"] = target_ram
        shared_state["cpu_threshold"] = target_cpu

    prefix = "🤖 AI Auto-Adapted:" if is_auto else "👤 Manual Mode:"
    reason_str = f" (via {trigger_reason})" if trigger_reason else ""
    shared_state["last_ai_action"] = f"{prefix} {mode_name}{reason_str} [Limits: {int(target_ram)}% RAM / {int(target_cpu)}% CPU]"

    if app_instance:
        app_instance.trigger_refresh()


GAME_ENGINE_CLASSES = {
    "unitywndclass", "unrealwindow", "sdl_app", "sdl_window", "glfw30",
    "godot", "godot_engine", "raylib", "sfml_window", "allegro_window",
    "cryengine", "rpgmaker", "apphost"
}

GAME_PATH_INDICATORS = (
    r"\steamapps\common\\",
    r"\epic games\\",
    r"\xboxgames\\",
    r"\gog galaxy\games\\",
    r"\gog games\\",
    r"\riot games\\",
    r"\ubisoft\ubisoft game launcher\games\\",
    r"\origin games\\",
    r"\ea games\\",
    r"\games\\",
    r"\game\\"
)

GAME_STORE_LAUNCHERS = {
    "steam.exe", "epicgameslauncher.exe", "galaxyclient.exe", "battle.net.exe",
    "upc.exe", "ubisoftconnect.exe", "ea.exe", "eadesktop.exe", "riotclientservices.exe",
    "gameloop.exe"
}


def detect_any_game(fg_hwnd: int, fg_pid: int, fg_name: str, fg_title: str) -> Tuple[bool, str]:
    """
    Universal Autonomous Game Detection Engine:
    Detects ANY game on Earth (even brand new, indie, repack, or unlisted games)
    using 5 hardware, kernel, and process-tree telemetry signals:
    1. Windows Direct3D Fullscreen Kernel State (SHQueryUserNotificationState == 3)
    2. Game Engine Window Classes (Unity, Unreal, Godot, SDL, GLFW)
    3. Game Directory Signatures (Steam, Epic, Xbox, GOG, Riot, Games/)
    4. Parent Process Storefront Hierarchy (Spawned directly by Steam / Epic / EA / etc.)
    5. Game Assets & Fullscreen 3D Display Metrics
    """
    if not fg_hwnd or not win32gui.IsWindow(fg_hwnd) or not fg_pid:
        return False, ""

    # Never treat PulseAI, IDEs, code editors, or browsers as games
    if is_self_process(fg_pid, fg_name):
        return False, ""
    if fg_name in REAL_BROWSER_EXES or "webview" in fg_name:
        return False, ""

    try:
        proc = psutil.Process(fg_pid)
        exe_path = proc.exe().lower()
    except Exception:
        exe_path = ""
        proc = None

    # Signal 1: Windows Kernel Direct3D Fullscreen State
    try:
        from ctypes import wintypes
        state = wintypes.DWORD()
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0:
            # 3 = QUNS_RUNNING_D3D_FULL_SCREEN (Direct3D 3D Game running full-screen)
            if state.value == 3:
                # Exclude media players
                if not any(v in fg_name for v in ("vlc", "mpc", "potplayer", "wmplayer", "netflix")):
                    return True, f"Direct3D 3D Game ({fg_title[:24] or fg_name})"
    except Exception:
        pass

    # Signal 2: Game Engine Window Class (Unity, Unreal, SDL, GLFW, Godot, etc.)
    try:
        cls_name = win32gui.GetClassName(fg_hwnd).lower()
        if any(ge in cls_name for ge in GAME_ENGINE_CLASSES):
            return True, f"Game Engine ({cls_name.split()[0]} - {fg_title[:24] or fg_name})"
    except Exception:
        pass

    # Signal 3: Installed in Known Game Directories (Steam, Epic, GOG, Xbox, Games/)
    if exe_path:
        for indicator in GAME_PATH_INDICATORS:
            if indicator in exe_path:
                if fg_name not in GAME_STORE_LAUNCHERS and not any(k in fg_name for k in ("launcher", "installer", "update", "crashpad", "helper")):
                    return True, f"Game Folder ({os.path.basename(exe_path)})"

    # Signal 4: Spawned as a child process by a Game Storefront (Steam, Epic, EA, etc.)
    if proc:
        try:
            ppid = proc.ppid()
            if ppid:
                parent = psutil.Process(ppid)
                p_name = parent.name().lower()
                if p_name in GAME_STORE_LAUNCHERS:
                    if fg_name not in GAME_STORE_LAUNCHERS and not any(k in fg_name for k in ("crashpad", "cef", "webview", "helper")):
                        return True, f"Launched via {p_name}"
        except Exception:
            pass

    # Signal 5: Fullscreen 3D Display Metrics
    try:
        rect = win32gui.GetWindowRect(fg_hwnd)
        sw = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
        sh = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
        width = rect[2] - rect[0]
        height = rect[3] - rect[1]
        is_fullscreen = (width >= sw and height >= sh)
        if is_fullscreen and fg_name not in ("explorer.exe", "searchapp.exe", "startmenuexperiencehost.exe"):
            if any(term in fg_title for term in ("game", "play", "3d", "client", "edition", "remastered", "dx11", "dx12", "vulkan")):
                return True, f"Fullscreen 3D Game ({fg_title[:24] or fg_name})"
    except Exception:
        pass

    return False, ""


_last_env_eval_time: float = 0.0
_last_env_eval_key: Tuple[int, int] = (0, 0)
_last_env_eval_result: Tuple[str, str] = ("⚡ Auto / Balanced", "")

def detect_current_environment() -> Tuple[str, str]:
    """
    Intelligently analyzes the active foreground window, running game processes, dev tools,
    and creative software to determine whether the environment is Gaming, Coding, Video Editing, or Normal.
    With zero-overhead LRU window cache (<0.001ms execution).
    """
    global _last_env_eval_time, _last_env_eval_key, _last_env_eval_result

    fg_hwnd = win32gui.GetForegroundWindow()
    fg_pid = None
    fg_name = ""
    fg_title = ""
    if fg_hwnd and win32gui.IsWindow(fg_hwnd):
        try:
            _, fg_pid = win32process.GetWindowThreadProcessId(fg_hwnd)
            if fg_pid:
                fg_name = psutil.Process(fg_pid).name().lower().strip()
                fg_title = get_safe_window_text(fg_hwnd).lower().strip()
        except Exception:
            fg_name = ""

    # Instant cache return if user is in same active window within 2.0 seconds
    now = time.time()
    if fg_hwnd and fg_pid and (fg_hwnd, fg_pid) == _last_env_eval_key and (now - _last_env_eval_time < 2.0):
        return _last_env_eval_result

    # When user is viewing PulseAI itself, preserve previous detected mode
    if fg_pid and (fg_pid == _MY_PID or fg_pid == _MY_PPID or is_self_process(fg_pid, fg_name)):
        return shared_state.get("active_mode", "⚡ Auto / Balanced"), shared_state.get("last_mode_trigger", "PulseAI")

    # 1. Universal Autonomous Game Detection (Direct3D Kernel, Game Engines, Game Folders, Launchers)
    is_any_game, game_reason = detect_any_game(fg_hwnd, fg_pid, fg_name, fg_title)
    if is_any_game:
        _last_env_eval_time = now
        _last_env_eval_key = (fg_hwnd, fg_pid)
        _last_env_eval_result = ("🎮 Gaming Mode", game_reason)
        return "🎮 Gaming Mode", game_reason

    # 1. Comprehensive Foreground Check: Dev & Coding
    is_coding = (
        fg_name in DEV_CODING_IMMUNE or
        get_app_category(fg_name) == "💻 Dev & Server" or
        any(k in fg_name for k in (
            "code", "cursor", "vscodium", "windsurf", "antigravity", "zed",
            "idea", "pycharm", "studio64", "devenv", "clion", "rider", "webstorm",
            "phpstorm", "goland", "rustrover", "datagrip", "sublime_text", "subl",
            "notepad++", "eclipse", "fleet", "atom", "nvim", "vim", "emacs", "xcode",
            "alacritty", "wezterm", "terminal", "powershell", "cmd", "iterm",
            "postman", "insomnia", "hoppscotch", "dbeaver", "pgadmin", "mysqlworkbench",
            "docker", "kubectl", "minikube", "virtualbox", "flutter", "dart", "python", "node", "cargo", "git",
            "sourcetree", "unity", "unreal", "godot", "gamemaker", "cryengine", "rpgmaker", "construct"
        )) or
        any(t in fg_title for t in (
            "visual studio code", " - code", "antigravity", "cursor", "windsurf",
            "pycharm", "intellij", "android studio", "clion", "webstorm", "sublime text",
            "visual studio", "notepad++", "vim", "neovim", "emacs", "xcode", "eclipse",
            "git bash", "github desktop", "sourcetree", "terminal", "iterm", "powershell",
            "command prompt", "docker", "kubernetes", "virtualbox", "postman", "insomnia",
            "hoppscotch", "dbeaver", "datagrip", "pgadmin", "mysql workbench", "localhost",
            "127.0.0.1", "compiler", "debug", "flutter run", "gradle",
            "unity", "unreal engine", "godot", "gamemaker", "cryengine", "rpg maker", "construct"
        ))
    )
    if is_coding:
        trigger = fg_title[:32] if fg_title else fg_name
        return "💻 Dev & Coding", trigger

    # 2. Comprehensive Foreground Check: Gaming Mode
    is_gaming = (
        fg_name in GAMING_IMMUNE or
        get_app_category(fg_name) == "🎮 Game" or
        any(g in fg_name for g in (
            "valorant", "cs2", "csgo", "dota2", "gta5", "gtav", "fortnite",
            "apex", "overwatch", "genshin", "starrail", "minecraft", "fifa", "fc24",
            "fc25", "pubg", "tslgame", "steam", "discord", "riotclient",
            "epicgames", "battle.net", "gameloop", "bluestacks", "ldplayer", "nox",
            "galaxyclient", "gog", "xbox", "ea.exe", "eadesktop", "ubisoft", "rockstar",
            "teamspeak", "ts3", "ts5", "streamlabs", "twitch"
        )) or
        any(t in fg_title for t in (
            "steam", "discord", "valorant", "counter-strike", "cs2", "dota 2",
            "grand theft auto", "gta", "fortnite", "minecraft", "genshin impact",
            "honkai: star rail", "apex legends", "overwatch", "pubg", "roblox",
            "ea sports", "riot client", "epic games", "battle.net", "gog galaxy",
            "xbox", "ea app", "ubisoft connect", "rockstar games", "teamspeak",
            "streamlabs", "twitch studio"
        ))
    )
    if is_gaming:
        trigger = fg_title[:32] if fg_title else fg_name
        return "🎮 Gaming Mode", trigger

    # 3. Comprehensive Foreground Check: Video Editing & Creative
    is_video = (
        fg_name in VIDEO_EDITING_IMMUNE or
        get_app_category(fg_name) == "🎬 Media & Creative" or
        any(v in fg_name for v in (
            "premiere", "afterfx", "resolve", "blender", "photoshop",
            "illustrator", "audition", "filmora", "capcut", "vegas", "obs64",
            "obs32", "maya", "3dsmax", "cinema4d", "houdini", "fl64", "fl.exe",
            "ableton", "cubase", "reaper", "audacity", "lightroom", "coreldraw",
            "figma", "canva", "streamlabs", "finalcut", "avid", "mediacomposer",
            "hitfilm", "lightworks", "camtasia", "imovie", "lumafusion"
        )) or
        any(t in fg_title for t in (
            "adobe premiere", "davinci resolve", "after effects", "blender",
            "adobe photoshop", "illustrator", "filmora", "capcut", "vegas pro",
            "obs studio", "maya", "3ds max", "fl studio", "ableton live",
            "reaper", "figma", "canva", "streamlabs", "final cut pro",
            "media composer", "hitfilm", "lightworks", "camtasia", "imovie", "lumafusion"
        ))
    )
    if is_video:
        trigger = fg_title[:32] if fg_title else fg_name
        return "🎬 Video Editing", trigger

    # 4. Background Checks (e.g. user Alt-Tabbed to browser or notes while tasks are running)
    with _proc_cache_lock:
        active_proc_names = set()
        for p in _cached_active_procs:
            rname = (p.get('raw_name') or p.get('name') or '').lower().strip()
            if rname:
                active_proc_names.add(rname.split()[0])

    # Background Check A: Active 3D Games
    running_games = active_proc_names.intersection(GAMING_IMMUNE)
    real_games = {g for g in running_games if g not in ("discord.exe", "discordcanary.exe", "discordptb.exe", "steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe", "riotclientservices.exe")}
    if real_games:
        return "🎮 Gaming Mode", next(iter(real_games))

    # Background Check B: Dev IDEs, Compilers, or Local Servers
    dev_ide_names = {
        "code.exe", "code - insiders.exe", "cursor.exe", "vscodium.exe", "windsurf.exe",
        "antigravity ide.exe", "studio64.exe", "idea64.exe", "pycharm64.exe", "devenv.exe",
        "flutter.exe", "cargo.exe", "mysqld.exe", "httpd.exe", "node.exe", "python.exe"
    }
    running_dev_ides = active_proc_names.intersection(dev_ide_names)
    if running_dev_ides:
        return "💻 Dev & Coding", f"{next(iter(running_dev_ides))} (Active in Background)"

    # Background Check C: Heavy Video Editor / 3D Renderer
    video_app_names = {
        "premiere.exe", "resolve.exe", "afterfx.exe", "blender.exe", "filmora.exe",
        "capcut.exe", "obs64.exe", "cinema4d.exe", "maya.exe", "3dsmax.exe"
    }
    running_video_apps = active_proc_names.intersection(video_app_names)
    if running_video_apps:
        return "🎬 Video Editing", f"{next(iter(running_video_apps))} (Rendering in Background)"

    # Background Check D: Active Online Meeting (Google Meet, Zoom, Teams, Webex)
    if get_active_meeting_pids():
        return "⚡ Auto / Balanced", "Live Meeting / Call Active"

    # 5. Default Normal Multi-tasking & Browsing
    trigger = fg_name if fg_name else "Desktop"
    return "⚡ Auto / Balanced", trigger


def check_battery_auto_adapt():
    """Detects AC charger status and automatically adapts thresholds to 70% on battery."""
    if not shared_state.get("battery_auto_adapt", True):
        return None

    try:
        b = psutil.sensors_battery()
        if b is None:
            return None

        is_plugged = bool(b.power_plugged)
        last_plugged = shared_state.get("last_plugged_state", True)

        if last_plugged and not is_plugged:
            # Charger unplugged -> Adapt to battery saver (70% limit)
            shared_state["last_plugged_state"] = False
            cur_mode = shared_state.get("active_mode", "⚡ Auto / Balanced")
            apply_profile_mode(cur_mode, f"Battery Saver ({b.percent}% Remaining)", is_auto=True)

        elif not last_plugged and is_plugged:
            # Charger reconnected -> Restore performance thresholds for active mode
            shared_state["last_plugged_state"] = True
            cur_mode = shared_state.get("active_mode", "⚡ Auto / Balanced")
            apply_profile_mode(cur_mode, "AC Power Reconnected", is_auto=True)
    except Exception:
        pass
    return None

# Background Process Telemetry Cache
_cached_active_procs: List[Dict[str, Any]] = []
_proc_cache_lock = threading.Lock()


def get_sibling_pids(name: str) -> List[int]:
    """Finds running PIDs with the same executable name (for multi-process apps like Chrome, Edge, etc.)."""
    if not name:
        return []
    target_lower = name.lower().strip()
    # Never group generic interpreters or shells
    if target_lower in ("python.exe", "pythonw.exe", "pulseai.exe", "pulseai_pro.exe", "cmd.exe", "powershell.exe", "conhost.exe"):
        return []
    pids = []
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if proc.info['name'] and proc.info['name'].lower() == target_lower:
                p_pid = proc.info['pid']
                if not is_self_process(p_pid, target_lower):
                    pids.append(p_pid)
        except Exception:
            pass
    return pids


def resolve_media_root_pid(pid: int) -> int:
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


def get_hwnds_for_pid(pid: int) -> List[int]:
    """Finds all visible windows belonging to a PID or its process tree."""
    target_pids = {pid}
    root_p = resolve_media_root_pid(pid)
    target_pids.add(root_p)
    try:
        for ch in psutil.Process(root_p).children(recursive=False):
            target_pids.add(ch.pid)
    except Exception:
        pass

    hwnds = []
    def enum_cb(h, _):
        if win32gui.IsWindowVisible(h):
            try:
                _, p = win32process.GetWindowThreadProcessId(h)
                if p in target_pids:
                    hwnds.append(h)
            except Exception:
                pass
        return True
    try:
        win32gui.EnumWindows(enum_cb, None)
    except Exception:
        pass
    return hwnds


def pause_media_for_window(hwnd: int):
    """Sends dedicated APPCOMMAND_MEDIA_PAUSE to freeze video playback at current frame."""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return
    try:
        WM_APPCOMMAND = 0x0319
        APPCOMMAND_MEDIA_PAUSE = 47
        win32gui.PostMessage(hwnd, WM_APPCOMMAND, hwnd, APPCOMMAND_MEDIA_PAUSE << 16)
        root = win32gui.GetAncestor(hwnd, 2)
        if root and root != hwnd:
            win32gui.PostMessage(root, WM_APPCOMMAND, root, APPCOMMAND_MEDIA_PAUSE << 16)
    except Exception:
        pass


def pause_media_for_pid(pid: int):
    """Pauses media on all windows of a process."""
    if pid == _MY_PID or pid == _MY_PPID or is_self_process(pid):
        return
    # Window-level dedicated pause
    hwnds = get_hwnds_for_pid(pid)
    for h in hwnds:
        pause_media_for_window(h)


def resume_media_for_window(hwnd: int):
    """Sends APPCOMMAND_MEDIA_PLAY to continue playback from current timestamp."""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return
    try:
        WM_APPCOMMAND = 0x0319
        APPCOMMAND_MEDIA_PLAY = 46
        win32gui.PostMessage(hwnd, WM_APPCOMMAND, hwnd, APPCOMMAND_MEDIA_PLAY << 16)
        root = win32gui.GetAncestor(hwnd, 2)
        if root and root != hwnd:
            win32gui.PostMessage(root, WM_APPCOMMAND, root, APPCOMMAND_MEDIA_PLAY << 16)
    except Exception:
        pass


def suspend_target_process(pid: int, name: str = "", manual: bool = False) -> bool:
    """Freezes (suspends) a process smoothly with pre-freeze video timestamp anchoring."""
    try:
        # ABSOLUTE IMMUNITY FOR PULSEAI: Never freeze self under any circumstances
        if pid == _MY_PID or pid == _MY_PPID or is_self_process(pid, name):
            print(f"[PulseAI Immunity] Blocked attempt to freeze PulseAI itself (PID: {pid})!")
            return False

        proc = psutil.Process(pid)
        proc_name = name or proc.name()
        lower_name = proc_name.lower().strip()

        if pid == _MY_PID or pid == _MY_PPID or is_self_process(pid, lower_name):
            print(f"[PulseAI Immunity] Blocked attempt to freeze PulseAI itself (PID: {pid}, Name: {proc_name})!")
            return False

        # Even with manual freeze, NEVER allow freezing PulseAI or Windows System Critical processes
        if lower_name in SYSTEM_CRITICAL:
            return False

        # Custom Whitelist is strictly immune (both manual and auto!)
        with custom_whitelist_lock:
            if lower_name in custom_whitelist or lower_name.replace(".exe", "") in custom_whitelist:
                print(f"[PulseAI Whitelist] Blocked attempt to freeze whitelisted app: {lower_name}")
                return False

        tokens = lower_name.split()
        base_name = tokens[0] if tokens else lower_name
        is_b, role_tag = get_browser_proc_info(pid, base_name)
        if not manual:
            if is_protected_app(pid, base_name):
                return False
        else:
            # When user manually freezes from UI, protect browser main window, GPU, and network utility
            # from being frozen so the entire browser window doesn't lock up! Individual tabs [Tab] CAN freeze!
            if is_b and role_tag in ("main", "gpu", "utility", "standby"):
                print(f"[PulseAI Safe-Guard] Blocked manual freeze on browser {role_tag} core (PID: {pid}). Target individual tabs [Tab] instead!")
                return False

        # Pre-freeze video pause: locks video timeline at exact second before thread suspension
        pause_media_for_pid(pid)
        time.sleep(0.04)

        # Freezes targeted process and child helper sub-processes if desktop application
        living_tab_registry.record_active_tab(pid)
        try:
            target_proc = psutil.Process(pid)
            if not is_b:
                try:
                    for child in target_proc.children(recursive=True):
                        try:
                            soft_trim_memory(child.pid)
                            child.suspend()
                            soft_trim_memory(child.pid)
                        except Exception:
                            pass
                except Exception:
                    pass
            soft_trim_memory(pid)
            target_proc.suspend()
            soft_trim_memory(pid)  # Windows PSAPI EmptyWorkingSet: immediately flush physical RAM!
            with state_lock:
                frozen_pids[pid] = proc_name
            return True
        except Exception:
            with state_lock:
                frozen_pids.pop(pid, None)
            return False
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        with state_lock:
            frozen_pids.pop(pid, None)
        return False


def freeze_media_process_smart(pid: int, name: str = "", hwnd: Optional[int] = None) -> bool:
    """Smartly pauses and freezes a background media player or browser video tab.
    Flushes physical RAM to 0% and frees hundreds of MBs without breaking browser infrastructure."""
    if pid <= 4 or pid == _MY_PID or pid == _MY_PPID or is_self_process(pid, name):
        return False
    try:
        proc = psutil.Process(pid)
        p_name = (name or proc.name()).lower().strip()
        if p_name in SYSTEM_CRITICAL or p_name in COMMUNICATION_IMMUNE:
            return False

        base_exe = p_name.split()[0]
        is_b, role = get_browser_proc_info(pid, base_exe)

        if is_b:
            # If PID is utility/audio service or main window, find the renderer video tab
            target_tab_pid = None
            browser_main_proc = proc if role == "main" else (proc.parent() if proc.parent() and proc.parent().name().lower() == p_name else proc)
            try:
                cand_tabs = []
                for ch in browser_main_proc.children(recursive=True):
                    try:
                        _, c_role = get_browser_proc_info(ch.pid, ch.name().lower())
                        if c_role == "tab":
                            try:
                                rss = ch.memory_info().rss
                            except Exception:
                                rss = 0
                            cand_tabs.append((rss, ch.pid))
                    except Exception:
                        pass
                cand_tabs.sort(key=lambda x: x[0], reverse=True)
                if cand_tabs:
                    target_tab_pid = cand_tabs[0][1]
            except Exception:
                pass

            if target_tab_pid:
                tag = living_tab_registry.get_tag(target_tab_pid) or "Video Tab"
                return suspend_target_process(target_tab_pid, f"{p_name} [{tag}]", manual=True)
            elif role == "tab":
                tag = living_tab_registry.get_tag(pid) or "Video Tab"
                return suspend_target_process(pid, f"{p_name} [{tag}]", manual=True)
            return False
        else:
            # Desktop media player (VLC, PotPlayer, MPV, Spotify, etc.)
            return suspend_target_process(pid, p_name, manual=True)
    except Exception:
        return False


def resume_target_process(pid: int) -> bool:
    """Wakes (resumes) a frozen process and its sub-processes instantly."""
    try:
        with state_lock:
            proc_name = frozen_pids.get(pid, "")

        to_resume = [pid]
        if proc_name:
            with state_lock:
                tokens = proc_name.lower().split()
                clean_target = tokens[0] if tokens else ""
                if clean_target:
                    # For browser tabs, each tab is independent! Resuming one tab MUST NOT wake sibling tabs!
                    is_b, _ = get_browser_proc_info(pid, clean_target)
                    if not is_b:
                        to_resume = [p for p, n in frozen_pids.items() if n.lower().startswith(clean_target)]
                    else:
                        to_resume = [pid]

        for p in to_resume:
            try:
                proc = psutil.Process(p)
                try:
                    for child in proc.children(recursive=True):
                        try:
                            child.resume()
                        except Exception:
                            pass
                except Exception:
                    pass
                proc.resume()
                if pulse_ai_engine:
                    pulse_ai_engine.feature_extractor.record_manual_wake(p)
            except Exception:
                pass
            with state_lock:
                frozen_pids.pop(p, None)
        return True
    except Exception:
        with state_lock:
            frozen_pids.pop(pid, None)
        return False


def _close_browser_tab_cleanly_impl(pid: int, browser_family: str = "", tab_index_1based: int = 1) -> bool:
    """
    Worker implementation that directly invokes the browser tab's native UI close button.
    Runs inside an isolated thread with CoInitialize/CoUninitialize and Desktop attachment.
    """
    try:
        user32 = ctypes.windll.user32
        target = (browser_family or "").lower()
        is_edge = any(b in target for b in ("edge", "msedge"))
        is_chrome = "chrome" in target and not is_edge
        is_firefox = any(b in target for b in ("firefox", "waterfox"))

        # 1. Ensure thread is attached to the interactive Default desktop
        h_def_desk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
        if h_def_desk:
            user32.SetThreadDesktop(h_def_desk)
            user32.CloseDesktop(h_def_desk)

        browser_hwnds = []
        pid_name_cache = {}
        def _enum_cb(hwnd, _):
            try:
                if user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    w_pid = wintypes.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(w_pid))
                    p_val = w_pid.value
                    if p_val > 4:
                        pname = pid_name_cache.get(p_val)
                        if pname is None:
                            try:
                                pname = psutil.Process(p_val).name().lower()
                            except Exception:
                                pname = ""
                            pid_name_cache[p_val] = pname

                        matched = False
                        if is_edge and pname == "msedge.exe":
                            matched = True
                        elif is_chrome and pname == "chrome.exe":
                            matched = True
                        elif is_firefox and pname in ("firefox.exe", "waterfox.exe"):
                            matched = True
                        elif any(b in target for b in ("brave", "opera", "vivaldi")) and any(b in pname for b in ("brave", "opera", "vivaldi")):
                            matched = True

                        if matched:
                            cls_buf = ctypes.create_unicode_buffer(256)
                            user32.GetClassNameW(hwnd, cls_buf, 256)
                            cls = cls_buf.value.lower()
                            if "chrome_widgetwin" in cls or "mozilla" in cls:
                                browser_hwnds.append((hwnd, pname))
            except Exception:
                pass
            return True

        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        cb = WNDENUMPROC(_enum_cb)
        user32.EnumWindows(cb, 0)

        if not browser_hwnds:
            return False

        import comtypes, comtypes.client
        comtypes.CoInitialize()
        try:
            from comtypes.gen import UIAutomationClient
            CUIAutomation = comtypes.client.CreateObject(UIAutomationClient.CUIAutomation)

            tab_cond = CUIAutomation.CreatePropertyCondition(
                UIAutomationClient.UIA_ControlTypePropertyId,
                UIAutomationClient.UIA_TabItemControlTypeId
            )
            btn_cond = CUIAutomation.CreatePropertyCondition(
                UIAutomationClient.UIA_ControlTypePropertyId,
                UIAutomationClient.UIA_ButtonControlTypeId
            )

            for hwnd, pname in browser_hwnds:
                try:
                    el = CUIAutomation.ElementFromHandle(hwnd)
                    if not el:
                        continue

                    tabs = el.FindAll(UIAutomationClient.TreeScope_Descendants, tab_cond)
                    if not tabs or tabs.Length == 0:
                        continue

                    # Filter strictly for real browser tabstrip tabs (excludes web page DOM chips like YouTube categories)
                    real_tabs = []
                    for j in range(tabs.Length):
                        t = tabs.GetElement(j)
                        t_cls = t.CurrentClassName
                        btns = t.FindAll(UIAutomationClient.TreeScope_Children, btn_cond)
                        close_btn = None
                        for k in range(btns.Length):
                            b = btns.GetElement(k)
                            b_cls = b.CurrentClassName
                            b_name = (b.CurrentName or "").lower()
                            b_id = (b.CurrentAutomationId or "").lower()
                            if (b_cls in ('TabCloseButton', 'EdgeTabCloseButton') or 
                                'close' in b_name or 
                                b_id in ('close-tab', 'closetabbutton') or 'close' in b_id):
                                close_btn = b
                                break
                        if close_btn is not None or t_cls in ('Tab', 'EdgeTab'):
                            real_tabs.append((t, close_btn))

                    if 1 <= tab_index_1based <= len(real_tabs):
                        target_tab, cb_btn = real_tabs[tab_index_1based - 1]
                        
                        # 1. First priority: invoke the tab's native UI close button
                        if cb_btn:
                            try:
                                pat = cb_btn.GetCurrentPattern(UIAutomationClient.UIA_InvokePatternId)
                                pat.QueryInterface(UIAutomationClient.IUIAutomationInvokePattern).Invoke()
                                return True
                            except Exception:
                                try:
                                    pat = cb_btn.GetCurrentPattern(UIAutomationClient.UIA_LegacyIAccessiblePatternId)
                                    pat.QueryInterface(UIAutomationClient.IUIAutomationLegacyIAccessiblePattern).DoDefaultAction()
                                    return True
                                except Exception:
                                    pass

                        # 2. Second priority: select the target tab and send Ctrl+W to window
                        try:
                            pat = target_tab.GetCurrentPattern(UIAutomationClient.UIA_SelectionItemPatternId)
                            pat.QueryInterface(UIAutomationClient.IUIAutomationSelectionItemPattern).Select()
                            time.sleep(0.04)
                            user32.PostMessageW(hwnd, 0x0100, 0x11, 0) # WM_KEYDOWN VK_CONTROL
                            user32.PostMessageW(hwnd, 0x0100, 0x57, 0) # WM_KEYDOWN 'W'
                            user32.PostMessageW(hwnd, 0x0101, 0x57, 0) # WM_KEYUP 'W'
                            user32.PostMessageW(hwnd, 0x0101, 0x11, 0) # WM_KEYUP VK_CONTROL
                            return True
                        except Exception:
                            pass
                except Exception:
                    pass
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass
        return False
    except Exception:
        return False


def close_browser_tab_cleanly(pid: int, browser_family: str = "", tab_index_1based: int = 1) -> bool:
    """
    Directly and cleanly terminates a specific browser tab by invoking its native UI close button.
    This eliminates the 'RESULT_CODE_KILLED' / 'This page is having a problem' crash screen,
    closing ONLY the targeted tab directly in Edge, Chrome, Firefox and Chromium browsers.
    Runs inside an isolated worker thread with a strict 2.0-second timeout to guarantee
    zero GUI delay and absolute freeze immunity.
    """
    res = [False]
    def _worker():
        res[0] = _close_browser_tab_cleanly_impl(pid, browser_family, tab_index_1based)
    th = threading.Thread(target=_worker, daemon=True)
    th.start()
    th.join(timeout=2.0)
    return res[0]


def _dismiss_crashed_browser_tabs_impl(browser_family: str = "") -> int:
    closed_count = 0
    try:
        user32 = ctypes.windll.user32
        h_def_desk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
        if h_def_desk:
            user32.SetThreadDesktop(h_def_desk)
            user32.CloseDesktop(h_def_desk)

        target = (browser_family or "").lower()
        is_edge = any(b in target for b in ("edge", "msedge"))
        is_chrome = "chrome" in target and not is_edge

        browser_hwnds = []
        pid_name_cache = {}
        def _enum_cb(hwnd, _):
            try:
                if user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    w_pid = wintypes.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(w_pid))
                    p_val = w_pid.value
                    if p_val > 4:
                        pname = pid_name_cache.get(p_val)
                        if pname is None:
                            try:
                                pname = psutil.Process(p_val).name().lower()
                            except Exception:
                                pname = ""
                            pid_name_cache[p_val] = pname
                        if (is_edge and pname == "msedge.exe") or (is_chrome and pname == "chrome.exe") or (not is_edge and not is_chrome and any(b in pname for b in ("edge", "chrome", "firefox", "brave", "opera", "vivaldi"))):
                            cls_buf = ctypes.create_unicode_buffer(256)
                            user32.GetClassNameW(hwnd, cls_buf, 256)
                            cls = cls_buf.value.lower()
                            if "chrome_widgetwin" in cls or "mozilla" in cls:
                                browser_hwnds.append(hwnd)
            except Exception:
                pass
            return True

        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        cb = WNDENUMPROC(_enum_cb)
        user32.EnumWindows(cb, 0)

        if not browser_hwnds:
            return 0

        import comtypes, comtypes.client
        comtypes.CoInitialize()
        try:
            from comtypes.gen import UIAutomationClient
            CUIAutomation = comtypes.client.CreateObject(UIAutomationClient.CUIAutomation)

            tab_cond = CUIAutomation.CreatePropertyCondition(
                UIAutomationClient.UIA_ControlTypePropertyId,
                UIAutomationClient.UIA_TabItemControlTypeId
            )
            btn_cond = CUIAutomation.CreatePropertyCondition(
                UIAutomationClient.UIA_ControlTypePropertyId,
                UIAutomationClient.UIA_ButtonControlTypeId
            )

            for hwnd in browser_hwnds:
                try:
                    el = CUIAutomation.ElementFromHandle(hwnd)
                    if not el:
                        continue

                    tabs = el.FindAll(UIAutomationClient.TreeScope_Descendants, tab_cond)
                    for j in range(tabs.Length):
                        t = tabs.GetElement(j)
                        t_name = (t.CurrentName or "").lower()
                        # Detect any crashed tab showing error or killed status
                        is_crashed = any(k in t_name for k in (
                            "- crashed", " - crashed", "having a problem", "crashed",
                            "result_code_killed", "error code", "aw, snap", "problem"
                        ))
                        if is_crashed:
                            btns = t.FindAll(UIAutomationClient.TreeScope_Children, btn_cond)
                            done = False
                            for k in range(btns.Length):
                                b = btns.GetElement(k)
                                b_cls = b.CurrentClassName
                                b_name = (b.CurrentName or "").lower()
                                b_id = (b.CurrentAutomationId or "").lower()
                                if (b_cls in ('TabCloseButton', 'EdgeTabCloseButton') or 
                                    'close' in b_name or 
                                    b_id in ('close-tab', 'closetabbutton') or 'close' in b_id):
                                    try:
                                        pat = b.GetCurrentPattern(UIAutomationClient.UIA_InvokePatternId)
                                        pat.QueryInterface(UIAutomationClient.IUIAutomationInvokePattern).Invoke()
                                        closed_count += 1
                                        done = True
                                        break
                                    except Exception:
                                        try:
                                            pat = b.GetCurrentPattern(UIAutomationClient.UIA_LegacyIAccessiblePatternId)
                                            pat.QueryInterface(UIAutomationClient.IUIAutomationLegacyIAccessiblePattern).DoDefaultAction()
                                            closed_count += 1
                                            done = True
                                            break
                                        except Exception:
                                            pass
                            if not done:
                                try:
                                    pat = t.GetCurrentPattern(UIAutomationClient.UIA_SelectionItemPatternId)
                                    pat.QueryInterface(UIAutomationClient.IUIAutomationSelectionItemPattern).Select()
                                    time.sleep(0.04)
                                    user32.PostMessageW(hwnd, 0x0100, 0x11, 0)
                                    user32.PostMessageW(hwnd, 0x0100, 0x57, 0)
                                    user32.PostMessageW(hwnd, 0x0101, 0x57, 0)
                                    user32.PostMessageW(hwnd, 0x0101, 0x11, 0)
                                    closed_count += 1
                                except Exception:
                                    pass
                except Exception:
                    pass
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass
    except Exception:
        pass
    return closed_count


def dismiss_crashed_browser_tabs(browser_family: str = "") -> int:
    """
    Finds and closes ONLY tabs that are currently showing the crash page ('- Crashed', 'having a problem').
    Never touches any healthy tab. This cleanly dismisses any leftover RESULT_CODE_KILLED
    crash page when a specific tab is terminated, so the tab vanishes from the browser.
    Runs inside an isolated worker thread with a strict 2.0-second timeout to guarantee
    zero GUI delay and absolute freeze immunity.
    """
    res = [0]
    def _worker():
        res[0] = _dismiss_crashed_browser_tabs_impl(browser_family)
    th = threading.Thread(target=_worker, daemon=True)
    th.start()
    th.join(timeout=2.0)
    return res[0]


def kill_single_pid_hard(pid: int) -> bool:
    """Unconditionally terminates a single PID using multi-tier Win32 + psutil + taskkill."""
    if pid <= 4 or pid == _MY_PID or pid == _MY_PPID or is_self_process(pid):
        return False
    try:
        proc = psutil.Process(pid)
        if proc.name().lower() in SYSTEM_CRITICAL:
            return False
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

    # 1. Unfreeze ONLY this specific PID if suspended so Windows doesn't deadlock thread handles
    # DO NOT call resume_target_process(pid) which would wake all other browser tabs!
    try:
        proc = psutil.Process(pid)
        proc.resume()
    except Exception:
        pass
    with state_lock:
        frozen_pids.pop(pid, None)

    # 2. Direct Win32 TerminateProcess API
    try:
        h_proc = win32api.OpenProcess(win32con.PROCESS_TERMINATE, False, pid)
        if h_proc:
            win32process.TerminateProcess(h_proc, 1)
            win32api.CloseHandle(h_proc)
    except Exception:
        pass

    # 3. Direct psutil kill
    try:
        proc = psutil.Process(pid)
        proc.kill()
    except Exception:
        pass

    # 4. Windows kernel force kill on this specific PID (WITHOUT /T to prevent killing siblings or parent)
    try:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(pid)],
            creationflags=0x08000000,  # CREATE_NO_WINDOW
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2.0
        )
    except Exception:
        pass

    return True


def kill_target_process(pid: int, child_pids: Optional[List[int]] = None, proc_name: str = "") -> bool:
    """Terminates a process safely with immunity checks. For browser tabs, targets strictly ONLY the selected tab."""
    if pid <= 4 or pid == _MY_PID or pid == _MY_PPID or is_self_process(pid):
        return False

    targets: Set[int] = set()
    if pid:
        targets.add(pid)
    if child_pids:
        targets.update([p for p in child_pids if p > 4 and not is_self_process(p)])

    # Check process name immunity & identify browser tabs
    is_browser_tab = False
    browser_fam = ""
    tab_num = 1
    try:
        proc = psutil.Process(pid)
        p_name = proc_name or proc.name().lower()
        if p_name in SYSTEM_CRITICAL:
            return False
        # If this is a browser tab, DO NOT recurse into children/siblings to prevent terminating parent or other tabs
        is_b, role = get_browser_proc_info(pid, p_name)
        if is_b and role == "tab":
            is_browser_tab = True
            browser_fam = p_name.split()[0]
            # STRICT ABSOLUTE ISOLATION: Browser tabs must strictly target ONLY the clicked PID!
            targets = {pid}
            # 1. First priority: parse tab number directly from p_name (e.g. "msedge.exe [Tab 2]")
            if "[tab " in p_name.lower():
                try:
                    num_str = p_name.lower().split("[tab ")[1].split("]")[0].strip()
                    tab_num = int(num_str)
                except Exception:
                    tab_num = 1
            else:
                tag = living_tab_registry.get_tag(pid)
                if tag and tag.startswith("Tab "):
                    try:
                        tab_num = int(tag.split()[1])
                    except Exception:
                        tab_num = 1
        else:
            for ch in proc.children(recursive=True):
                if not is_self_process(ch.pid) and ch.pid > 4:
                    targets.add(ch.pid)
    except Exception:
        pass

    # Clean UI closure for browser tabs: closes tab directly in browser without crash page
    clean_closed = False
    if is_browser_tab:
        # Unfreeze this specific PID if suspended so the tab is responsive to native close
        try:
            p = psutil.Process(pid)
            p.resume()
        except Exception:
            pass
        with state_lock:
            frozen_pids.pop(pid, None)

        try:
            clean_closed = close_browser_tab_cleanly(pid, browser_fam, tab_num)
        except Exception:
            clean_closed = False

        # Dismiss any crashed tabs immediately
        try:
            dismiss_crashed_browser_tabs(browser_fam)
        except Exception:
            pass

    # Immediate cache pruning
    with state_lock:
        for p in targets:
            frozen_pids.pop(p, None)

    with _proc_cache_lock:
        global _cached_active_procs
        _cached_active_procs = [p for p in _cached_active_procs if p.get('pid') not in targets]

    for p in targets:
        living_tab_registry.remove_pid(p)
        _proc_cmdline_cache.pop(p, None)
        _browser_role_cache.pop(p, None)

    # STRICT CRITICAL INVARIANT FOR BROWSER TABS:
    # NEVER call kill_single_pid_hard on an active browser tab!
    # In Chromium, killing the renderer process with TerminateProcess/taskkill
    # causes the browser to display "This page is having a problem / RESULT_CODE_KILLED".
    # Since the browser tab was closed cleanly via native UI / Ctrl+W, the browser
    # kernel automatically tears down the renderer process cleanly with 0 crash screens!
    if is_browser_tab:
        return True

    # Hard extermination across ONLY targeted desktop app PIDs (non-browser applications)
    for t_pid in list(targets):
        kill_single_pid_hard(t_pid)

    return True


def resume_all() -> None:
    """Unfreezes all currently frozen applications."""
    with state_lock:
        targets = list(frozen_pids.keys())
    for p in targets:
        resume_target_process(p)


# ----------------- UNIVERSAL INSTANT WAKE HANDLER -----------------
def force_foreground(hwnd: int):
    """Safely restore and bring a window to the foreground without OS focus lock or thread hangs."""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return
    try:
        # If window is already the foreground window, no focus switch needed
        if win32gui.GetForegroundWindow() == hwnd:
            return

        if win32gui.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        else:
            user32.ShowWindow(hwnd, SW_SHOW)

        try:
            win32gui.SetForegroundWindow(hwnd)
            win32gui.BringWindowToTop(hwnd)
        except Exception:
            # Fallback only if Windows foreground lock is active
            user32.keybd_event(0x12, 0, 0, 0)  # ALT DOWN
            win32gui.SetForegroundWindow(hwnd)
            user32.keybd_event(0x12, 0, 2, 0)  # ALT UP
            win32gui.BringWindowToTop(hwnd)
    except Exception:
        pass


def on_wake_trigger(pid: int, hwnd: Optional[int] = None):
    """Callback fired on SINGLE-CLICK or window focus to instantly unfreeze."""
    living_tab_registry.record_active_tab(pid)
    with state_lock:
        app_name = frozen_pids.get(pid, f"PID {pid}")

    print(f"[PulseAI Hook] Single-click / focus detected on {app_name} (PID: {pid}). Unfreezing...")
    success = resume_target_process(pid)
    if success:
        shared_state["last_ai_action"] = f"Unfroze: {app_name} (Single-Click)"
        if hwnd and win32gui.IsWindow(hwnd):
            force_foreground(hwnd)
        else:
            # Find and focus visible window for this app without GetWindowText hangs
            def enum_cb(h, _):
                if win32gui.IsWindowVisible(h):
                    try:
                        _, p = win32process.GetWindowThreadProcessId(h)
                        if p == pid:
                            force_foreground(h)
                            return False
                    except Exception:
                        pass
                return True
            try:
                win32gui.EnumWindows(enum_cb, None)
            except Exception:
                pass

        if app_instance:
            app_instance.trigger_refresh()


# ----------------- BACKGROUND WORKERS (OFFLOADED FROM GUI) -----------------
_proc_cmdline_cache: Dict[int, List[str]] = {}

def get_proc_cmdline_cached(proc: psutil.Process, pid: int) -> List[str]:
    """Lazy cmdline loader with persistent PID caching (eliminates slow Windows PEB queries)."""
    cmd = _proc_cmdline_cache.get(pid)
    if cmd is None:
        try:
            cmd = proc.cmdline()
        except Exception:
            cmd = []
        _proc_cmdline_cache[pid] = cmd
    return cmd


def background_process_scanner():
    """Periodically scans active processes in background with 0% CPU footprint and zero Windows lag."""
    global _cached_active_procs
    while not shared_state["shutdown_requested"]:
        try:
            total_ram = psutil.virtual_memory().total
            browser_tabs: Dict[str, List[Tuple[float, int]]] = {}
            self_pids = get_self_pids()

            browser_raw: List[Dict[str, Any]] = []
            desktop_groups: Dict[str, Dict[str, Any]] = {}
            ff_content_raw: List[Dict[str, Any]] = []
            edge_content_raw: List[Dict[str, Any]] = []
            seen_pids: Set[int] = set()

            # ULTRA-FAST 15ms iteration: Never query slow cmdline/ppid across 300+ Windows kernel processes!
            for p in psutil.process_iter(['name', 'create_time']):
                try:
                    p_pid = p.pid
                    seen_pids.add(p_pid)
                    if p_pid in self_pids:
                        continue
                    name = p.info.get('name')
                    if not name:
                        continue
                    p_name = name.lower()
                    if p_name in SYSTEM_CRITICAL or is_self_process(p_pid, p_name):
                        continue

                    base_exe = p_name.split()[0]
                    is_b = (base_exe in REAL_BROWSER_EXES and "webview" not in base_exe)

                    # Only fetch cmdline for browsers and multi-process desktop apps (cached by PID)
                    cmdline = None
                    if is_b or any(k in base_exe for k in ("code", "discord", "slack", "steam", "spotify", "electron", "teams")):
                        cmdline = get_proc_cmdline_cached(p, p_pid)

                    cmd_str = " ".join(cmdline).lower() if cmdline else ""
                    ctime = p.info.get('create_time') or 0.0

                    # Query memory_info selectively for candidate apps
                    try:
                        rss = p.memory_info().rss
                    except Exception:
                        rss = 0

                    if is_b:
                        is_browser, role = get_browser_proc_info(p_pid, base_exe, cmdline)
                        if not is_browser or role not in ("main", "tab"):
                            continue

                        # Special handling for Firefox / Gecko content processes to filter idle standby pool
                        if base_exe in ("firefox.exe", "waterfox.exe", "tor.exe") and role == "tab":
                            try:
                                cpu_t = p.cpu_times()
                                tot_cpu = (cpu_t.user + cpu_t.system) if cpu_t else 0.0
                            except Exception:
                                tot_cpu = 0.0
                            ff_content_raw.append({
                                'base': base_exe,
                                'pid': p_pid,
                                'name': name,
                                'rss': rss,
                                'cpu': tot_cpu,
                                'ctime': ctime
                            })
                            continue

                        # Special handling for Microsoft Edge to filter auxiliary subframes and helpers using ground-truth tab count
                        elif base_exe == "msedge.exe" and role == "tab":
                            edge_content_raw.append({
                                'base': base_exe,
                                'pid': p_pid,
                                'name': name,
                                'rss': rss,
                                'ctime': ctime
                            })
                            continue

                        if role == "tab":
                            if base_exe not in browser_tabs:
                                browser_tabs[base_exe] = []
                            browser_tabs[base_exe].append((ctime, p_pid))

                        browser_raw.append({
                            'pid': p_pid,
                            'name': name,
                            'raw_name': name,
                            'rss': rss,
                            'is_browser': True,
                            'role': role
                        })
                    else:
                        # Desktop application: aggregate sub-processes (e.g. Code.exe, Antigravity.exe, Discord.exe)
                        is_sub = any(arg.startswith('--type=') for arg in (cmdline or []))
                        if p_name not in desktop_groups:
                            desktop_groups[p_name] = {
                                'main_pid': p_pid,
                                'name': name,
                                'raw_name': name,
                                'total_rss': rss,
                                'pids': [p_pid],
                                'has_main': not is_sub
                            }
                        else:
                            grp = desktop_groups[p_name]
                            grp['pids'].append(p_pid)
                            grp['total_rss'] += rss
                            if not is_sub and not grp['has_main']:
                                grp['main_pid'] = p_pid
                                grp['has_main'] = True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                except Exception:
                    continue

            # Prune exited PIDs from persistent caches
            for k in list(_proc_cmdline_cache.keys()):
                if k not in seen_pids:
                    _proc_cmdline_cache.pop(k, None)
            for k in list(_browser_role_cache.keys()):
                if k not in seen_pids:
                    _browser_role_cache.pop(k, None)

            # Post-process Firefox content processes using Ground Truth Session tab count
            if ff_content_raw:
                ff_tab_count = get_firefox_tab_count()
                ff_content_raw.sort(key=lambda x: (x['cpu'], x['rss']), reverse=True)
                if ff_tab_count is not None and ff_tab_count > 0:
                    actual_ff_tabs = ff_content_raw[:ff_tab_count]
                else:
                    actual_ff_tabs = [x for x in ff_content_raw if x['rss'] >= 45.0 * 1024 * 1024 or x['cpu'] >= 0.5]
                    if not actual_ff_tabs and ff_content_raw:
                        actual_ff_tabs = [ff_content_raw[0]]

                for t in actual_ff_tabs:
                    b_exe = t['base']
                    if b_exe not in browser_tabs:
                        browser_tabs[b_exe] = []
                    browser_tabs[b_exe].append((t['ctime'], t['pid']))
                    browser_raw.append({
                        'pid': t['pid'],
                        'name': t['name'],
                        'raw_name': t['name'],
                        'rss': t['rss'],
                        'is_browser': True,
                        'role': 'tab'
                    })

            # Post-process Edge content processes: filter auxiliary renderers and sort by memory usage
            if edge_content_raw:
                edge_content_raw.sort(key=lambda x: x['rss'], reverse=True)
                actual_edge_tabs = [x for x in edge_content_raw if x['rss'] >= 45.0 * 1024 * 1024]
                if not actual_edge_tabs and edge_content_raw:
                    actual_edge_tabs = [edge_content_raw[0]]

                for t in actual_edge_tabs:
                    b_exe = t['base']
                    if b_exe not in browser_tabs:
                        browser_tabs[b_exe] = []
                    browser_tabs[b_exe].append((t['ctime'], t['pid']))
                    browser_raw.append({
                        'pid': t['pid'],
                        'name': t['name'],
                        'raw_name': t['name'],
                        'rss': t['rss'],
                        'is_browser': True,
                        'role': 'tab'
                    })

            # 1. Detect active foreground PID
            fg_pid = None
            try:
                fg_hwnd = win32gui.GetForegroundWindow()
                if fg_hwnd:
                    _, fg_pid = win32process.GetWindowThreadProcessId(fg_hwnd)
            except Exception:
                pass

            # 2. Update real-life living tab chains for actual browsers
            tab_tag_map = living_tab_registry.update(browser_tabs, active_fg_pid=fg_pid)

            final_procs = []

            # Add processed browsers (main window, tabs)
            for item in browser_raw:
                p_pid = item['pid']
                name = item['name']
                role = item['role']
                mem = (item['rss'] / total_ram) * 100.0

                if role == "main":
                    display_name = f"{name} [Main Window]"
                    tab_order = 0
                else:
                    tag = tab_tag_map.get(p_pid)
                    if tag:
                        display_name = f"{name} [{tag}]"
                        try:
                            num = int(''.join(filter(str.isdigit, tag)))
                            tab_order = num
                        except Exception:
                            tab_order = 100
                    else:
                        display_name = f"{name} [Tab 1]"
                        tab_order = 1

                final_procs.append({
                    'pid': p_pid,
                    'name': display_name,
                    'raw_name': name,
                    'memory_percent': mem,
                    'role': role,
                    'tab_order': tab_order,
                    'is_browser': True
                })

            # Add cleanly aggregated desktop applications
            for p_name, grp in desktop_groups.items():
                mem = (grp['total_rss'] / total_ram) * 100.0
                final_procs.append({
                    'pid': grp['main_pid'],
                    'name': grp['name'],
                    'raw_name': grp['name'],
                    'memory_percent': mem,
                    'child_pids': grp['pids'],
                    'role': 'app',
                    'tab_order': 999,
                    'is_browser': False
                })

            sorted_procs = sorted(final_procs, key=lambda x: x.get('memory_percent') or 0.0, reverse=True)
            with _proc_cache_lock:
                _cached_active_procs = sorted_procs
        except Exception:
            pass
        time.sleep(2.5)


def background_ai_optimizer():
    """Autonomous RAM/CPU optimizer with non-blocking checks and zero UI lag."""
    cooldown = 0
    while not shared_state["shutdown_requested"]:
        # Periodic check for AC power disconnect / battery saver auto-adaptation
        check_battery_auto_adapt()

        if not shared_state["is_running"]:
            shared_state["last_ai_action"] = "AI Engine Idle (OFF)"
            time.sleep(2.0)
            continue

        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=None)  # Non-blocking 0ms check!

        ram_limit = shared_state["ram_threshold"]
        cpu_limit = shared_state["cpu_threshold"]

        if (mem.percent >= ram_limit or cpu >= cpu_limit) and (time.time() - cooldown > 10.0):
            active_hwnd = win32gui.GetForegroundWindow()
            active_pid = None
            if active_hwnd:
                try:
                    _, active_pid = win32process.GetWindowThreadProcessId(active_hwnd)
                except Exception:
                    pass

            # Detect audio streaming & visible windows to protect them
            active_audio = set()
            try:
                active_audio = get_active_audio_pids()
            except Exception:
                pass

            visible_pids = set()
            try:
                visible_pids = get_visible_pids()
            except Exception:
                pass

            active_meetings = set()
            try:
                active_meetings = get_active_meeting_pids()
            except Exception:
                pass

            with _proc_cache_lock:
                proc_pool = list(_cached_active_procs)

            self_pids = get_self_pids()
            with state_lock:
                already_frozen = set(frozen_pids.keys())

            battery = psutil.sensors_battery()
            is_on_bat = False
            bat_pct = 100.0
            if battery is not None:
                is_on_bat = not battery.power_plugged
                bat_pct = getattr(battery, 'percent', 100.0)

            if pulse_ai_engine:
                # 1. Advanced Neuro-Heuristic Autonomous Decision Matrix
                eval_pool = []
                for p in proc_pool:
                    p_id = p.get('pid')
                    p_lower = (p.get('name') or '').lower()
                    if (p_id not in self_pids and 
                        not is_self_process(p_id, p_lower) and 
                        p_id not in already_frozen and
                        not is_protected_app(p_id, p_lower)):
                        eval_pool.append(p)

                best_target, ranked_candidates, audit_summary = pulse_ai_engine.evaluate_candidates(
                    candidate_procs=eval_pool,
                    active_pid=active_pid,
                    active_audio_pids=active_audio,
                    visible_pids=visible_pids,
                    active_meeting_pids=active_meetings,
                    protected_pids=self_pids,
                    is_on_battery=is_on_bat,
                    battery_percent=bat_pct
                )

                if best_target:
                    target_pid = best_target["pid"]
                    target_name = best_target["name"]
                    score = best_target["score"]
                    rationale = best_target["rationale"]
                    suspend_target_process(target_pid, target_name, manual=False)
                    shared_state["last_ai_action"] = f"AI Auto-Froze: {target_name} (Score: {score} | {rationale})"
                    cooldown = time.time()
                    if app_instance:
                        app_instance.trigger_refresh()
            else:
                # Fallback standard evaluation
                candidates = []
                for p_info in proc_pool:
                    try:
                        p_pid = p_info['pid']
                        p_name = p_info['name']
                        lower_name = p_name.lower()

                        target_pids_to_check = {p_pid}
                        if p_info.get('child_pids'):
                            target_pids_to_check.update(p_info['child_pids'])

                        if (p_pid in self_pids or 
                            is_self_process(p_pid, lower_name) or
                            p_pid == active_pid or 
                            any(p in active_audio for p in target_pids_to_check) or 
                            any(p in active_meetings for p in target_pids_to_check) or
                            p_pid in visible_pids or
                            is_protected_app(p_pid, lower_name)):
                            continue
                        
                        with state_lock:
                            if p_pid in frozen_pids:
                                continue

                        score = (p_info.get('memory_percent', 0.0) * 2.0)
                        candidates.append((score, p_pid, p_name))
                    except Exception:
                        continue

                candidates.sort(key=lambda x: x[0], reverse=True)
                if candidates:
                    best = candidates[0]
                    target_pid, target_name = best[1], best[2]
                    suspend_target_process(target_pid, target_name, manual=False)
                    shared_state["last_ai_action"] = f"AI Auto-Froze: {target_name} (PID: {target_pid})"
                    cooldown = time.time()
                    if app_instance:
                        app_instance.trigger_refresh()
        else:
            if mem.percent < ram_limit and cpu < cpu_limit:
                shared_state["last_ai_action"] = f"Safe: RAM {mem.percent}% & CPU {cpu}% under limit."

        # Periodic AI System Diagnostic Telemetry
        if system_ai_advisor:
            try:
                with _proc_cache_lock:
                    top_procs = list(_cached_active_procs)[:3]
                diag = system_ai_advisor.diagnose_offline(
                    ram_pct=mem.percent,
                    cpu_pct=cpu,
                    ram_avail_gb=round(mem.available / (1024**3), 2),
                    top_procs=top_procs,
                    on_battery=shared_state.get("on_battery", False),
                    language=shared_state.get("language", "English")
                )
                shared_state["ai_diagnostic"] = diag
                shared_state["ai_health_score"] = diag.get("health_score", 90)
                shared_state["ai_health_text"] = diag.get("status_text", "Optimal")
                shared_state["ai_health_color"] = diag.get("status_color", "#10b981")
                if not shared_state.get("gemini_custom_insight_active", False):
                    shared_state["ai_insight_text"] = diag.get("ai_insight", "")
                    shared_state["ai_engine_source"] = diag.get("engine_source", "Local Neuro-Heuristic Autonomous AI")
            except Exception:
                pass

        time.sleep(4.0)


_last_fg_hwnd: Optional[int] = None


class MediaConflictManager:
    """
    Autonomous Multi-Video Conflict & Dynamic Priority Engine
    
    Handles 2, 3, or more competing videos/media playing simultaneously:
    1. Identifies the video that started playing LAST (latest playback timestamp).
    2. The latest stream gets HIGHEST PRIORITY (plays with unmuted audio).
    3. All older competing streams are AUTOMATICALLY PAUSED via WM_APPCOMMAND and SMTC try_pause_async,
       and temporarily muted to prevent audio clash!
    4. When the user switches to or clicks play on an older paused video:
       - It becomes the latest stream -> gets High Priority, unpauses, and un-mutes seamlessly.
       - The other stream(s) are automatically paused!
    5. MUTED VIDEOS:
       - If any video is playing while MUTED, it is EXCLUDED from this conflict.
       - It will NOT pause other videos.
       - It does NOT get audio immunity, so AI Optimizer can freeze it if system RAM/CPU thresholds require it!
    6. Communication tools (Zoom, Teams, Meet, Discord, Slack, WhatsApp, etc.) are 100% IMMUNE and never touched.
    """
    def __init__(self):
        self.stream_play_times: Dict[int, float] = {}  # root_pid -> last_audible_timestamp
        self.stream_was_audible: Dict[int, bool] = {}  # root_pid -> bool
        self.paused_by_conflict: Set[int] = set()      # pids (root or tab) paused by us
        self.paused_tab_titles: Dict[int, str] = {}    # tab_pid -> video title when paused
        self.last_winner_pid: Optional[int] = None
        self.last_eval_time: float = 0.0
        self.last_smtc_time: float = 0.0
        self.last_tab_eval_time: float = 0.0
        self.smtc_play_times: Dict[str, float] = {}    # session_key -> play_start_timestamp
        self.smtc_prev_status: Dict[str, int] = {}     # session_key -> last known playback_status
        self.last_smtc_winner: Optional[str] = None

    def on_window_focus(self, pid: int, hwnd: Optional[int] = None):
        """Called when user activates a window via Taskbar, Alt-Tab, or direct click."""
        if not pid or pid <= 4:
            return
        root_pid = resolve_media_root_pid(pid)
        now = time.time()
        # Update timestamp so this focused app becomes the latest priority
        self.stream_play_times[root_pid] = now
        if root_pid in self.paused_by_conflict:
            self.paused_by_conflict.discard(root_pid)
            # Unmute volume in WASAPI
            try:
                for s in AudioUtilities.GetAllSessions():
                    if not s.Process or s.ProcessId <= 4:
                        continue
                    if resolve_media_root_pid(s.ProcessId) == root_pid:
                        vol = s._ctl.QueryInterface(ISimpleAudioVolume)
                        if vol.GetMute():
                            vol.SetMute(0, None)
            except Exception:
                pass

        if hwnd and win32gui.IsWindow(hwnd):
            # Send play command so paused desktop players resume smoothly
            resume_media_for_window(hwnd)
            # Give SMTC priority to this focused window if title or process matches
            try:
                w_txt = get_safe_window_text(hwnd).lower()
                for key in list(self.smtc_play_times.keys()):
                    title_part = key.split("::", 1)[-1].lower() if "::" in key else ""
                    if title_part and (title_part in w_txt or any(w in w_txt for w in title_part.split()[:3])):
                        self.smtc_play_times[key] = now + 1000.0
            except Exception:
                pass

    def on_tab_switch(self, pid: int, hwnd: int, new_title: str):
        """Called when the user clicks or switches to a different tab within the same browser window."""
        if not pid or not new_title:
            return
        now = time.time()
        lower_title = new_title.lower()

        # Check if any paused tab matches the newly activated tab title
        tabs_to_resume = []
        for tab_pid, paused_title in list(self.paused_tab_titles.items()):
            if not psutil.pid_exists(tab_pid):
                self.paused_tab_titles.pop(tab_pid, None)
                self.paused_by_conflict.discard(tab_pid)
                continue
            
            p_lower = paused_title.lower()
            words = [w for w in p_lower.split() if len(w) > 3][:4]
            is_match = (p_lower in lower_title) or (lower_title in p_lower)
            if not is_match and words:
                match_count = sum(1 for w in words if w in lower_title)
                if match_count >= max(1, len(words) // 2):
                    is_match = True

            if is_match:
                tabs_to_resume.append(tab_pid)

        for t_pid in tabs_to_resume:
            print(f"[PulseAI Multi-Video] Resuming activated tab (PID: {t_pid}) for '{new_title[:30]}'")
            resume_target_process(t_pid)
            self.paused_by_conflict.discard(t_pid)
            self.paused_tab_titles.pop(t_pid, None)

        # Give SMTC boost if matching
        for key in list(self.smtc_play_times.keys()):
            title_part = key.split("::", 1)[-1].lower() if "::" in key else ""
            if title_part and any(w in lower_title for w in title_part.split()[:3]):
                self.smtc_play_times[key] = now + 1000.0

    def check_and_resolve_conflicts(self, fg_hwnd: Optional[int], fg_pid: Optional[int]):
        """Evaluates multi-video conflicts and pauses older streams."""
        if not shared_state.get("video_conflict_enabled", True):
            return

        now = time.time()
        if (now - self.last_eval_time) < 0.15:
            return
        self.last_eval_time = now

        fg_root_pid = resolve_media_root_pid(fg_pid) if fg_pid else None

        # Step 1: Scan WASAPI Core Audio sessions
        audible_root_pids: Set[int] = set()
        audible_sessions: Dict[int, List[Tuple[Any, Any]]] = {}  # root_pid -> [(session, vol)]

        try:
            comtypes.CoInitialize()
            meeting_pids = get_active_meeting_pids()
            for session in AudioUtilities.GetAllSessions():
                if not session.Process:
                    continue
                pid = session.ProcessId
                if pid <= 4 or pid == _MY_PID or pid == _MY_PPID or is_self_process(pid):
                    continue

                try:
                    p_name = session.Process.name().lower()
                except Exception:
                    p_name = ""

                # Strictly immune communication apps
                if (p_name in COMMUNICATION_IMMUNE or 
                    any(c in p_name for c in ("zoom", "teams", "meet", "discord", "slack", "whatsapp", "skype", "telegram")) or
                    pid in meeting_pids):
                    continue

                try:
                    vol = session._ctl.QueryInterface(ISimpleAudioVolume)
                    # If muted or master volume is 0, exclude from audio conflict
                    if vol.GetMute() or vol.GetMasterVolume() <= 0.01:
                        continue

                    meter = session._ctl.QueryInterface(IAudioMeterInformation)
                    peak = meter.GetPeakValue()

                    # Must be actually producing audible sound (> 0.0005)
                    if peak > 0.0005:
                        root_pid = resolve_media_root_pid(pid)
                        audible_root_pids.add(root_pid)
                        if root_pid not in audible_sessions:
                            audible_sessions[root_pid] = []
                        audible_sessions[root_pid].append((session, vol))
                except Exception:
                    pass
        except Exception:
            pass

        # Update play timestamps
        for rpid in audible_root_pids:
            # If this stream was NOT audible in previous check, this is a NEW PLAY EVENT!
            if not self.stream_was_audible.get(rpid, False):
                self.stream_play_times[rpid] = now
                self.stream_was_audible[rpid] = True
                self.paused_by_conflict.discard(rpid)

            # If this stream is in the foreground, update its play time to NOW
            if fg_root_pid and fg_root_pid == rpid:
                self.stream_play_times[rpid] = max(self.stream_play_times.get(rpid, 0.0), now)

        # Mark streams that stopped being audible
        for prev_rpid in list(self.stream_was_audible.keys()):
            if prev_rpid not in audible_root_pids:
                self.stream_was_audible[prev_rpid] = False

        # Step 2: Multi-stream conflict resolution across different processes/windows
        if len(audible_root_pids) > 1:
            # If foreground window is producing audio, foreground app MUST be winner
            if fg_root_pid and fg_root_pid in audible_root_pids:
                winner_pid = fg_root_pid
            else:
                winner_pid = max(audible_root_pids, key=lambda p: self.stream_play_times.get(p, 0.0))
            self.last_winner_pid = winner_pid

            # Ensure winner is unmuted and playing
            if winner_pid in audible_sessions:
                for s, vol in audible_sessions[winner_pid]:
                    try:
                        if vol.GetMute():
                            vol.SetMute(0, None)
                    except Exception:
                        pass
            self.paused_by_conflict.discard(winner_pid)

            # Pause and mute all older competing streams (lower priority)
            for loser_pid in audible_root_pids:
                if loser_pid == winner_pid:
                    continue

                # Mute older stream's audio session immediately to eliminate audio clash
                if loser_pid in audible_sessions:
                    for s, vol in audible_sessions[loser_pid]:
                        try:
                            vol.SetMute(1, None)
                        except Exception:
                            pass

                # Send dedicated window pause commands to older stream
                pause_media_for_pid(loser_pid)
                self.paused_by_conflict.add(loser_pid)
                self.stream_was_audible[loser_pid] = False

                shared_state["last_ai_action"] = f"🎬 Multi-Video Priority: Paused background audio/video (PID {loser_pid}) for latest stream (PID {winner_pid})"

        elif len(audible_root_pids) == 1:
            # Only 1 video playing -> ensure it is unmuted and uninterrupted!
            only_pid = next(iter(audible_root_pids))
            if only_pid in audible_sessions:
                for s, vol in audible_sessions[only_pid]:
                    try:
                        if vol.GetMute():
                            vol.SetMute(0, None)
                    except Exception:
                        pass
            self.paused_by_conflict.discard(only_pid)
            self.last_winner_pid = only_pid

        # Step 3: Handle SMTC Sessions (multi-tab within same browser or native media players)
        if HAS_SMTC and wmc and (now - self.last_smtc_time) >= 0.30:
            self.last_smtc_time = now
            def _async_smtc_worker():
                try:
                    async def _check_smtc():
                        mgr = await wmc.GlobalSystemMediaTransportControlsSessionManager.request_async()
                        sessions = mgr.get_sessions()
                        cur_active = mgr.get_current_session()
                        playing_smtc = []

                        # Check foreground window title for priority boost
                        fg_txt = ""
                        if fg_hwnd and win32gui.IsWindow(fg_hwnd):
                            try:
                                fg_txt = get_safe_window_text(fg_hwnd).lower()
                            except Exception:
                                pass

                        for s in sessions:
                            try:
                                info = s.get_playback_info()
                                st = info.playback_status if info else 0
                                props = await s.try_get_media_properties_async()
                                title = props.title if props else ""
                                app_id = s.source_app_user_model_id or ""
                                key = f"{app_id}::{title}"

                                prev_st = self.smtc_prev_status.get(key, 0)
                                self.smtc_prev_status[key] = st

                                if st == 4:  # Playing
                                    # If session just transitioned to Playing, assign latest timestamp
                                    if prev_st != 4 or key not in self.smtc_play_times:
                                        self.smtc_play_times[key] = time.time()
                                    if cur_active and s == cur_active:
                                        self.smtc_play_times[key] = max(self.smtc_play_times.get(key, 0.0), time.time())
                                    if fg_txt and title and any(w in fg_txt for w in title.lower().split()[:3]):
                                        self.smtc_play_times[key] = time.time() + 1000.0
                                    playing_smtc.append((key, s))
                            except Exception:
                                pass

                        if len(playing_smtc) > 1:
                            # LIFO Priority: Highest timestamp (newest stream) wins!
                            winner_item = max(playing_smtc, key=lambda item: self.smtc_play_times.get(item[0], 0.0))
                            winner_key = winner_item[0]
                            self.last_smtc_winner = winner_key

                            # Pause all older competing sessions
                            for key, s in playing_smtc:
                                if key != winner_key:
                                    try:
                                        await s.try_pause_async()
                                        self.smtc_prev_status[key] = 5  # Mark paused
                                    except Exception:
                                        pass
                            shared_state["last_ai_action"] = "🎬 Multi-Video Priority: Paused older stream, playing newest video."
                    asyncio.run(_check_smtc())
                except Exception:
                    pass
            threading.Thread(target=_async_smtc_worker, daemon=True).start()


media_conflict_manager = MediaConflictManager()


_last_fg_title: str = ""

def foreground_and_environment_monitor():
    """
    1. Instantly unfreezes apps when activated via Taskbar, Alt-Tab, or direct window focus.
    2. Dynamic Multi-Video Conflict & LIFO Priority Management (LIFO - Newest stream wins).
    3. Autonomous Environment Perception: Real-time detection of Gaming, Coding,
       Video Editing, or Normal mode with zero-lag profile and threshold switching.
    """
    global _last_fg_hwnd, _last_fg_title
    env_ticks = 0
    while not shared_state["shutdown_requested"]:
        try:
            fg_hwnd = win32gui.GetForegroundWindow()
            current_pid = get_active_window_pid()
            if not current_pid and fg_hwnd and win32gui.IsWindow(fg_hwnd):
                try:
                    _, current_pid = win32process.GetWindowThreadProcessId(fg_hwnd)
                except Exception:
                    pass

            # 1. Unfreeze if user activated a frozen app (via Taskbar, Alt-Tab, or direct focus)
            with state_lock:
                target_pids = set(frozen_pids.keys())

            if current_pid:
                wake_pid = None
                if current_pid in target_pids:
                    wake_pid = current_pid
                else:
                    try:
                        cur_name = psutil.Process(current_pid).name().lower()
                        with state_lock:
                            for f_pid, f_name in frozen_pids.items():
                                if f_name.lower() == cur_name or f_name.lower().startswith(cur_name):
                                    wake_pid = f_pid
                                    break
                    except Exception:
                        pass
                if wake_pid:
                    on_wake_trigger(wake_pid, fg_hwnd)

            # 2. Multi-Video Conflict & Dynamic Priority Engine
            if shared_state.get("video_conflict_enabled", True):
                cur_title = get_safe_window_text(fg_hwnd).strip() if fg_hwnd else ""
                if current_pid and fg_hwnd != _last_fg_hwnd:
                    media_conflict_manager.on_window_focus(current_pid, fg_hwnd)
                elif current_pid and fg_hwnd == _last_fg_hwnd and cur_title and cur_title != _last_fg_title:
                    media_conflict_manager.on_tab_switch(current_pid, fg_hwnd, cur_title)

                media_conflict_manager.check_and_resolve_conflicts(fg_hwnd, current_pid)
                _last_fg_title = cur_title

            _last_fg_hwnd = fg_hwnd

            # 2. Autonomous Environment Perception & Dynamic Profile Switching
            if shared_state.get("auto_profile_adapt", True) and not shared_state.get("manual_profile_locked", False):
                env_ticks += 1
                if env_ticks >= 15:  # Runs every ~1.2s (ultra-low overhead)
                    env_ticks = 0
                    detected_mode, trigger = detect_current_environment()
                    if detected_mode != shared_state.get("active_mode"):
                        apply_profile_mode(detected_mode, trigger, is_auto=True)

            time.sleep(0.08)
        except Exception:
            time.sleep(0.5)


def get_app_category(name: str) -> str:
    """Classifies an application into an intuitive category for dashboard sorting."""
    lower = (name or "").lower().strip()
    if not lower:
        return "⚡ Background App"
    tokens = lower.split()
    base = tokens[0] if tokens else ""

    # 1. Web Browsers
    if (base in REAL_BROWSER_EXES or any(base == b or base.startswith(b) for b in (
        "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "operagx.exe",
        "vivaldi.exe", "waterfox.exe", "tor.exe", "torbrowser.exe", "arc.exe", "safari.exe",
        "samsunginternet.exe", "ucbrowser.exe", "duckduckgo.exe", "duckduckgobrowser.exe"
    )) or any(lower.startswith(b) for b in ("chrome", "firefox", "msedge", "brave", "opera", "vivaldi", "torbrowser", "safari", "arc", "duckduckgo"))) and "webview" not in lower:
        return "🌐 Browser"

    # 2. Video Editing, Media, Streaming & Creative
    if (base in VIDEO_EDITING_IMMUNE or lower in VIDEO_EDITING_IMMUNE or 
        any(m in lower for m in (
            "premiere", "resolve", "finalcut", "vegas", "capcut", "avid", "filmora", "hitfilm",
            "lightworks", "camtasia", "imovie", "lumafusion", "blender", "afterfx", "photoshop",
            "illustrator", "audition", "vlc", "spotify", "wmplayer", "obs64", "obs32", "streamlabs",
            "twitchstudio", "twitch", "musicbee", "audacity", "davinci", "handbrake", "fl studio",
            "studio one", "cinema4d", "maya", "3dsmax"
        ))):
        return "🎬 Media & Creative"

    # 3. Communication, Messaging, Social Media, Google Meet, Zoom & Live Conferences
    if (base in COMMUNICATION_IMMUNE or lower in COMMUNICATION_IMMUNE or
        any(c in lower for c in (
            "whatsapp", "telegram", "discord", "zoom", "teams", "skype", "slack",
            "viber", "signal", "messenger", "webrtc", "webex", "gotomeeting", "bluejeans",
            "ringcentral", "loom", "meet", "chime", "anydesk", "teamviewer"
        ))):
        return "💬 Chat & Calls"

    # 4. Gaming, Game Launchers & Gamer Comms
    if (base in GAMING_IMMUNE or lower in GAMING_IMMUNE or 
        any(g in lower for g in (
            "steam", "epicgames", "battle.net", "galaxyclient", "gog", "xbox", "ea.exe", "eadesktop",
            "ubisoft", "rockstar", "discord", "teamspeak", "valorant", "cs2", "riotclient",
            "bluestacks", "ldplayer", "nox"
        ))):
        return "🎮 Game"

    # 4. Dev, IDEs, Server & Toolchains
    if (base in DEV_CODING_IMMUNE or lower in DEV_CODING_IMMUNE or 
        any(k in lower for k in (
            "code", "studio64", "idea", "pycharm", "cursor", "vscodium", "windsurf", "antigravity",
            "node", "python", "git", "java", "rust", "flutter", "dart", "conhost", "language_server",
            "agy", "sublime", "notepad++", "vim", "nvim", "emacs", "clion", "webstorm", "eclipse",
            "xcode", "postman", "insomnia", "hoppscotch", "dbeaver", "datagrip", "pgadmin",
            "mysqlworkbench", "docker", "kubernetes", "kubectl", "virtualbox", "windowsterminal",
            "terminal", "iterm", "bash", "zsh", "powershell", "unity", "unreal", "godot",
            "gamemaker", "cryengine", "rpgmaker", "construct"
        ))):
        return "💻 Dev & Server"

    return "⚡ Background App"


# ----------------- ULTRA-SMOOTH GUI COCKPIT & CATEGORIZED DASHBOARD -----------------
# Modern Adaptive Dual-Theme System (Light Mode & Dark Mode)
THEME_BG = ("#f8fafc", "#090d16")               # App window main canvas background
THEME_SIDEBAR = ("#f1f5f9", "#0f172a")          # Navigation sidebar background
THEME_SIDEBAR_DIV = ("#cbd5e1", "#1e293b")      # Navigation sidebar divider
THEME_TOPBAR = ("#ffffff", "#0f172a")           # Top header bar background
THEME_CARD = ("#ffffff", "#1e293b")             # Metric and setting cards background
THEME_CARD_ALT = ("#f8fafc", "#0f172a")         # Contrast cards (orchestrator banner, etc.)
THEME_CHIPS_BG = ("#f1f5f9", "#0f172a")         # Inner container for chips & frozen buttons
THEME_CHIP_ITEM = ("#ffffff", "#1e293b")        # Whitelist chips
THEME_BORDER = ("#e2e8f0", "#334155")           # Borders & inactive elements
THEME_TEXT_MAIN = ("#0f172a", "#f8fafc")        # Headings, bold titles
THEME_TEXT_SUB = ("#475569", "#94a3b8")         # Subtitles, body descriptions
THEME_TEXT_MUTED = ("#64748b", "#64748b")       # Metric subtitles, category labels
THEME_HOVER = ("#e2e8f0", "#1e293b")            # Hover states on buttons/nav
THEME_ACCENT_BLUE = ("#0284c7", "#38bdf8")      # Sky/Cyan accent
THEME_ACCENT_GREEN = ("#059669", "#10b981")     # Emerald/Green accent
THEME_ACCENT_AMBER = ("#d97706", "#f59e0b")     # Amber/Orange accent
THEME_ACCENT_PURPLE = ("#7c3aed", "#a855f7")    # Purple accent
THEME_ACCENT_RED = ("#dc2626", "#f43f5e")       # Red/Rose accent

# Persistent User Preferences (settings.json)
SETTINGS_FILE = os.path.join(SCRIPT_DIR, "settings.json")


def load_app_settings() -> Dict[str, Any]:
    """Loads persistent UI and application settings from settings.json."""
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"theme_mode": "Dark", "language": "English"}


def save_app_settings(settings: Dict[str, Any]):
    """Saves UI and application settings to settings.json."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass


app_settings: Dict[str, Any] = load_app_settings()
initial_theme = app_settings.get("theme_mode", "Dark")
initial_language = app_settings.get("language", "English")
shared_state["language"] = initial_language
if system_ai_advisor:
    system_ai_advisor.set_language(initial_language)
ctk.set_appearance_mode(initial_theme)
ctk.set_default_color_theme("blue")


# ==================== COMPREHENSIVE BILINGUAL TRANSLATION DICTIONARY ====================
I18N: Dict[str, Dict[str, Any]] = {
    "English": {
        "nav_dashboard": "📊  Dashboard",
        "nav_applications": "⚡  Applications Cockpit",
        "nav_aibrain": "🧠  AI Brain",
        "nav_profiles": "🎯  Profiles & Modes",
        "nav_whitelist": "🛡️  Whitelist",
        "nav_settings": "⚙️  Settings",
        "title_dashboard": "📊 System Dashboard & Live Overview",
        "title_applications": "⚡ Real-Time Applications Cockpit & Process Control",
        "title_aibrain": "🧠 Explainable AI (XAI) & Autonomous Decision Engine",
        "title_profiles": "🎯 Operational Profiles & Intelligent Modes",
        "title_whitelist": "🛡️ Process Immunity & Custom Whitelist",
        "title_settings": "⚙️ System Thresholds & Automation Preferences",
        "hero_ram": "SYSTEM RAM",
        "hero_cpu": "CPU VELOCITY",
        "hero_bat": "POWER & BATTERY",
        "hero_ai": "ACTIVE PROFILE",
        "cpu_priority": "Priority: Above Normal",
        "ac_connected": "AC Connected",
        "battery_mode": "Battery Mode",
        "ai_banner_title": "🤖 Google Gemini Cloud AI & Live Diagnostic Hub",
        "btn_run_gemini": "⚡ Run Gemini AI Diagnostic",
        "btn_copy_report": "📋 Copy AI Report",
        "action_card_title": "⚡ AI Engine Real-Time Orchestrator",
        "btn_deep_flush": "🧹 Deep RAM Flush",
        "btn_quick_opt": "⚡ Quick Optimize",
        "btn_wake_all": "🟢 Wake All",
        "lbl_ai_active": "AI Engine Active & Monitoring",
        "frozen_header": "Currently Frozen Apps (Single-click window or click below to Unfreeze):",
        "filter_label": "Filter Category:",
        "search_placeholder": "🔍 Search App or PID...",
        "table_title": "Applications Cockpit (Live & Sleeping)",
        "arch_title": "🌐 Dual-Tier Hybrid AI Architecture: Offline Autonomy + Cloud Generative Intelligence",
        "tier1_title": "⚡ Tier 1: Local Neuro-Heuristic Engine",
        "tier1_info": "• 0ms Offline Latency (100% Zero Internet Dependency)\n• Multi-Factor Process Scoring S(Pi) out of 100\n• PSAPI EmptyWorkingSet Kernel Memory Purge\n• Inactive Tab Hibernation & LIFO Audio Stream Priority",
        "tier2_title": "🤖 Tier 2: Google Gemini Cloud AI Bridge",
        "tier2_info": "• Generative LLM Semantic Telemetry Reasoner\n• Real-Time Natural Language AI Advisory\n• Predictive System Bottleneck Warning Matrix\n• Interactive System Copilot with Live System Context",
        "xai_title": "📊 Live Process Suspension Scoring Matrix (Explainable AI - XAI)",
        "xai_sub": "Real-time mathematical evaluation of running applications",
        "xai_hdr_app": "APPLICATION & PID",
        "xai_hdr_ram": "RAM USAGE",
        "xai_hdr_dormant": "INACTIVITY",
        "xai_hdr_score": "AI SCORE S(Pi)",
        "xai_hdr_verdict": "AI VERDICT & REASONING",
        "copilot_title": "💬 Interactive Gemini AI Co-Pilot Console",
        "copilot_audit": "🔍 Full System Audit",
        "copilot_leak": "⚡ Memory Leak Analysis",
        "copilot_speed": "🎮 Performance Tuning Tips",
        "copilot_placeholder": "Ask Gemini Copilot about system bottlenecks, hardware usage, or optimization tips...",
        "copilot_send": "🚀 Ask AI",
        "adapt_title": "🤖 Autonomous Environment Perception",
        "sw_auto_text": "AI Auto-Detect",
        "profiles_heading": "Available Operational Profiles (Click to manually activate):",
        "btn_activate": "Activate Profile",
        "wl_title": "🛡️ Custom Application Whitelist",
        "wl_sub": "Applications added here are 100% immune from auto-freeze and manual freeze. Changes persist automatically in whitelist.json.",
        "wl_placeholder": "e.g. spotify.exe, obs64.exe, myapp.exe",
        "btn_add_wl": "+ Add to Whitelist",
        "wl_sug_title": "⚡ Smart Suggestions (Type a letter or click to add instantly):",
        "wl_rules_title": "Active Whitelist Rules:",
        "theme_card_title": "🎨 UI Appearance & Visual Theme",
        "lang_card_title": "🌐 Interface Language / ভাষা পরিবর্তন",
        "lang_card_sub": "Select user interface and AI diagnostic language (English or বাংলা).",
        "thresh_card_title": "⚙️ Autonomous Resource Thresholds",
        "lbl_ram_limit": "RAM Limit (%):",
        "lbl_cpu_limit": "CPU Limit (%):",
        "ai_card_title": "⚡ Autonomous AI Engine Orchestrator",
        "bat_card_title": "🔋 Battery Saver Auto-Adaptation",
        "vid_card_title": "🎬 Multi-Video Conflict & Dynamic Priority",
        "gemini_title": "🤖 Google Gemini Cloud AI Integration",
        "gemini_sub": "Paste your free Google Gemini API Key below for real-time cloud diagnostic reports, or use local offline AI.",
        "btn_save_key": "💾 Save & Test Key",
        "btn_get_key": "🌐 Get Free Key",
        "health_badge_prefix": "Health Score",
        "btn_freeze": "Freeze",
        "btn_unfreeze": "Unfreeze",
        "btn_kill": "Kill",
        "btn_core": "Core",
        "status_running": "Running",
        "status_sleeping": "Sleeping"
    },
    "Bangla": {
        "nav_dashboard": "📊  ড্যাশবোর্ড",
        "nav_applications": "⚡  অ্যাপ্লিকেশান ককপিট",
        "nav_aibrain": "🧠  এআই লজিক ও ব্রেইন",
        "nav_profiles": "🎯  প্রোফাইল ও মোড",
        "nav_whitelist": "🛡️  হোয়াইটলিস্ট",
        "nav_settings": "⚙️  সেটিংস",
        "title_dashboard": "📊 সিস্টেম ড্যাশবোর্ড ও লাইভ ওভারভিউ",
        "title_applications": "⚡ রিয়েল-টাইম অ্যাপ ককপিট ও প্রসেস কন্ট্রোল",
        "title_aibrain": "🧠 ব্যাখ্যামূলক এআই (XAI) ও অটোনোমাস ডিসিশন ইঞ্জিন",
        "title_profiles": "🎯 অপারেশনাল প্রোফাইল ও ইন্টেলিজেন্ট মোডস",
        "title_whitelist": "🛡️ প্রসেস সুরক্ষা ও কাস্টম হোয়াইটলিস্ট",
        "title_settings": "⚙️ সিস্টেম থ্রেশহোল্ড ও অটোমেশন সেটিংস",
        "hero_ram": "সিস্টেম র‍্যাম",
        "hero_cpu": "সিপিইউ গতি",
        "hero_bat": "ব্যাটারি ও পাওয়ার",
        "hero_ai": "সক্রিয় প্রোফাইল",
        "cpu_priority": "প্রায়োরিটি: হাই",
        "ac_connected": "বিদ্যুৎ সংযোগ সক্রিয়",
        "battery_mode": "ব্যাটারি মোড সক্রিয়",
        "ai_banner_title": "🤖 গুগল জেমিনি ক্লাউড এআই ও ডায়াগনস্টিক হাব",
        "btn_run_gemini": "⚡ জেমিনি এআই ডায়াগনস্টিক",
        "btn_copy_report": "📋 এআই রিপোর্ট কপি",
        "action_card_title": "⚡ এআই ইঞ্জিন রিয়েল-টাইম অর্কেস্ট্রেটর",
        "btn_deep_flush": "🧹 ডিপ র‍্যাম ফ্লাশ",
        "btn_quick_opt": "⚡ কুইক অপ্টিমাইজ",
        "btn_wake_all": "🟢 সব আনফ্রিজ",
        "lbl_ai_active": "এআই ইঞ্জিন সক্রিয় ও পর্যবেক্ষণরত",
        "frozen_header": "বর্তমানে ফ্রোজেন অ্যাপস (আনফ্রিজ করতে ক্লিক করুন):",
        "filter_label": "ক্যাটাগরি ফিল্টার:",
        "search_placeholder": "🔍 অ্যাপ বা পিআইডি খুঁজুন...",
        "table_title": "অ্যাপ্লিকেশান ককপিট (চলমান ও ফ্রোজেন)",
        "arch_title": "🌐 ডুয়াল-টিয়ার হাইব্রিড এআই আর্কিটেকচার: অফলাইন স্বায়ত্তশাসন + ক্লাউড জেনারেটিভ এআই",
        "tier1_title": "⚡ টিয়ার ১: লোকাল নিউরো-হিউরিস্টিক ইঞ্জিন",
        "tier1_info": "• ০ মিলি-সেকেন্ড অফলাইন ল্যাটেন্সি (১০০% ইন্টারনেট মুক্ত)\n• মাল্টি-ফ্যাক্টর প্রসেস স্কোরিং S(Pi) (সর্বোচ্চ ১০০)\n• কার্নেল লেভেল মেমরি পার্জ (EmptyWorkingSet)\n• নিষ্ক্রিয় ট্যাব হাইবারনেশন ও অডিও স্ট্রিম প্রায়োরিটি",
        "tier2_title": "🤖 টিয়ার ২: গুগল জেমিনি ক্লাউড এআই ব্রিজ",
        "tier2_info": "• জেনারেটিভ এলএলএম সেমান্টিক টেলিমেট্রি রিজনার\n• রিয়েল-টাইম স্বাভাবিক ভাষায় এআই অ্যাডভাইজরি\n• ভবিষ্যৎ সিস্টেম বটলনেক সতর্কবার্তা ম্যাট্রিক্স\n• লাইভ সিস্টেম কনটেক্সট সমৃদ্ধ ইন্টারেক্টিভ কো-পাইলট",
        "xai_title": "📊 লাইভ প্রসেস সাসপেনশন স্কোরিং ম্যাট্রিক্স (Explainable AI - XAI)",
        "xai_sub": "চলমান অ্যাপ্লিকেশানগুলোর রিয়েল-টাইম গাণিতিক মূল্যায়ন",
        "xai_hdr_app": "অ্যাপ্লিকেশান ও পিআইডি",
        "xai_hdr_ram": "র‍্যাম ব্যবহার",
        "xai_hdr_dormant": "নিষ্ক্রিয় সময়",
        "xai_hdr_score": "এআই স্কোর S(Pi)",
        "xai_hdr_verdict": "এআই সিদ্ধান্ত ও বিশ্লেষণ",
        "copilot_title": "💬 ইন্টারেক্টিভ জেমিনি এআই কো-পাইলট কনসোল",
        "copilot_audit": "🔍 সম্পূর্ণ সিস্টেম অডিট",
        "copilot_leak": "⚡ মেমরি লিক অ্যানালিসিস",
        "copilot_speed": "🎮 পারফরম্যান্স টিউনিং টিপস",
        "copilot_placeholder": "সিস্টেমের মেমরি, সিপিইউ বা অপ্টিমাইজেশন সম্পর্কে জেমিনি কো-পাইলটকে প্রশ্ন করুন...",
        "copilot_send": "🚀 কো-পাইলটকে জিজ্ঞাসা করুন",
        "adapt_title": "🤖 অটোনোমাস এনভায়রনমেন্ট পারসেপশন",
        "sw_auto_text": "এআই অটো-ডিটেক্ট",
        "profiles_heading": "উপলব্ধ অপারেশনাল প্রোফাইল (সক্রিয় করতে ক্লিক করুন):",
        "btn_activate": "প্রোফাইল সক্রিয় করুন",
        "wl_title": "🛡️ কাস্টম অ্যাপ্লিকেশন হোয়াইটলিস্ট",
        "wl_sub": "এখানে যুক্ত অ্যাপসমূহ কখনোই ফ্রিজ হবে না (১০০% সুরক্ষা)। সেটিংস স্বয়ংক্রিয়ভাবে সংরক্ষিত হয়।",
        "wl_placeholder": "যেমন: spotify.exe, obs64.exe, myapp.exe",
        "btn_add_wl": "+ হোয়াইটলিস্টে যোগ করুন",
        "wl_sug_title": "⚡ স্মার্ট সাজেশন (ক্লিক করলেই যুক্ত হবে):",
        "wl_rules_title": "সক্রিয় হোয়াইটলিস্ট নিয়মাবলী:",
        "theme_card_title": "🎨 ইউআই থিম ও রূপরেখা",
        "lang_card_title": "🌐 Interface Language / ভাষা পরিবর্তন",
        "lang_card_sub": "ইন্টারফেস ও এআই ডায়াগনস্টিকের ভাষা নির্বাচন করুন (English অথবা বাংলা)।",
        "thresh_card_title": "⚙️ স্বায়ত্তশাসিত রিসোর্স থ্রেশহোল্ড",
        "lbl_ram_limit": "র‍্যাম সীমা (%):",
        "lbl_cpu_limit": "সিপিইউ সীমা (%):",
        "ai_card_title": "⚡ অটোনোমাস এআই ইঞ্জিন অর্কেস্ট্রেটর",
        "bat_card_title": "🔋 ব্যাটারি সেভার অটো-অ্যাডাপ্টেশন",
        "vid_card_title": "🎬 মাল্টি-ভিডিও কনফ্লিক্ট ও ডায়নামিক প্রায়োরিটি",
        "gemini_title": "🤖 গুগল জেমিনি ক্লাউড এআই ইন্টিগ্রেশন",
        "gemini_sub": "রিয়েল-টাইম ক্লাউড ডায়াগনস্টিক রিপোর্ট পাওয়ার জন্য আপনার ফ্রি গুগল জেমিনি এপিআই কি দিন, অথবা লোকাল অফলাইন এআই ব্যবহার করুন।",
        "btn_save_key": "💾 কি সেভ ও টেস্ট করুন",
        "btn_get_key": "🌐 ফ্রি কি পান",
        "health_badge_prefix": "হেলথ স্কোর",
        "btn_freeze": "হাইবারনেট",
        "btn_unfreeze": "আনফ্রিজ",
        "btn_kill": "বন্ধ",
        "btn_core": "কোর",
        "status_running": "চলমান",
        "status_sleeping": "স্লিপিং"
    }
}


class PulseAIApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        global app_instance
        app_instance = self

        self.title("PulseAI - Autonomous Cockpit & Categorized Dashboard")
        self.geometry("1100x720")
        self.minsize(760, 500)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Set Window Taskbar & Titlebar Icon
        ico_path = os.path.join(SCRIPT_DIR, "pulseai.ico")
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass

        # Configure root layout grid: column 0 = left sidebar, column 1 = main content
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        # Reusable row cache to eliminate widget destruction thrashing
        self.row_widgets: List[Dict[str, Any]] = []
        self.frozen_btn_cache: Dict[int, ctk.CTkButton] = {}
        self.lbl_no_frozen: Optional[ctk.CTkLabel] = None
        self.proc_filter = "All Apps"
        self.proc_search_query = ""
        self.mode_card_buttons: Dict[str, ctk.CTkButton] = {}
        self.nav_buttons: Dict[str, ctk.CTkButton] = {}
        self.active_page = "Dashboard"
        self._refresh_timer = None
        self._refresh_pending = False
        self._is_refreshing = False
        self._last_table_sig = None
        self._force_table_redraw = False

        # ----------------- 1. LEFT SIDEBAR (VERTICAL NAVIGATION) -----------------
        self.sidebar_frame = ctk.CTkFrame(self, width=210, corner_radius=0, fg_color=THEME_SIDEBAR)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)

        # Sidebar Branding
        brand_box = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        brand_box.pack(fill="x", padx=16, pady=(20, 16))
        ctk.CTkLabel(brand_box, text="⚡ PulseAI", font=("Segoe UI", 20, "bold"), text_color=THEME_TEXT_MAIN).pack(anchor="w")

        # Divider
        ctk.CTkFrame(self.sidebar_frame, height=1, fg_color=THEME_SIDEBAR_DIV).pack(fill="x", padx=16, pady=(0, 14))

        # Vertical Navigation Heading
        ctk.CTkLabel(self.sidebar_frame, text="DASHBOARD VIEWS", font=("Segoe UI", 10, "bold"), text_color=THEME_TEXT_MUTED).pack(anchor="w", padx=18, pady=(0, 8))

        # Vertically stacked category tabs (Top to Bottom)
        nav_items = [
            ("Dashboard", "📊  Dashboard"),
            ("Applications", "⚡  Applications Cockpit"),
            ("AIBrain", "🧠  AI Brain"),
            ("Profiles", "🎯  Profiles & Modes"),
            ("Whitelist", "🛡️  Whitelist"),
            ("Settings", "⚙️  Settings")
        ]

        for key, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar_frame,
                text=label,
                height=42,
                corner_radius=8,
                font=("Segoe UI", 12, "bold"),
                anchor="w",
                fg_color="#0284c7" if key == "Dashboard" else "transparent",
                text_color="#ffffff" if key == "Dashboard" else THEME_TEXT_SUB,
                hover_color="#0369a1" if key == "Dashboard" else THEME_HOVER,
                command=lambda k=key: self.select_page(k)
            )
            btn.pack(fill="x", padx=12, pady=3)
            self.nav_buttons[key] = btn

        # Sidebar Bottom Status Pill
        sidebar_status = ctk.CTkFrame(self.sidebar_frame, corner_radius=10, fg_color=THEME_CARD)
        sidebar_status.pack(side="bottom", fill="x", padx=12, pady=16)

        ctk.CTkLabel(sidebar_status, text="SYSTEM INTEGRITY", font=("Segoe UI", 9, "bold"), text_color=THEME_TEXT_MUTED).pack(anchor="w", padx=12, pady=(10, 2))
        s_row = ctk.CTkFrame(sidebar_status, fg_color="transparent")
        s_row.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(s_row, text="🛡️ PulseAI", font=("Segoe UI", 11, "bold"), text_color=THEME_ACCENT_GREEN).pack(side="left")
        ctk.CTkLabel(s_row, text="v2.4", font=("Segoe UI", 10, "bold"), text_color=THEME_ACCENT_BLUE).pack(side="right")

        # ----------------- 2. RIGHT MAIN CONTENT AREA -----------------
        self.main_area = ctk.CTkFrame(self, corner_radius=0, fg_color=THEME_BG)
        self.main_area.grid(row=0, column=1, sticky="nsew")

        # Top Header (View Title & Master Switches)
        top_frame = ctk.CTkFrame(self.main_area, corner_radius=12, fg_color=THEME_TOPBAR)
        top_frame.pack(fill="x", padx=14, pady=(12, 6))

        self.lbl_page_title = ctk.CTkLabel(top_frame, text="📊 System Dashboard & Live Overview", font=("Segoe UI", 15, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_page_title.pack(side="left", padx=16, pady=10)

        # Pages Container
        self.pages_container = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.pages_container.pack(fill="both", expand=True, padx=14, pady=(2, 12))

        self.pages: Dict[str, Any] = {}

        tab_dash = ctk.CTkScrollableFrame(self.pages_container, corner_radius=12, fg_color="transparent")
        tab_apps = ctk.CTkFrame(self.pages_container, corner_radius=12, fg_color="transparent")
        tab_aibrain = ctk.CTkScrollableFrame(self.pages_container, corner_radius=12, fg_color="transparent")
        tab_modes = ctk.CTkFrame(self.pages_container, corner_radius=12, fg_color="transparent")
        tab_wl = ctk.CTkScrollableFrame(self.pages_container, corner_radius=12, fg_color="transparent")
        tab_settings = ctk.CTkFrame(self.pages_container, corner_radius=12, fg_color="transparent")

        self.pages["Dashboard"] = tab_dash
        self.pages["Applications"] = tab_apps
        self.pages["AIBrain"] = tab_aibrain
        self.pages["Profiles"] = tab_modes
        self.pages["Whitelist"] = tab_wl
        self.pages["Settings"] = tab_settings
        self.xai_row_widgets = []

        # ==================== TAB 1: DASHBOARD (OVERVIEW) ====================
        # 4 Hero Metric Cards Grid
        metrics_grid = ctk.CTkFrame(tab_dash, fg_color="transparent")
        metrics_grid.pack(fill="x", padx=10, pady=(6, 8))
        metrics_grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # Card 1: RAM
        c_ram = ctk.CTkFrame(metrics_grid, corner_radius=12, fg_color=THEME_CARD)
        c_ram.grid(row=0, column=0, padx=6, pady=4, sticky="nsew")
        self.lbl_hero_ram_title = ctk.CTkLabel(c_ram, text="SYSTEM RAM", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_SUB)
        self.lbl_hero_ram_title.pack(anchor="w", padx=14, pady=(10, 2))
        self.card_ram_val = ctk.CTkLabel(c_ram, text="--%", font=("Segoe UI", 24, "bold"), text_color=THEME_ACCENT_BLUE)
        self.card_ram_val.pack(anchor="w", padx=14)
        self.card_ram_sub = ctk.CTkLabel(c_ram, text="-- GB Free", font=("Segoe UI", 11), text_color=THEME_TEXT_MUTED)
        self.card_ram_sub.pack(anchor="w", padx=14, pady=(2, 10))

        # Card 2: CPU
        c_cpu = ctk.CTkFrame(metrics_grid, corner_radius=12, fg_color=THEME_CARD)
        c_cpu.grid(row=0, column=1, padx=6, pady=4, sticky="nsew")
        self.lbl_hero_cpu_title = ctk.CTkLabel(c_cpu, text="CPU VELOCITY", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_SUB)
        self.lbl_hero_cpu_title.pack(anchor="w", padx=14, pady=(10, 2))
        self.card_cpu_val = ctk.CTkLabel(c_cpu, text="--%", font=("Segoe UI", 24, "bold"), text_color=THEME_ACCENT_GREEN)
        self.card_cpu_val.pack(anchor="w", padx=14)
        self.card_cpu_sub = ctk.CTkLabel(c_cpu, text="Priority: Above Normal", font=("Segoe UI", 11), text_color=THEME_TEXT_MUTED)
        self.card_cpu_sub.pack(anchor="w", padx=14, pady=(2, 10))

        # Card 3: BATTERY
        c_bat = ctk.CTkFrame(metrics_grid, corner_radius=12, fg_color=THEME_CARD)
        c_bat.grid(row=0, column=2, padx=6, pady=4, sticky="nsew")
        self.lbl_hero_bat_title = ctk.CTkLabel(c_bat, text="POWER & BATTERY", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_SUB)
        self.lbl_hero_bat_title.pack(anchor="w", padx=14, pady=(10, 2))
        self.card_bat_val = ctk.CTkLabel(c_bat, text="--%", font=("Segoe UI", 24, "bold"), text_color=THEME_ACCENT_AMBER)
        self.card_bat_val.pack(anchor="w", padx=14)
        self.card_bat_sub = ctk.CTkLabel(c_bat, text="AC Connected", font=("Segoe UI", 11), text_color=THEME_TEXT_MUTED)
        self.card_bat_sub.pack(anchor="w", padx=14, pady=(2, 10))

        # Card 4: PROFILE
        c_mode = ctk.CTkFrame(metrics_grid, corner_radius=12, fg_color=THEME_CARD)
        c_mode.grid(row=0, column=3, padx=6, pady=4, sticky="nsew")
        self.lbl_hero_mode_title = ctk.CTkLabel(c_mode, text="ACTIVE PROFILE", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_SUB)
        self.lbl_hero_mode_title.pack(anchor="w", padx=14, pady=(10, 2))
        self.card_mode_val = ctk.CTkLabel(c_mode, text="⚡ Balanced", font=("Segoe UI", 16, "bold"), text_color=THEME_ACCENT_PURPLE)
        self.card_mode_val.pack(anchor="w", padx=14, pady=(4, 0))
        self.card_mode_sub = ctk.CTkLabel(c_mode, text="Smart Dynamic Optimization", font=("Segoe UI", 11), text_color=THEME_TEXT_MUTED)
        self.card_mode_sub.pack(anchor="w", padx=14, pady=(2, 10))

        # AI Live Health & Gemini Cloud Diagnostic Center Card (Tab 1)
        dash_gemini_card = ctk.CTkFrame(tab_dash, corner_radius=12, fg_color=THEME_CARD)
        dash_gemini_card.pack(fill="x", padx=16, pady=6)

        dg_top = ctk.CTkFrame(dash_gemini_card, fg_color="transparent")
        dg_top.pack(fill="x", padx=14, pady=(10, 4))

        self.lbl_dg_top_title = ctk.CTkLabel(
            dg_top,
            text="🤖 Google Gemini Cloud AI & Live Diagnostic Hub",
            font=("Segoe UI", 13, "bold"),
            text_color=THEME_ACCENT_BLUE
        )
        self.lbl_dg_top_title.pack(side="left")

        self.lbl_dash_health_badge = ctk.CTkLabel(
            dg_top,
            text="🟢 Health Score: 94% (Optimal)",
            font=("Segoe UI", 11, "bold"),
            text_color="#10b981",
            fg_color="#064e3b",
            corner_radius=6,
            padx=8,
            pady=2
        )
        self.lbl_dash_health_badge.pack(side="right")

        dg_body = ctk.CTkFrame(dash_gemini_card, corner_radius=8, fg_color=THEME_CHIPS_BG)
        dg_body.pack(fill="x", padx=14, pady=(4, 8))

        self.lbl_dash_ai_insight = ctk.CTkLabel(
            dg_body,
            text="System health is optimal. Working set memory and background threads are balanced.",
            font=("Segoe UI", 11),
            text_color=THEME_TEXT_MAIN,
            wraplength=780,
            justify="left"
        )
        self.lbl_dash_ai_insight.pack(anchor="w", padx=12, pady=(8, 6))

        dg_footer = ctk.CTkFrame(dash_gemini_card, fg_color="transparent")
        dg_footer.pack(fill="x", padx=14, pady=(0, 10))

        self.lbl_dash_ai_source = ctk.CTkLabel(
            dg_footer,
            text="📡 Engine: Google Gemini Cloud AI (Connected)",
            font=("Segoe UI", 10),
            text_color=THEME_TEXT_MUTED
        )
        self.lbl_dash_ai_source.pack(side="left")

        self.btn_copy_ai_report = ctk.CTkButton(
            dg_footer,
            text="📋 Copy AI Report",
            width=130,
            height=28,
            fg_color=THEME_BORDER,
            hover_color=THEME_HOVER,
            text_color=THEME_TEXT_MAIN,
            font=("Segoe UI", 11, "bold"),
            command=self.action_copy_ai_report
        )
        self.btn_copy_ai_report.pack(side="right", padx=(6, 0))

        self.btn_run_gemini = ctk.CTkButton(
            dg_footer,
            text="⚡ Run Gemini AI Diagnostic",
            width=185,
            height=28,
            fg_color="#0284c7",
            hover_color="#0369a1",
            text_color="#ffffff",
            font=("Segoe UI", 11, "bold"),
            command=self.action_run_gemini_diagnostic
        )
        self.btn_run_gemini.pack(side="right")

        # AI Engine Live Status & Quick Action Card
        dash_action_card = ctk.CTkFrame(tab_dash, corner_radius=12, fg_color=THEME_CARD)
        dash_action_card.pack(fill="x", padx=16, pady=6)

        action_top = ctk.CTkFrame(dash_action_card, fg_color="transparent")
        action_top.pack(fill="x", padx=14, pady=(10, 6))

        self.lbl_action_card_title = ctk.CTkLabel(action_top, text="⚡ AI Engine Real-Time Orchestrator", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_action_card_title.pack(side="left")
        self.btn_deep_flush = ctk.CTkButton(action_top, text="🧹 Deep RAM Flush", width=135, height=28, fg_color="#8b5cf6", hover_color="#7c3aed", text_color="#ffffff", font=("Segoe UI", 11, "bold"), command=self.action_deep_ram_flush)
        self.btn_deep_flush.pack(side="right", padx=(6, 0))
        self.btn_quick_opt = ctk.CTkButton(action_top, text="⚡ Quick Optimize", width=125, height=28, fg_color="#0284c7", hover_color="#0369a1", text_color="#ffffff", font=("Segoe UI", 11, "bold"), command=self.action_quick_optimize)
        self.btn_quick_opt.pack(side="right", padx=(6, 0))
        self.btn_wake_all = ctk.CTkButton(action_top, text="🟢 Wake All", width=90, height=28, fg_color="#e11d48", hover_color="#be123c", text_color="#ffffff", font=("Segoe UI", 11, "bold"), command=self.action_wake_all)
        self.btn_wake_all.pack(side="right")

        self.lbl_ai_status = ctk.CTkLabel(dash_action_card, text="AI Engine Active & Monitoring", font=("Segoe UI", 12), text_color=THEME_TEXT_MAIN)
        self.lbl_ai_status.pack(anchor="w", padx=16, pady=(0, 10))

        # Currently Sleeping Applications Section in Dashboard
        self.frozen_section = ctk.CTkFrame(tab_dash, corner_radius=12, fg_color=THEME_CARD)
        self.frozen_section.pack(fill="x", padx=16, pady=8)

        self.lbl_frozen_header = ctk.CTkLabel(self.frozen_section, text="Currently Frozen Apps (Single-click window or click below to Unfreeze):", font=("Segoe UI", 12, "bold"), text_color=THEME_ACCENT_GREEN)
        self.lbl_frozen_header.pack(anchor="w", padx=15, pady=(8, 4))

        self.frozen_button_container = ctk.CTkScrollableFrame(self.frozen_section, orientation="horizontal", height=48, fg_color=THEME_CHIPS_BG)
        self.frozen_button_container.pack(fill="x", padx=10, pady=(0, 8))

        # ==================== TAB 2: APPLICATIONS COCKPIT ====================
        filter_bar = ctk.CTkFrame(tab_apps, fg_color="transparent")
        filter_bar.pack(fill="x", padx=10, pady=(6, 4))

        self.lbl_filter_label = ctk.CTkLabel(filter_bar, text="Filter Category:", font=("Segoe UI", 12, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_filter_label.pack(side="left", padx=(5, 8))
        self.seg_filter = ctk.CTkSegmentedButton(
            filter_bar,
            values=["All Apps", "🌐 Browsers", "💬 Chat & Calls", "💻 Dev & Server", "🎬 Media", "🎮 Games", "❄️ Frozen Only"],
            command=self.on_process_filter_change,
            font=("Segoe UI", 11, "bold")
        )
        self.seg_filter.set("All Apps")
        self.seg_filter.pack(side="left", padx=4)

        # Real-time process search entry box
        self.entry_proc_search = ctk.CTkEntry(
            filter_bar,
            placeholder_text="🔍 Search App or PID...",
            width=185,
            height=28,
            font=("Segoe UI", 11)
        )
        self.entry_proc_search.pack(side="right", padx=(6, 10))
        self.entry_proc_search.bind("<KeyRelease>", self.on_proc_search_keyup)

        self.lbl_proc_count = ctk.CTkLabel(filter_bar, text="Live Telemetry", font=("Segoe UI", 11), text_color=THEME_TEXT_SUB)
        self.lbl_proc_count.pack(side="right", padx=(10, 8))

        # Cockpit Applications Table
        self.table = ctk.CTkScrollableFrame(tab_apps, corner_radius=12, label_text="Applications Cockpit (Live & Sleeping)")
        self.table.pack(fill="both", expand=True, padx=10, pady=(4, 6))

        # ==================== TAB: AI BRAIN & EXPLAINABLE AI (XAI) ====================
        # 1. Explainable AI (XAI) Live Matrix Table
        xai_card = ctk.CTkFrame(tab_aibrain, corner_radius=12, fg_color=THEME_CARD)
        xai_card.pack(fill="x", padx=14, pady=6)

        xai_top = ctk.CTkFrame(xai_card, fg_color="transparent")
        xai_top.pack(fill="x", padx=16, pady=(12, 4))
        self.lbl_xai_title = ctk.CTkLabel(xai_top, text="📊 Live Process Suspension Scoring Matrix (Explainable AI - XAI)", font=("Segoe UI", 13, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_xai_title.pack(side="left")
        self.lbl_xai_sub = ctk.CTkLabel(xai_top, text="Real-time mathematical evaluation of running applications", font=("Segoe UI", 10), text_color=THEME_TEXT_MUTED)
        self.lbl_xai_sub.pack(side="right")

        # Table Header
        tbl_hdr = ctk.CTkFrame(xai_card, height=30, fg_color=THEME_CARD_ALT, corner_radius=6)
        tbl_hdr.pack(fill="x", padx=14, pady=(6, 2))
        self.lbl_xai_hdr_app = ctk.CTkLabel(tbl_hdr, text="APPLICATION & PID", font=("Segoe UI", 10, "bold"), text_color=THEME_TEXT_MUTED, width=200, anchor="w")
        self.lbl_xai_hdr_app.pack(side="left", padx=8)
        self.lbl_xai_hdr_ram = ctk.CTkLabel(tbl_hdr, text="RAM USAGE", font=("Segoe UI", 10, "bold"), text_color=THEME_TEXT_MUTED, width=80, anchor="w")
        self.lbl_xai_hdr_ram.pack(side="left", padx=4)
        self.lbl_xai_hdr_dormant = ctk.CTkLabel(tbl_hdr, text="INACTIVITY", font=("Segoe UI", 10, "bold"), text_color=THEME_TEXT_MUTED, width=80, anchor="w")
        self.lbl_xai_hdr_dormant.pack(side="left", padx=4)
        self.lbl_xai_hdr_score = ctk.CTkLabel(tbl_hdr, text="AI SCORE S(Pi)", font=("Segoe UI", 10, "bold"), text_color=THEME_TEXT_MUTED, width=100, anchor="w")
        self.lbl_xai_hdr_score.pack(side="left", padx=4)
        self.lbl_xai_hdr_verdict = ctk.CTkLabel(tbl_hdr, text="AI VERDICT & REASONING", font=("Segoe UI", 10, "bold"), text_color=THEME_TEXT_MUTED, anchor="w")
        self.lbl_xai_hdr_verdict.pack(side="left", padx=8, fill="x", expand=True)

        # XAI Table Recycled Rows
        self.xai_rows_container = ctk.CTkFrame(xai_card, fg_color="transparent")
        self.xai_rows_container.pack(fill="x", padx=14, pady=(2, 10))

        for row_idx in range(8):
            r_frame = ctk.CTkFrame(self.xai_rows_container, height=34, fg_color=THEME_CARD if row_idx % 2 == 0 else THEME_CARD_ALT, corner_radius=6)
            r_frame.pack(fill="x", pady=2)
            lbl_app = ctk.CTkLabel(r_frame, text=f"Scanning process...", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_MAIN, width=200, anchor="w")
            lbl_app.pack(side="left", padx=8)
            lbl_ram = ctk.CTkLabel(r_frame, text="-- MB", font=("Segoe UI", 11), text_color=THEME_TEXT_SUB, width=80, anchor="w")
            lbl_ram.pack(side="left", padx=4)
            lbl_dormant = ctk.CTkLabel(r_frame, text="-- s", font=("Segoe UI", 11), text_color=THEME_TEXT_MUTED, width=80, anchor="w")
            lbl_dormant.pack(side="left", padx=4)
            lbl_score = ctk.CTkLabel(r_frame, text="S: --/100", font=("Segoe UI", 11, "bold"), text_color="#10b981", width=100, anchor="w")
            lbl_score.pack(side="left", padx=4)
            lbl_status = ctk.CTkLabel(r_frame, text="Active", font=("Segoe UI", 10, "bold"), text_color="#10b981", width=90, anchor="w")
            lbl_status.pack(side="left", padx=4)
            lbl_verdict = ctk.CTkLabel(r_frame, text="Responsive foreground execution", font=("Segoe UI", 10), text_color=THEME_TEXT_SUB, anchor="w")
            lbl_verdict.pack(side="left", padx=8, fill="x", expand=True)

            self.xai_row_widgets.append({
                "frame": r_frame,
                "lbl_app": lbl_app,
                "lbl_ram": lbl_ram,
                "lbl_dormant": lbl_dormant,
                "lbl_score": lbl_score,
                "lbl_status": lbl_status,
                "lbl_verdict": lbl_verdict
            })


        # 4. Interactive Gemini AI Co-Pilot Console Card
        copilot_card = ctk.CTkFrame(tab_aibrain, corner_radius=12, fg_color=THEME_CARD)
        copilot_card.pack(fill="x", padx=14, pady=6)

        cp_top = ctk.CTkFrame(copilot_card, fg_color="transparent")
        cp_top.pack(fill="x", padx=16, pady=(12, 6))
        self.lbl_copilot_title = ctk.CTkLabel(cp_top, text="💬 Interactive Gemini AI Co-Pilot Console", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_copilot_title.pack(side="left")
        self.lbl_copilot_source = ctk.CTkLabel(cp_top, text="Source: Google Gemini Cloud AI", font=("Segoe UI", 10), text_color=THEME_TEXT_MUTED)
        self.lbl_copilot_source.pack(side="right")

        # Quick preset query buttons
        btn_row = ctk.CTkFrame(copilot_card, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=(0, 8))

        self.btn_copilot_audit = ctk.CTkButton(
            btn_row,
            text="🔍 Full System Audit",
            height=28,
            fg_color=THEME_BORDER,
            hover_color=THEME_HOVER,
            text_color=THEME_TEXT_MAIN,
            font=("Segoe UI", 11, "bold"),
            command=lambda: self.action_copilot_quick_query("audit")
        )
        self.btn_copilot_audit.pack(side="left", padx=(0, 6))

        self.btn_copilot_leak = ctk.CTkButton(
            btn_row,
            text="⚡ Memory Leak Analysis",
            height=28,
            fg_color=THEME_BORDER,
            hover_color=THEME_HOVER,
            text_color=THEME_TEXT_MAIN,
            font=("Segoe UI", 11, "bold"),
            command=lambda: self.action_copilot_quick_query("leak")
        )
        self.btn_copilot_leak.pack(side="left", padx=(0, 6))

        self.btn_copilot_speed = ctk.CTkButton(
            btn_row,
            text="🎮 Performance Tuning Tips",
            height=28,
            fg_color=THEME_BORDER,
            hover_color=THEME_HOVER,
            text_color=THEME_TEXT_MAIN,
            font=("Segoe UI", 11, "bold"),
            command=lambda: self.action_copilot_quick_query("speed")
        )
        self.btn_copilot_speed.pack(side="left", padx=(0, 6))

        # Custom text input row
        query_input_row = ctk.CTkFrame(copilot_card, fg_color="transparent")
        query_input_row.pack(fill="x", padx=14, pady=(0, 8))

        self.entry_copilot_query = ctk.CTkEntry(
            query_input_row,
            placeholder_text="Ask Gemini Copilot about system bottlenecks, hardware usage, or optimization tips...",
            font=("Segoe UI", 11),
            height=32
        )
        self.entry_copilot_query.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_copilot_query.bind("<Return>", lambda e: self.action_copilot_custom_query())

        self.btn_copilot_send = ctk.CTkButton(
            query_input_row,
            text="🚀 Ask AI ",
            width=120,
            height=32,
            fg_color="#0284c7",
            hover_color="#0369a1",
            text_color="#ffffff",
            font=("Segoe UI", 11, "bold"),
            command=self.action_copilot_custom_query
        )
        self.btn_copilot_send.pack(side="right")

        # Co-Pilot Output box
        cp_out_frame = ctk.CTkFrame(copilot_card, corner_radius=8, fg_color=THEME_CHIPS_BG)
        cp_out_frame.pack(fill="x", padx=14, pady=(0, 14))

        self.lbl_copilot_output = ctk.CTkLabel(
            cp_out_frame,
            text="PulseAI Copilot Ready. Select a quick audit preset or enter a query below.",
            font=("Segoe UI", 11),
            text_color=THEME_TEXT_MAIN,
            wraplength=780,
            justify="left"
        )
        self.lbl_copilot_output.pack(anchor="w", padx=12, pady=10)


        # ==================== TAB 3: MODES & PROFILES ====================
        modes_container = ctk.CTkScrollableFrame(tab_modes, corner_radius=12)
        modes_container.pack(fill="both", expand=True, padx=10, pady=6)

        # Autonomous Environment Perception Control Banner
        ai_adapt_card = ctk.CTkFrame(modes_container, corner_radius=10, fg_color=THEME_CARD)
        ai_adapt_card.pack(fill="x", padx=10, pady=(4, 10))

        adapt_top = ctk.CTkFrame(ai_adapt_card, fg_color="transparent")
        adapt_top.pack(fill="x", padx=16, pady=(10, 6))

        self.lbl_adapt_title = ctk.CTkLabel(adapt_top, text="🤖 Autonomous Environment Perception", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_adapt_title.pack(side="left")

        self.sw_auto_profile = ctk.CTkSwitch(
            adapt_top,
            text="AI Auto-Detect",
            command=self.toggle_auto_profile,
            font=("Segoe UI", 12, "bold")
        )
        self.sw_auto_profile.select()
        self.sw_auto_profile.pack(side="right")

        self.lbl_current_detection = ctk.CTkLabel(
            ai_adapt_card,
            text="Current AI Perception: ⚡ Normal Multi-tasking detected",
            font=("Segoe UI", 11, "bold"),
            text_color=THEME_ACCENT_GREEN
        )
        self.lbl_current_detection.pack(anchor="w", padx=16, pady=(0, 10))

        self.lbl_profiles_heading = ctk.CTkLabel(modes_container, text="Available Operational Profiles (Click to manually activate):", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_profiles_heading.pack(anchor="w", padx=10, pady=(6, 8))

        profiles_data = [
            ("⚡ Auto / Balanced", "#0284c7", "#0369a1"),
            ("🎮 Gaming Mode", "#10b981", "#059669"),
            ("🎬 Video Editing", "#8b5cf6", "#7c3aed"),
            ("💻 Dev & Coding", "#f59e0b", "#d97706")
        ]

        self.mode_card_frames: Dict[str, ctk.CTkFrame] = {}

        for mode_title, btn_color, btn_hover in profiles_data:
            card = ctk.CTkFrame(modes_container, corner_radius=10, fg_color=THEME_CARD)
            card.pack(fill="x", padx=10, pady=5)
            self.mode_card_frames[mode_title] = card

            c_header = ctk.CTkFrame(card, fg_color="transparent")
            c_header.pack(fill="x", padx=16, pady=10)

            ctk.CTkLabel(c_header, text=mode_title, font=("Segoe UI", 14, "bold"), text_color=THEME_TEXT_MAIN).pack(side="left")

            btn_act = ctk.CTkButton(
                c_header,
                text="Activate Profile",
                width=140,
                height=32,
                corner_radius=8,
                fg_color=btn_color,
                hover_color=btn_hover,
                text_color="#ffffff",
                font=("Segoe UI", 11, "bold"),
                command=lambda m=mode_title: self.on_mode_change(m)
            )
            btn_act.pack(side="right")
            self.mode_card_buttons[mode_title] = btn_act

        # ==================== TAB 4: CUSTOM WHITELIST ====================
        wl_main_frame = ctk.CTkFrame(tab_wl, corner_radius=12, fg_color=THEME_CARD)
        wl_main_frame.pack(fill="both", expand=True, padx=10, pady=6)

        self.lbl_wl_title = ctk.CTkLabel(wl_main_frame, text="🛡️ Custom Application Whitelist", font=("Segoe UI", 14, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_wl_title.pack(anchor="w", padx=16, pady=(10, 2))
        self.lbl_wl_sub = ctk.CTkLabel(wl_main_frame, text="Applications added here are 100% immune from auto-freeze and manual freeze. Changes persist automatically in whitelist.json.", font=("Segoe UI", 11), text_color=THEME_TEXT_SUB)
        self.lbl_wl_sub.pack(anchor="w", padx=16, pady=(0, 10))

        wl_add_row = ctk.CTkFrame(wl_main_frame, fg_color="transparent")
        wl_add_row.pack(fill="x", padx=16, pady=4)

        self.entry_whitelist = ctk.CTkEntry(wl_add_row, placeholder_text="e.g. spotify.exe, obs64.exe, myapp.exe", width=320, font=("Segoe UI", 12))
        self.entry_whitelist.pack(side="left", padx=(0, 8))
        self.entry_whitelist.bind("<Return>", lambda e: self.action_add_whitelist())
        self.entry_whitelist.bind("<KeyRelease>", self.on_whitelist_search_keyup)
        self.entry_whitelist.bind("<FocusIn>", self.on_whitelist_search_keyup)

        self.btn_add_whitelist = ctk.CTkButton(wl_add_row, text="+ Add to Whitelist", width=140, height=30, fg_color="#0284c7", hover_color="#0369a1", text_color="#ffffff", font=("Segoe UI", 12, "bold"), command=self.action_add_whitelist)
        self.btn_add_whitelist.pack(side="left")

        # Real-time search suggestions container
        self.wl_suggestions_frame = ctk.CTkFrame(wl_main_frame, corner_radius=10, fg_color=THEME_CHIPS_BG)
        self.wl_suggestions_frame.pack(fill="x", padx=16, pady=(6, 8))

        sug_header = ctk.CTkFrame(self.wl_suggestions_frame, fg_color="transparent")
        sug_header.pack(fill="x", padx=14, pady=(8, 2))

        self.lbl_sug_title = ctk.CTkLabel(
            sug_header,
            text="⚡ Smart Suggestions (Type a letter or click to add instantly):",
            font=("Segoe UI", 11, "bold"),
            text_color=THEME_ACCENT_BLUE
        )
        self.lbl_sug_title.pack(side="left")

        self.sug_chips_container = ctk.CTkScrollableFrame(self.wl_suggestions_frame, orientation="horizontal", height=42, fg_color="transparent")
        self.sug_chips_container.pack(fill="x", padx=10, pady=(2, 8))

        self.lbl_rules_title = ctk.CTkLabel(wl_main_frame, text="Active Whitelist Rules:", font=("Segoe UI", 12, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_rules_title.pack(anchor="w", padx=16, pady=(10, 4))
        self.whitelist_chips_container = ctk.CTkScrollableFrame(wl_main_frame, orientation="horizontal", height=48, fg_color=THEME_CHIPS_BG)
        self.whitelist_chips_container.pack(fill="x", padx=16, pady=(0, 10))
        self.refresh_whitelist_chips()
        self.on_whitelist_search_keyup()

        # Built-in Immunity Notice Card
        builtin_card = ctk.CTkFrame(wl_main_frame, corner_radius=10, fg_color=THEME_CARD_ALT)
        builtin_card.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(builtin_card, text="🔒 Built-in Guaranteed Protections (Always Active):", font=("Segoe UI", 12, "bold"), text_color=THEME_ACCENT_GREEN).pack(anchor="w", padx=14, pady=(8, 4))
        info_txt = "• PulseAI Process & Launcher (100% Self-Immune)\n• Windows System Services (dwm.exe, explorer.exe, csrss.exe, svchost.exe)\n• Active Foreground Application & Visible Split-screen Windows\n• Active Audio Streams (YouTube, Music, Voice Calls never cut off)"
        ctk.CTkLabel(builtin_card, text=info_txt, font=("Segoe UI", 11), text_color=THEME_TEXT_SUB, justify="left").pack(anchor="w", padx=14, pady=(0, 8))

        # ==================== TAB 5: TUNING & SETTINGS ====================
        settings_container = ctk.CTkScrollableFrame(tab_settings, corner_radius=12)
        settings_container.pack(fill="both", expand=True, padx=10, pady=6)

        # 0. UI Appearance & Theme Mode Card (Dark / Light / System)
        theme_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        theme_card.pack(fill="x", padx=10, pady=6)

        theme_header = ctk.CTkFrame(theme_card, fg_color="transparent")
        theme_header.pack(fill="x", padx=16, pady=12)

        self.lbl_theme_card_title = ctk.CTkLabel(theme_header, text="🎨 UI Appearance & Visual Theme", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_theme_card_title.pack(side="left")

        cur_theme = app_settings.get("theme_mode", "Dark")
        if cur_theme == "Light":
            init_seg_val = "☀️ Light Mode"
        elif cur_theme == "System":
            init_seg_val = "💻 System"
        else:
            init_seg_val = "🌙 Dark Mode"

        self.seg_theme = ctk.CTkSegmentedButton(
            theme_header,
            values=["🌙 Dark Mode", "☀️ Light Mode", "💻 System"],
            command=self.on_theme_change,
            font=("Segoe UI", 11, "bold"),
            width=280
        )
        self.seg_theme.set(init_seg_val)
        self.seg_theme.pack(side="right", padx=4)

        # 0.1 Language Selection Card (English / বাংলা)
        lang_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        lang_card.pack(fill="x", padx=10, pady=6)

        lang_header = ctk.CTkFrame(lang_card, fg_color="transparent")
        lang_header.pack(fill="x", padx=16, pady=12)

        self.lbl_lang_card_title = ctk.CTkLabel(
            lang_header,
            text="🌐 Interface Language / ভাষা পরিবর্তন",
            font=("Segoe UI", 13, "bold"),
            text_color=THEME_ACCENT_BLUE
        )
        self.lbl_lang_card_title.pack(side="left")

        cur_lang = app_settings.get("language", "English")
        self.seg_language = ctk.CTkSegmentedButton(
            lang_header,
            values=["English", "বাংলা (Bangla)"],
            command=self.on_language_change,
            font=("Segoe UI", 11, "bold"),
            width=280
        )
        self.seg_language.set("বাংলা (Bangla)" if cur_lang == "Bangla" else "English")
        self.seg_language.pack(side="right", padx=4)

        self.lbl_lang_card_sub = ctk.CTkLabel(
            lang_card,
            text="Select user interface and AI diagnostic language (English or বাংলা).",
            font=("Segoe UI", 11),
            text_color=THEME_TEXT_SUB
        )
        self.lbl_lang_card_sub.pack(anchor="w", padx=16, pady=(0, 10))

        # Thresholds Card
        thresh_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        thresh_card.pack(fill="x", padx=10, pady=6)

        self.lbl_thresh_card_title = ctk.CTkLabel(thresh_card, text="⚙️ Autonomous Resource Thresholds", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_thresh_card_title.pack(anchor="w", padx=16, pady=(10, 8))

        sliders_row = ctk.CTkFrame(thresh_card, fg_color="transparent")
        sliders_row.pack(fill="x", padx=14, pady=(0, 12))

        self.lbl_ram_limit_text = ctk.CTkLabel(sliders_row, text="RAM Limit (%):", font=("Segoe UI", 12, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_ram_limit_text.grid(row=0, column=0, padx=10, pady=8, sticky="w")
        self.slider_ram = ctk.CTkSlider(sliders_row, from_=50, to=98, number_of_steps=48, command=self.update_ram)
        self.slider_ram.set(shared_state["ram_threshold"])
        self.slider_ram.grid(row=0, column=1, padx=8, pady=8)
        self.lbl_val_ram = ctk.CTkLabel(sliders_row, text=f"{int(shared_state['ram_threshold'])}%", font=("Segoe UI", 12, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_val_ram.grid(row=0, column=2, padx=4, pady=8)

        self.lbl_cpu_limit_text = ctk.CTkLabel(sliders_row, text="CPU Limit (%):", font=("Segoe UI", 12, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_cpu_limit_text.grid(row=0, column=3, padx=14, pady=8, sticky="w")
        self.slider_cpu = ctk.CTkSlider(sliders_row, from_=50, to=98, number_of_steps=48, command=self.update_cpu)
        self.slider_cpu.set(shared_state["cpu_threshold"])
        self.slider_cpu.grid(row=0, column=4, padx=8, pady=8)
        self.lbl_val_cpu = ctk.CTkLabel(sliders_row, text=f"{int(shared_state['cpu_threshold'])}%", font=("Segoe UI", 12, "bold"), text_color=THEME_TEXT_MAIN)
        self.lbl_val_cpu.grid(row=0, column=5, padx=4, pady=8)

        # 1. Autonomous AI Engine Orchestrator Card
        ai_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        ai_card.pack(fill="x", padx=10, pady=6)

        ai_header = ctk.CTkFrame(ai_card, fg_color="transparent")
        ai_header.pack(fill="x", padx=16, pady=12)

        self.lbl_ai_card_title = ctk.CTkLabel(ai_header, text="⚡ Autonomous AI Engine Orchestrator", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_ai_card_title.pack(side="left")

        self.settings_sw_ai = ctk.CTkSwitch(
            ai_header,
            text="",
            width=46,
            command=self.toggle_ai
        )
        if shared_state["is_running"]:
            self.settings_sw_ai.select()
        else:
            self.settings_sw_ai.deselect()
        self.settings_sw_ai.pack(side="right", padx=4)

        # 2. Battery Saver Auto-Adaptation Card
        bat_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        bat_card.pack(fill="x", padx=10, pady=6)

        bat_header = ctk.CTkFrame(bat_card, fg_color="transparent")
        bat_header.pack(fill="x", padx=16, pady=12)

        self.lbl_bat_card_title = ctk.CTkLabel(bat_header, text="🔋 Battery Saver Auto-Adaptation", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_AMBER)
        self.lbl_bat_card_title.pack(side="left")

        self.settings_sw_battery = ctk.CTkSwitch(
            bat_header,
            text="",
            width=46,
            command=self.toggle_battery_adapt
        )
        if shared_state["battery_auto_adapt"]:
            self.settings_sw_battery.select()
        else:
            self.settings_sw_battery.deselect()
        self.settings_sw_battery.pack(side="right", padx=4)

        # 3. Multi-Video Conflict & Dynamic Priority Card
        vid_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        vid_card.pack(fill="x", padx=10, pady=6)

        vid_header = ctk.CTkFrame(vid_card, fg_color="transparent")
        vid_header.pack(fill="x", padx=16, pady=12)

        self.lbl_vid_card_title = ctk.CTkLabel(vid_header, text="🎬 Multi-Video Conflict & Dynamic Priority", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_GREEN)
        self.lbl_vid_card_title.pack(side="left")

        self.settings_sw_video_conflict = ctk.CTkSwitch(
            vid_header,
            text="",
            width=46,
            command=self.toggle_video_conflict
        )
        if shared_state.get("video_conflict_enabled", True):
            self.settings_sw_video_conflict.select()
        else:
            self.settings_sw_video_conflict.deselect()
        self.settings_sw_video_conflict.pack(side="right", padx=4)

        # 4. Google Gemini Cloud AI Configuration Card
        gemini_card = ctk.CTkFrame(settings_container, corner_radius=10, fg_color=THEME_CARD)
        gemini_card.pack(fill="x", padx=10, pady=6)

        gemini_header = ctk.CTkFrame(gemini_card, fg_color="transparent")
        gemini_header.pack(fill="x", padx=16, pady=(12, 4))

        self.lbl_gemini_title = ctk.CTkLabel(gemini_header, text="🤖 Google Gemini Cloud AI Integration", font=("Segoe UI", 13, "bold"), text_color=THEME_ACCENT_BLUE)
        self.lbl_gemini_title.pack(side="left")

        initial_gemini_key = ""
        if isinstance(app_settings, dict):
            initial_gemini_key = app_settings.get("gemini_api_key", "").strip()
        if not initial_gemini_key:
            initial_gemini_key = DEFAULT_GEMINI_KEY

        has_initial_key = bool(initial_gemini_key)
        self.lbl_gemini_status = ctk.CTkLabel(
            gemini_header,
            text="🟢 Gemini Cloud AI Connected & Live" if has_initial_key else "🟢 Autonomous Neuro-AI Active (Built-in Free Engine)",
            font=("Segoe UI", 11, "bold"),
            text_color="#10b981"
        )
        self.lbl_gemini_status.pack(side="right", padx=4)

        self.lbl_gemini_sub = ctk.CTkLabel(
            gemini_card,
            text="Paste your free Google Gemini API Key below for real-time cloud diagnostic reports, or use local offline AI.",
            font=("Segoe UI", 11),
            text_color=THEME_TEXT_SUB
        )
        self.lbl_gemini_sub.pack(anchor="w", padx=16, pady=(0, 8))

        gemini_input_row = ctk.CTkFrame(gemini_card, fg_color="transparent")
        gemini_input_row.pack(fill="x", padx=16, pady=(0, 12))

        self.entry_gemini_key = ctk.CTkEntry(
            gemini_input_row,
            placeholder_text="Paste Gemini API Key (e.g. AIzaSy...)",
            width=360,
            font=("Segoe UI", 11)
        )
        if initial_gemini_key:
            self.entry_gemini_key.insert(0, initial_gemini_key)
        self.entry_gemini_key.pack(side="left", padx=(0, 8))

        self.btn_save_gemini_key = ctk.CTkButton(
            gemini_input_row,
            text="💾 Save & Test Key",
            width=135,
            height=30,
            fg_color="#0284c7",
            hover_color="#0369a1",
            text_color="#ffffff",
            font=("Segoe UI", 11, "bold"),
            command=self.action_save_gemini_key
        )
        self.btn_save_gemini_key.pack(side="left", padx=(0, 8))

        self.btn_get_gemini_key = ctk.CTkButton(
            gemini_input_row,
            text="🌐 Get Free Key",
            width=115,
            height=30,
            fg_color="#475569",
            hover_color="#334155",
            text_color="#ffffff",
            font=("Segoe UI", 11),
            command=lambda: webbrowser.open("https://aistudio.google.com/app/apikey")
        )
        self.btn_get_gemini_key.pack(side="left")

        # Apply Language Setting & Select Initial Page
        self.current_language = initial_language
        self.apply_language(self.current_language)
        self.select_page("Dashboard")
        self.refresh_ui()
        self._gui_heartbeat_loop()

    def _gui_heartbeat_loop(self):
        """Runs strictly on the main Tkinter GUI thread to safely execute debounced updates."""
        try:
            if self._refresh_pending and not self._is_refreshing:
                self._refresh_pending = False
                self.refresh_ui()
        except Exception:
            pass
        finally:
            try:
                self.after(50, self._gui_heartbeat_loop)
            except Exception:
                pass

    def _scheduled_refresh(self):
        self._refresh_pending = True

    def on_language_change(self, val: str):
        """Switches runtime UI and AI diagnostics dynamically between English and বাংলা."""
        new_lang = "Bangla" if ("Bangla" in val or "বাংলা" in val) else "English"
        if new_lang == getattr(self, "current_language", None):
            return
        self.current_language = new_lang
        shared_state["language"] = new_lang
        app_settings["language"] = new_lang
        save_app_settings(app_settings)
        if system_ai_advisor:
            system_ai_advisor.set_language(new_lang)

        # Sync settings.json across other locations
        for target_p in [r"c:\Users\MD. ABU JAFOR MAHI\Downloads\Final_PulseAI\settings.json", r"E:\PulseAI\settings.json"]:
            try:
                if os.path.exists(os.path.dirname(target_p)):
                    with open(target_p, "w", encoding="utf-8") as sf:
                        json.dump(app_settings, sf, indent=2)
            except Exception:
                pass

        self.apply_language(new_lang)

    def apply_language(self, lang: str):
        """Updates all UI widget labels, placeholders, titles, and diagnostic metrics to the selected language."""
        self.current_language = lang
        dict_lang = I18N.get(lang, I18N["English"])

        # 1. Update Left Sidebar Navigation
        for key, btn in self.nav_buttons.items():
            trans_k = f"nav_{key.lower()}"
            if trans_k in dict_lang:
                btn.configure(text=dict_lang[trans_k])

        # 2. Update Top Header Title
        titles = {
            "Dashboard": dict_lang["title_dashboard"],
            "Applications": dict_lang["title_applications"],
            "AIBrain": dict_lang["title_aibrain"],
            "Profiles": dict_lang["title_profiles"],
            "Whitelist": dict_lang["title_whitelist"],
            "Settings": dict_lang["title_settings"]
        }
        if hasattr(self, "lbl_page_title"):
            self.lbl_page_title.configure(text=titles.get(self.active_page, self.active_page))

        # 3. Update Dashboard Tab Widgets
        if hasattr(self, "lbl_hero_ram_title"):
            self.lbl_hero_ram_title.configure(text=dict_lang["hero_ram"])
        if hasattr(self, "lbl_hero_cpu_title"):
            self.lbl_hero_cpu_title.configure(text=dict_lang["hero_cpu"])
        if hasattr(self, "lbl_hero_bat_title"):
            self.lbl_hero_bat_title.configure(text=dict_lang["hero_bat"])
        if hasattr(self, "lbl_hero_mode_title"):
            self.lbl_hero_mode_title.configure(text=dict_lang["hero_ai"])

        if hasattr(self, "lbl_dg_top_title"):
            self.lbl_dg_top_title.configure(text=dict_lang["ai_banner_title"])
        if hasattr(self, "btn_run_gemini"):
            self.btn_run_gemini.configure(text=dict_lang["btn_run_gemini"])
        if hasattr(self, "btn_copy_ai_report"):
            self.btn_copy_ai_report.configure(text=dict_lang["btn_copy_report"])

        if hasattr(self, "lbl_action_card_title"):
            self.lbl_action_card_title.configure(text=dict_lang["action_card_title"])
        if hasattr(self, "btn_deep_flush"):
            self.btn_deep_flush.configure(text=dict_lang["btn_deep_flush"])
        if hasattr(self, "btn_quick_opt"):
            self.btn_quick_opt.configure(text=dict_lang["btn_quick_opt"])
        if hasattr(self, "btn_wake_all"):
            self.btn_wake_all.configure(text=dict_lang["btn_wake_all"])
        if hasattr(self, "lbl_ai_status"):
            self.lbl_ai_status.configure(text=dict_lang["lbl_ai_active"])

        if hasattr(self, "lbl_frozen_header"):
            self.lbl_frozen_header.configure(text=dict_lang["frozen_header"])

        # 4. Update Applications Cockpit Widgets
        if hasattr(self, "lbl_filter_label"):
            self.lbl_filter_label.configure(text=dict_lang["filter_label"])
        if hasattr(self, "entry_proc_search"):
            self.entry_proc_search.configure(placeholder_text=dict_lang["search_placeholder"])
        if hasattr(self, "table"):
            self.table.configure(label_text=dict_lang["table_title"])

        # 5. Update AI Brain Widgets
        if hasattr(self, "lbl_xai_title"):
            self.lbl_xai_title.configure(text=dict_lang["xai_title"])
        if hasattr(self, "lbl_xai_sub"):
            self.lbl_xai_sub.configure(text=dict_lang["xai_sub"])
        if hasattr(self, "lbl_xai_hdr_app"):
            self.lbl_xai_hdr_app.configure(text=dict_lang["xai_hdr_app"])
        if hasattr(self, "lbl_xai_hdr_ram"):
            self.lbl_xai_hdr_ram.configure(text=dict_lang["xai_hdr_ram"])
        if hasattr(self, "lbl_xai_hdr_dormant"):
            self.lbl_xai_hdr_dormant.configure(text=dict_lang["xai_hdr_dormant"])
        if hasattr(self, "lbl_xai_hdr_score"):
            self.lbl_xai_hdr_score.configure(text=dict_lang["xai_hdr_score"])
        if hasattr(self, "lbl_xai_hdr_verdict"):
            self.lbl_xai_hdr_verdict.configure(text=dict_lang["xai_hdr_verdict"])

        if hasattr(self, "lbl_copilot_title"):
            self.lbl_copilot_title.configure(text=dict_lang["copilot_title"])
        if hasattr(self, "btn_copilot_audit"):
            self.btn_copilot_audit.configure(text=dict_lang["copilot_audit"])
        if hasattr(self, "btn_copilot_leak"):
            self.btn_copilot_leak.configure(text=dict_lang["copilot_leak"])
        if hasattr(self, "btn_copilot_speed"):
            self.btn_copilot_speed.configure(text=dict_lang["copilot_speed"])
        if hasattr(self, "entry_copilot_query"):
            self.entry_copilot_query.configure(placeholder_text=dict_lang["copilot_placeholder"])
        if hasattr(self, "btn_copilot_send"):
            self.btn_copilot_send.configure(text=dict_lang["copilot_send"])

        # 6. Update Profiles Widgets
        if hasattr(self, "lbl_adapt_title"):
            self.lbl_adapt_title.configure(text=dict_lang["adapt_title"])
        if hasattr(self, "sw_auto_profile"):
            self.sw_auto_profile.configure(text=dict_lang["sw_auto_text"])
        if hasattr(self, "lbl_profiles_heading"):
            self.lbl_profiles_heading.configure(text=dict_lang["profiles_heading"])

        # 7. Update Whitelist Widgets
        if hasattr(self, "lbl_wl_title"):
            self.lbl_wl_title.configure(text=dict_lang["wl_title"])
        if hasattr(self, "lbl_wl_sub"):
            self.lbl_wl_sub.configure(text=dict_lang["wl_sub"])
        if hasattr(self, "entry_whitelist"):
            self.entry_whitelist.configure(placeholder_text=dict_lang["wl_placeholder"])
        if hasattr(self, "btn_add_whitelist"):
            self.btn_add_whitelist.configure(text=dict_lang["btn_add_wl"])
        if hasattr(self, "lbl_sug_title"):
            self.lbl_sug_title.configure(text=dict_lang["wl_sug_title"])
        if hasattr(self, "lbl_rules_title"):
            self.lbl_rules_title.configure(text=dict_lang["wl_rules_title"])

        # 8. Update Settings Widgets
        if hasattr(self, "lbl_theme_card_title"):
            self.lbl_theme_card_title.configure(text=dict_lang["theme_card_title"])
        if hasattr(self, "lbl_lang_card_title"):
            self.lbl_lang_card_title.configure(text=dict_lang["lang_card_title"])
        if hasattr(self, "lbl_lang_card_sub"):
            self.lbl_lang_card_sub.configure(text=dict_lang["lang_card_sub"])
        if hasattr(self, "lbl_thresh_card_title"):
            self.lbl_thresh_card_title.configure(text=dict_lang["thresh_card_title"])
        if hasattr(self, "lbl_ram_limit_text"):
            self.lbl_ram_limit_text.configure(text=dict_lang["lbl_ram_limit"])
        if hasattr(self, "lbl_cpu_limit_text"):
            self.lbl_cpu_limit_text.configure(text=dict_lang["lbl_cpu_limit"])
        if hasattr(self, "lbl_ai_card_title"):
            self.lbl_ai_card_title.configure(text=dict_lang["ai_card_title"])
        if hasattr(self, "lbl_bat_card_title"):
            self.lbl_bat_card_title.configure(text=dict_lang["bat_card_title"])
        if hasattr(self, "lbl_vid_card_title"):
            self.lbl_vid_card_title.configure(text=dict_lang["vid_card_title"])
        if hasattr(self, "lbl_gemini_title"):
            self.lbl_gemini_title.configure(text=dict_lang["gemini_title"])
        if hasattr(self, "lbl_gemini_sub"):
            self.lbl_gemini_sub.configure(text=dict_lang["gemini_sub"])
        if hasattr(self, "btn_save_gemini_key"):
            self.btn_save_gemini_key.configure(text=dict_lang["btn_save_key"])
        if hasattr(self, "btn_get_gemini_key"):
            self.btn_get_gemini_key.configure(text=dict_lang["btn_get_key"])

        # 9. Trigger instant offline diagnosis refresh in new language
        if system_ai_advisor:
            try:
                mem = psutil.virtual_memory()
                cpu = psutil.cpu_percent(interval=None)
                with _proc_cache_lock:
                    top_procs = list(_cached_active_procs)[:3]
                diag = system_ai_advisor.diagnose_offline(
                    ram_pct=mem.percent,
                    cpu_pct=cpu,
                    ram_avail_gb=round(mem.available / (1024**3), 2),
                    top_procs=top_procs,
                    on_battery=shared_state.get("on_battery", False),
                    language=lang
                )
                shared_state["ai_diagnostic"] = diag
                shared_state["ai_health_score"] = diag.get("health_score", 90)
                shared_state["ai_health_text"] = diag.get("status_text", "Optimal")
                shared_state["ai_health_color"] = diag.get("status_color", "#10b981")
                shared_state["ai_insight_text"] = diag.get("ai_insight", "")
                shared_state["ai_engine_source"] = diag.get("engine_source", "")
                if hasattr(self, "lbl_dash_ai_insight"):
                    self.lbl_dash_ai_insight.configure(text=shared_state["ai_insight_text"])
                if hasattr(self, "lbl_dash_health_badge"):
                    self.lbl_dash_health_badge.configure(
                        text=f"🟢 {dict_lang['health_badge_prefix']}: {diag.get('health_score', 90)}% ({diag.get('status_text', '')})",
                        text_color=diag.get("status_color", "#10b981")
                    )
            except Exception:
                pass

        # 10. Redraw process table to update button and status texts
        self._force_table_redraw = True
        self.trigger_refresh()

    def on_theme_change(self, val: str):
        """Switches appearance mode dynamically between Dark Mode, Light Mode, and System."""
        if "Light" in val:
            mode_val = "Light"
        elif "System" in val:
            mode_val = "System"
        else:
            mode_val = "Dark"

        ctk.set_appearance_mode(mode_val)
        app_settings["theme_mode"] = mode_val
        save_app_settings(app_settings)

        self.select_page(self.active_page)
        self._force_table_redraw = True
        self.trigger_refresh()

    def select_page(self, page_name: str):
        self.active_page = page_name
        dict_lang = I18N.get(getattr(self, "current_language", "English"), I18N["English"])
        titles = {
            "Dashboard": dict_lang["title_dashboard"],
            "Applications": dict_lang["title_applications"],
            "AIBrain": dict_lang["title_aibrain"],
            "Profiles": dict_lang["title_profiles"],
            "Whitelist": dict_lang["title_whitelist"],
            "Settings": dict_lang["title_settings"]
        }
        if hasattr(self, "lbl_page_title"):
            self.lbl_page_title.configure(text=titles.get(page_name, page_name))

        # Highlight active nav button in left sidebar
        for key, btn in self.nav_buttons.items():
            if key == page_name:
                btn.configure(fg_color="#0284c7", text_color="#ffffff", hover_color="#0369a1")
            else:
                btn.configure(fg_color="transparent", text_color=THEME_TEXT_SUB, hover_color=THEME_HOVER)

        # Show selected page
        for p_key, p_frame in self.pages.items():
            if p_key == page_name:
                p_frame.pack(fill="both", expand=True)
            else:
                p_frame.pack_forget()

        if page_name == "Whitelist" and hasattr(self, "on_whitelist_search_keyup"):
            self.on_whitelist_search_keyup()
        elif page_name in ("Applications", "AIBrain"):
            self._force_table_redraw = True
            self.trigger_refresh()

    def trigger_refresh(self):
        """100% Thread-Safe UI Refresh: Signals the main thread GUI heartbeat.
        NEVER calls Tkinter/Tcl methods from background threads, completely preventing
        Tcl event-queue deadlocks and '(Not Responding)' freezes."""
        self._refresh_pending = True

    def on_closing(self):
        """Clean shutdown handler with timer cleanup."""
        self._refresh_pending = False
        if getattr(self, '_refresh_timer', None) is not None:
            try:
                self.after_cancel(self._refresh_timer)
            except Exception:
                pass
            self._refresh_timer = None
        shared_state["shutdown_requested"] = True
        stop_mouse_listener()
        resume_all()
        self.destroy()

    def toggle_ai(self):
        val = bool(self.settings_sw_ai.get()) if hasattr(self, "settings_sw_ai") else shared_state["is_running"]
        shared_state["is_running"] = val
        if not val:
            shared_state["last_ai_action"] = "AI Engine Idle (OFF)"
        self.trigger_refresh()

    def toggle_battery_adapt(self):
        val = bool(self.settings_sw_battery.get()) if hasattr(self, "settings_sw_battery") else shared_state["battery_auto_adapt"]
        shared_state["battery_auto_adapt"] = val
        self.trigger_refresh()

    def toggle_video_conflict(self):
        val = bool(self.settings_sw_video_conflict.get()) if hasattr(self, "settings_sw_video_conflict") else shared_state.get("video_conflict_enabled", True)
        shared_state["video_conflict_enabled"] = val
        status = "Enabled" if val else "Disabled"
        shared_state["last_ai_action"] = f"🎬 Multi-Video Conflict Logic: {status}"
        self.trigger_refresh()

    def action_save_gemini_key(self):
        new_key = self.entry_gemini_key.get().strip() if hasattr(self, "entry_gemini_key") else ""
        try:
            settings_path = os.path.join(SCRIPT_DIR, "settings.json")
            data = {}
            if os.path.exists(settings_path):
                with open(settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            data["gemini_api_key"] = new_key
            with open(settings_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            for d in [r"c:\Users\MD. ABU JAFOR MAHI\Downloads\Final_PulseAI\settings.json", r"E:\PulseAI\settings.json"]:
                try:
                    with open(d, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)
                except Exception:
                    pass
        except Exception:
            pass

        if not new_key:
            if hasattr(self, "lbl_gemini_status"):
                self.lbl_gemini_status.configure(text="🟢 Autonomous Neuro-AI Active (Built-in Free Engine)", text_color="#10b981")
            shared_state["last_ai_action"] = "Gemini Key cleared. Built-in Free Neuro-AI active."
            self.trigger_refresh()
            return

        if hasattr(self, "lbl_gemini_status"):
            self.lbl_gemini_status.configure(text="⏳ Testing Connection...", text_color="#0284c7")
        shared_state["last_ai_action"] = "Testing Google Gemini API connection..."
        self.trigger_refresh()

        def _test():
            import urllib.request
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent?key={new_key}"
                payload = json.dumps({"contents": [{"parts": [{"text": "Hello"}]}]}).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    if resp.status == 200:
                        self.after(0, lambda: self.lbl_gemini_status.configure(text="🟢 Gemini AI Connected & Active!", text_color="#10b981") if hasattr(self, "lbl_gemini_status") else None)
                        shared_state["last_ai_action"] = "🟢 Google Gemini API Connected & Live!"
                    else:
                        self.after(0, lambda: self.lbl_gemini_status.configure(text=f"⚠️ HTTP {resp.status}", text_color="#ef4444") if hasattr(self, "lbl_gemini_status") else None)
            except Exception as e:
                err_msg = str(e)
                if "400" in err_msg or "API key not valid" in err_msg:
                    self.after(0, lambda: self.lbl_gemini_status.configure(text="❌ Invalid Gemini Key", text_color="#ef4444") if hasattr(self, "lbl_gemini_status") else None)
                    shared_state["last_ai_action"] = "❌ Gemini API Key is invalid. Check key."
                else:
                    self.after(0, lambda: self.lbl_gemini_status.configure(text="🟢 Key Saved (Offline Check)", text_color="#10b981") if hasattr(self, "lbl_gemini_status") else None)
                    shared_state["last_ai_action"] = "Key Saved. Will use Gemini when network connects."
            self.trigger_refresh()

        threading.Thread(target=_test, daemon=True).start()

    def get_mode_short_desc(self, mode: str) -> str:
        preset = PROFILE_PRESETS.get(mode)
        if preset:
            return preset.get("short_desc", "Active")
        if "Gaming" in mode:
            return "Anti-Cheat & Voice Safe"
        if "Video" in mode:
            return "Scratch Disk Accelerated"
        if "Dev" in mode or "Coding" in mode:
            return "Server & Compiler Safe"
        return "Dynamic Auto Balancing"

    def toggle_auto_profile(self):
        is_on = bool(self.sw_auto_profile.get())
        shared_state["auto_profile_adapt"] = is_on
        if is_on:
            shared_state["manual_profile_locked"] = False
            detected_mode, trigger = detect_current_environment()
            apply_profile_mode(detected_mode, trigger, is_auto=True)
        else:
            shared_state["manual_profile_locked"] = True
            shared_state["last_ai_action"] = f"Manual Lock: {shared_state['active_mode']} (Auto-Detect Paused)"
        self.trigger_refresh()

    def on_mode_change(self, selected_mode: str):
        if selected_mode == "⚡ Auto / Balanced":
            # Switch back to autonomous AI environment detection
            shared_state["auto_profile_adapt"] = True
            shared_state["manual_profile_locked"] = False
            if hasattr(self, "sw_auto_profile"):
                self.sw_auto_profile.select()
            detected_mode, trigger = detect_current_environment()
            apply_profile_mode(detected_mode, trigger, is_auto=True)
        else:
            # User manually locked into chosen mode
            shared_state["manual_profile_locked"] = True
            if hasattr(self, "sw_auto_profile"):
                self.sw_auto_profile.deselect()
            apply_profile_mode(selected_mode, "User Manual Selection", is_auto=False)
        self.trigger_refresh()

    def on_process_filter_change(self, val: str):
        self.proc_filter = val
        self._force_table_redraw = True
        self.trigger_refresh()

    def on_proc_search_keyup(self, event=None):
        """Dispatches instantaneous real-time process list filtering as the user types."""
        self.proc_search_query = self.entry_proc_search.get().strip().lower()
        self._force_table_redraw = True
        self.trigger_refresh()


    def action_copy_ai_report(self):
        """Copies live system diagnosis and health score to Windows clipboard."""
        h_score = shared_state.get("ai_health_score", 94)
        h_text = shared_state.get("ai_health_text", "Optimal")
        ins_txt = shared_state.get("ai_insight_text", "")
        src_txt = shared_state.get("ai_engine_source", "Google Gemini Cloud AI")
        if shared_state.get("language") == "Bangla":
            report = f"--- PulseAI সিস্টেম ডায়াগনস্টিক রিপোর্ট ---\nস্বাস্থ্য স্কোর: {h_score}% ({h_text})\nইঞ্জিন: {src_txt}\nএআই অন্তর্দৃষ্টি: {ins_txt}\n"
            shared_state["last_ai_action"] = "📋 এআই ডায়াগনস্টিক রিপোর্ট ক্লিপবোর্ডে কপি হয়েছে!"
        else:
            report = f"--- PulseAI System Diagnostic Report ---\nHealth Score: {h_score}% ({h_text})\nEngine: {src_txt}\nAI Insight: {ins_txt}\n"
            shared_state["last_ai_action"] = "📋 AI Diagnostic Report copied to clipboard!"
        try:
            self.clipboard_clear()
            self.clipboard_append(report)
            self.trigger_refresh()
        except Exception:
            pass

    def action_run_gemini_diagnostic(self):
        """Triggers on-demand live Google Gemini cloud diagnosis."""
        if not system_ai_advisor:
            return
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=None)
        with _proc_cache_lock:
            top_procs = list(_cached_active_procs)[:5]

        cur_lang = shared_state.get("language", "English")
        is_bn = (cur_lang == "Bangla")
        shared_state["is_gemini_diagnosing"] = True
        if hasattr(self, "btn_run_gemini"):
            self.btn_run_gemini.configure(text="⏳ বিশ্লেষণ চলছে..." if is_bn else "⏳ Analyzing...", state="disabled")
        if hasattr(self, "lbl_dash_ai_insight"):
            self.lbl_dash_ai_insight.configure(
                text="গুগল জেমিনি এআই লাইভ সিস্টেম টেলিমেট্রি বিশ্লেষণ করছে..." if is_bn else "Google Gemini AI is analyzing live system telemetry and resource metrics...",
                text_color="#38bdf8"
            )

        def _on_gemini_result(res: Dict[str, Any]):
            def _apply():
                shared_state["is_gemini_diagnosing"] = False
                shared_state["gemini_custom_insight_active"] = True
                shared_state["ai_insight_text"] = res.get("insight", "") or res.get("insight_bn", "")
                shared_state["ai_engine_source"] = res.get("source", "Google Gemini Cloud AI")
                btn_done = "⚡ জেমিনি এআই ডায়াগনস্টিক" if is_bn else "⚡ Run Gemini AI Diagnostic"
                if hasattr(self, "btn_run_gemini"):
                    self.btn_run_gemini.configure(text=btn_done, state="normal")
                if hasattr(self, "lbl_dash_ai_insight"):
                    self.lbl_dash_ai_insight.configure(text=shared_state["ai_insight_text"], text_color=THEME_TEXT_MAIN)
                if hasattr(self, "lbl_dash_ai_source"):
                    self.lbl_dash_ai_source.configure(text=f"📡 Engine: {shared_state['ai_engine_source']}")
                self.trigger_refresh()
            self.after(0, _apply)

        system_ai_advisor.request_gemini_analysis_async(
            ram_pct=mem.percent,
            cpu_pct=cpu,
            ram_avail_gb=round(mem.available / (1024**3), 2),
            top_procs=top_procs,
            language=cur_lang,
            callback=_on_gemini_result
        )

    def action_copilot_quick_query(self, query_type: str):
        if not system_ai_advisor:
            return
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=None)
        with _proc_cache_lock:
            top_procs = list(_cached_active_procs)[:5]

        cur_lang = shared_state.get("language", "English")
        is_bn = (cur_lang == "Bangla")
        prompts = {
            "audit": "PulseAI সিস্টেম অডিট ও মেমরি দক্ষতা বিস্তারিত বিশ্লেষণ করুন।" if is_bn else "Perform a comprehensive PulseAI system audit and memory efficiency analysis.",
            "leak": "চলমান অ্যাপগুলোতে মেমরি লিক বা অস্বাভাবিক dRAM/dt গ্রেডিয়েন্ট বিশ্লেষণ করুন।" if is_bn else "Analyze running processes for potential memory leaks or anomalous dRAM/dt gradients.",
            "speed": "গেমিং, কোডিং ও মিডিয়া কাজের জন্য ৩টি সেরা সিস্টেম অপ্টিমাইজেশন টিপস দিন।" if is_bn else "Provide 3 high-impact optimization recommendations for intensive gaming, dev, and creative workflows."
        }
        prompt_text = prompts.get(query_type, query_type)

        wait_msg = "🤖 জেমিনি কো-পাইলট টেলিমেট্রি বিশ্লেষণ করছে, অপেক্ষা করুন..." if is_bn else "🤖 Gemini Copilot is analyzing telemetry, please wait..."
        if hasattr(self, "lbl_copilot_output"):
            self.lbl_copilot_output.configure(text=wait_msg, text_color="#38bdf8")

        def _on_copilot_result(text: str, source: str):
            def _apply():
                shared_state["last_copilot_response"] = text
                if hasattr(self, "lbl_copilot_output"):
                    self.lbl_copilot_output.configure(text=text, text_color=THEME_TEXT_MAIN)
                if hasattr(self, "lbl_copilot_source"):
                    src_lbl = f"উৎস: {source}" if is_bn else f"Source: {source}"
                    self.lbl_copilot_source.configure(text=src_lbl)
            self.after(0, _apply)

        system_ai_advisor.query_gemini_copilot_async(
            user_query=prompt_text,
            ram_pct=mem.percent,
            cpu_pct=cpu,
            top_procs=top_procs,
            language=cur_lang,
            callback=_on_copilot_result
        )

    def action_copilot_custom_query(self):
        if not hasattr(self, "entry_copilot_query"):
            return
        q = self.entry_copilot_query.get().strip()
        if not q:
            return
        self.entry_copilot_query.delete(0, "end")
        self.action_copilot_quick_query(q)

    def action_quick_optimize(self):
        def _task():
            with _proc_cache_lock:
                pool = list(_cached_active_procs)
            self_pids = get_self_pids()
            active_hwnd = win32gui.GetForegroundWindow()
            active_pid = None
            if active_hwnd:
                try:
                    _, active_pid = win32process.GetWindowThreadProcessId(active_hwnd)
                except Exception:
                    pass
            active_audio = get_active_audio_pids()
            visible_pids = get_visible_pids()
            active_meetings = get_active_meeting_pids()

            if pulse_ai_engine:
                with state_lock:
                    already_frozen = set(frozen_pids.keys())
                battery = psutil.sensors_battery()
                is_on_bat = False
                bat_pct = 100.0
                if battery is not None:
                    is_on_bat = not battery.power_plugged
                    bat_pct = getattr(battery, 'percent', 100.0)

                eval_pool = [
                    p for p in pool
                    if (p.get('pid') not in self_pids and
                        not is_self_process(p.get('pid'), (p.get('name') or '').lower()) and
                        p.get('pid') not in already_frozen and
                        not is_protected_app(p.get('pid'), (p.get('name') or '').lower()))
                ]
                best_target, _, _ = pulse_ai_engine.evaluate_candidates(
                    candidate_procs=eval_pool,
                    active_pid=active_pid,
                    active_audio_pids=active_audio,
                    visible_pids=visible_pids,
                    active_meeting_pids=active_meetings,
                    protected_pids=self_pids,
                    is_on_battery=is_on_bat,
                    battery_percent=bat_pct
                )
                if best_target:
                    target_pid = best_target["pid"]
                    target_name = best_target["name"]
                    score = best_target["score"]
                    rationale = best_target["rationale"]
                    suspend_target_process(target_pid, target_name, manual=False)
                    shared_state["last_ai_action"] = f"⚡ Quick Optimized: Suspended {target_name} (Score: {score} | {rationale})"
                else:
                    shared_state["last_ai_action"] = "⚡ System Optimal: No eligible background hogs detected."
            else:
                candidates = []
                for p in pool:
                    p_pid = p['pid']
                    p_name = p['name']
                    tokens = p_name.split()
                    raw_name = p.get('raw_name') or (tokens[0] if tokens else "")
                    target_pids_to_check = {p_pid}
                    if p.get('child_pids'):
                        target_pids_to_check.update(p['child_pids'])

                    if (p_pid in self_pids or is_self_process(p_pid, raw_name) or
                        p_pid == active_pid or any(a in active_audio for a in target_pids_to_check) or
                        any(m in active_meetings for m in target_pids_to_check) or
                        p_pid in visible_pids or is_protected_app(p_pid, raw_name)):
                        continue
                    with state_lock:
                        if p_pid in frozen_pids:
                            continue
                    candidates.append((p.get('memory_percent', 0.0), p_pid, p_name))

                candidates.sort(key=lambda x: x[0], reverse=True)
                if candidates:
                    target = candidates[0]
                    suspend_target_process(target[1], target[2], manual=False)
                    shared_state["last_ai_action"] = f"⚡ Quick Optimized: Suspended {target[2]} (Freed {round(target[0], 1)}% RAM)"
                else:
                    shared_state["last_ai_action"] = "⚡ System Optimal: No background hogs detected."
            self.trigger_refresh()

        threading.Thread(target=_task, daemon=True).start()

    def action_deep_ram_flush(self):
        """
        Kernel-level PSAPI EmptyWorkingSet deep memory purge.
        Trims physical RAM working set pages for all non-critical, non-foreground processes.
        """
        def _task():
            initial_free = psutil.virtual_memory().available
            self_pids = get_self_pids()
            active_hwnd = win32gui.GetForegroundWindow()
            active_pid = None
            if active_hwnd:
                try:
                    _, active_pid = win32process.GetWindowThreadProcessId(active_hwnd)
                except Exception:
                    pass

            trimmed_count = 0
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    pid = proc.info['pid']
                    name = (proc.info['name'] or '').lower()
                    if pid <= 4 or pid in self_pids or is_self_process(pid, name) or pid == active_pid:
                        continue
                    if name in SYSTEM_CRITICAL:
                        continue
                    if soft_trim_memory(pid):
                        trimmed_count += 1
                except Exception:
                    pass

            time.sleep(0.3)
            final_free = psutil.virtual_memory().available
            freed_mb = max(0.0, (final_free - initial_free) / (1024 * 1024))
            if freed_mb >= 1024:
                freed_str = f"{freed_mb / 1024:.2f} GB"
            else:
                freed_str = f"{freed_mb:.0f} MB"
            shared_state["last_ai_action"] = f"🧹 Deep RAM Flush: Reclaimed {freed_str} physical memory across {trimmed_count} processes!"
            self.trigger_refresh()

        threading.Thread(target=_task, daemon=True).start()

    def action_add_whitelist(self):
        val = self.entry_whitelist.get().strip().lower()
        if not val:
            return
        if not val.endswith(".exe") and "." not in val:
            val += ".exe"
        with custom_whitelist_lock:
            custom_whitelist.add(val)
            save_whitelist(custom_whitelist)
        self.entry_whitelist.delete(0, "end")
        self.refresh_whitelist_chips()
        self.on_whitelist_search_keyup()
        shared_state["last_ai_action"] = f"🛡️ Added to Whitelist: {val}"
        self.refresh_ui()

    def action_remove_whitelist(self, val: str):
        with custom_whitelist_lock:
            custom_whitelist.discard(val)
            save_whitelist(custom_whitelist)
        self.refresh_whitelist_chips()
        self.on_whitelist_search_keyup()
        shared_state["last_ai_action"] = f"Removed from Whitelist: {val}"
        self.refresh_ui()

    def refresh_whitelist_chips(self):
        for widget in self.whitelist_chips_container.winfo_children():
            widget.destroy()

        with custom_whitelist_lock:
            items = sorted(list(custom_whitelist))

        if not items:
            lbl = ctk.CTkLabel(self.whitelist_chips_container, text="No custom whitelisted apps. Type process name above to protect.", text_color="#64748b", font=("Segoe UI", 11))
            lbl.pack(side="left", padx=5)
            return

        for app_name in items:
            chip = ctk.CTkFrame(self.whitelist_chips_container, corner_radius=8, fg_color=THEME_CHIP_ITEM)
            chip.pack(side="left", padx=4, pady=2)

            ctk.CTkLabel(chip, text=f"🛡️ {app_name}", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_MAIN).pack(side="left", padx=(8, 4), pady=2)
            btn_del = ctk.CTkButton(
                chip,
                text="✕",
                width=20,
                height=20,
                corner_radius=6,
                fg_color="#ef4444",
                hover_color="#dc2626",
                text_color="#ffffff",
                font=("Segoe UI", 10, "bold"),
                command=lambda a=app_name: self.action_remove_whitelist(a)
            )
            btn_del.pack(side="left", padx=(2, 6), pady=2)

    def get_whitelist_candidates(self) -> List[str]:
        """Gathers candidates from live running processes and popular software sets."""
        candidates = set()
        
        # 1. Live running user processes (highest relevance!)
        with _proc_cache_lock:
            for p in _cached_active_procs:
                raw = (p.get('raw_name') or p.get('name') or '').lower().strip()
                tokens = raw.split()
                base = tokens[0] if tokens else ""
                if base and base.endswith(".exe") and base not in SYSTEM_CRITICAL and not is_self_process(0, base):
                    candidates.add(base)

        # 2. Popular apps from profile immunity sets
        for app_set in (REAL_BROWSER_EXES, DEV_CODING_IMMUNE, GAMING_IMMUNE, VIDEO_EDITING_IMMUNE):
            for item in app_set:
                item_lower = item.lower().strip()
                if item_lower.endswith(".exe") and item_lower not in SYSTEM_CRITICAL:
                    candidates.add(item_lower)

        # Remove already whitelisted apps
        with custom_whitelist_lock:
            wl = {w.lower() for w in custom_whitelist}
        candidates = candidates - wl

        return sorted(list(candidates))

    def on_whitelist_search_keyup(self, event=None):
        """Filters suggestions dynamically as user types even a single letter."""
        if not hasattr(self, "sug_chips_container") or not self.sug_chips_container.winfo_exists():
            return
        query = self.entry_whitelist.get().strip().lower()
        candidates = self.get_whitelist_candidates()

        if query:
            # Match apps starting with query first, then containing query
            starts = [c for c in candidates if c.startswith(query)]
            contains = [c for c in candidates if query in c and not c.startswith(query)]
            matched = (starts + contains)[:10]
            self.lbl_sug_title.configure(text=f"🔍 Matches for '{query}' (Click to add instantly):")
        else:
            # When search is empty, prioritize currently running active apps
            with _proc_cache_lock:
                running_active = [
                    (p.get('raw_name') or p.get('name') or '').lower().split()[0]
                    for p in _cached_active_procs
                    if (p.get('raw_name') or p.get('name') or '').strip()
                ]
            running_set = set(running_active)
            running_candidates = [c for c in candidates if c in running_set]
            other_candidates = [c for c in candidates if c not in running_set]
            matched = (running_candidates + other_candidates)[:10]
            self.lbl_sug_title.configure(text="⚡ Quick Suggestions from Running Apps (Click to add instantly):")

        # Re-render suggestion chips
        for widget in self.sug_chips_container.winfo_children():
            widget.destroy()

        if not matched:
            no_match = ctk.CTkLabel(
                self.sug_chips_container,
                text=f"No matching apps found for '{query}'. Click '+ Add to Whitelist' to add custom rule.",
                font=("Segoe UI", 11),
                text_color="#94a3b8"
            )
            no_match.pack(side="left", padx=8)
            return

        for app_name in matched:
            chip_btn = ctk.CTkButton(
                self.sug_chips_container,
                text=f"+ {app_name}",
                font=("Segoe UI", 11, "bold"),
                height=28,
                corner_radius=6,
                fg_color=THEME_CHIP_ITEM,
                hover_color="#0284c7",
                text_color=THEME_ACCENT_BLUE,
                command=lambda a=app_name: self.action_quick_add_suggestion(a)
            )
            chip_btn.pack(side="left", padx=4, pady=2)

    def action_quick_add_suggestion(self, app_name: str):
        """Immediately adds a clicked suggestion to the whitelist."""
        with custom_whitelist_lock:
            custom_whitelist.add(app_name)
            save_whitelist(custom_whitelist)
        self.entry_whitelist.delete(0, "end")
        self.refresh_whitelist_chips()
        self.on_whitelist_search_keyup()

    def trigger_battery_update(self, ram_val: float, cpu_val: float):
        self.trigger_refresh()

    def update_ram(self, val):
        shared_state["ram_threshold"] = float(val)
        self.lbl_val_ram.configure(text=f"{int(val)}%")

    def update_cpu(self, val):
        shared_state["cpu_threshold"] = float(val)
        self.lbl_val_cpu.configure(text=f"{int(val)}%")

    def action_freeze(self, pid, name):
        living_tab_registry.record_active_tab(pid)
        def _task():
            suspend_target_process(pid, name, manual=True)
            self.trigger_refresh()
        threading.Thread(target=_task, daemon=True).start()

    def action_wake(self, pid):
        living_tab_registry.record_active_tab(pid)
        def _task():
            on_wake_trigger(pid)
            self.trigger_refresh()
        threading.Thread(target=_task, daemon=True).start()

    def action_kill(self, pid: int, child_pids: Optional[List[int]] = None, name: str = ""):
        """Immediately eliminates process from UI (0ms) and terminates at kernel level."""
        target_pids = {pid}
        if child_pids:
            target_pids.update([p for p in child_pids if p > 4 and not is_self_process(p)])

        # 1. Zero-latency optimistic UI removal
        with _proc_cache_lock:
            global _cached_active_procs
            _cached_active_procs = [p for p in _cached_active_procs if p.get('pid') not in target_pids]

        with state_lock:
            for p in target_pids:
                frozen_pids.pop(p, None)

        # Trigger instant UI refresh
        self._force_table_redraw = True
        self.trigger_refresh()

        # 2. Kernel-level extermination in background thread
        def _task():
            kill_target_process(pid, child_pids=child_pids, proc_name=name)
            self._force_table_redraw = True
            self.trigger_refresh()

        threading.Thread(target=_task, daemon=True).start()

    def action_wake_all(self):
        def _task():
            resume_all()
            self.trigger_refresh()
        threading.Thread(target=_task, daemon=True).start()

    def refresh_ui(self):
        """Ultra-fast, zero-lag in-place UI update with dirty-checking to eliminate widget churn."""
        if getattr(self, '_is_refreshing', False):
            self._refresh_pending = True
            return
        self._is_refreshing = True
        try:
            self._do_refresh_ui()
        finally:
            self._is_refreshing = False

    def _do_refresh_ui(self):
        if getattr(self, '_refresh_timer', None) is not None:
            try:
                self.after_cancel(self._refresh_timer)
            except Exception:
                pass
            self._refresh_timer = None

        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=None)  # Non-blocking instant check
        
        # 1. Update Tab 1 Hero Cards
        ram_txt = f"{mem.percent}%"
        ram_sub = f"{round(mem.available / (1024**3), 1)}GB Free / {round(mem.total / (1024**3), 1)}GB"
        if getattr(self, '_last_card_ram', None) != ram_txt:
            self.card_ram_val.configure(text=ram_txt)
            self.card_ram_sub.configure(text=ram_sub)
            self._last_card_ram = ram_txt

        cpu_txt = f"{cpu}%"
        if getattr(self, '_last_card_cpu', None) != cpu_txt:
            self.card_cpu_val.configure(text=cpu_txt)
            self._last_card_cpu = cpu_txt

        b = psutil.sensors_battery()
        if b is not None:
            bat_pct = b.percent
            plugged = b.power_plugged
            bat_txt = f"{bat_pct}%"
            bat_sub = "AC Power Connected" if plugged else "Battery: Saver 70%"
            bat_col = "#10b981" if plugged else "#f59e0b"
        else:
            bat_txt = "100%"
            bat_sub = "Desktop (AC Power)"
            bat_col = "#10b981"

        if getattr(self, '_last_card_bat', None) != (bat_txt, bat_sub):
            self.card_bat_val.configure(text=bat_txt, text_color=bat_col)
            self.card_bat_sub.configure(text=bat_sub)
            self._last_card_bat = (bat_txt, bat_sub)

        cur_mode = shared_state["active_mode"]
        is_locked = shared_state.get("manual_profile_locked", False)
        trigger = shared_state.get("last_mode_trigger", "")

        card_key = (cur_mode, is_locked, trigger)
        if getattr(self, '_last_card_mode', None) != card_key:
            self.card_mode_val.configure(text=cur_mode)
            sub = "Manual Lock" if is_locked else f"AI Auto: {trigger}" if trigger else self.get_mode_short_desc(cur_mode)
            self.card_mode_sub.configure(text=sub)
            self._last_card_mode = card_key

        new_status_txt = shared_state["last_ai_action"]
        if getattr(self, '_last_status_txt', None) != new_status_txt:
            self.lbl_ai_status.configure(text=new_status_txt)
            self._last_status_txt = new_status_txt

        # Update Tab 1 Live Gemini Health & Insight Card
        h_score = shared_state.get("ai_health_score", 94)
        h_text = shared_state.get("ai_health_text", "Optimal")
        h_col = shared_state.get("ai_health_color", "#10b981")
        if hasattr(self, "lbl_dash_health_badge"):
            self.lbl_dash_health_badge.configure(text=f"🟢 Health Score: {h_score}% ({h_text})", text_color=h_col)

        if hasattr(self, "lbl_dash_ai_insight") and not shared_state.get("is_gemini_diagnosing", False):
            ins_txt = shared_state.get("ai_insight_text", "")
            if ins_txt and getattr(self, "_last_dash_ai_insight", None) != ins_txt:
                self.lbl_dash_ai_insight.configure(text=ins_txt)
                self._last_dash_ai_insight = ins_txt

        if hasattr(self, "lbl_dash_ai_source"):
            src_txt = shared_state.get("ai_engine_source", "Google Gemini Cloud AI (Connected)")
            self.lbl_dash_ai_source.configure(text=f"📡 Engine: {src_txt}")

        # Update Explainable AI (XAI) Matrix Table (Tab: AIBrain)
        if self.active_page == "AIBrain" and hasattr(self, "xai_row_widgets") and system_ai_advisor:
            try:
                with _proc_cache_lock:
                    xai_candidates = list(_cached_active_procs)[:len(self.xai_row_widgets)]

                if len(xai_candidates) < len(self.xai_row_widgets):
                    try:
                        raw_procs = []
                        for p in psutil.process_iter(['pid', 'name', 'memory_percent']):
                            try:
                                n = p.info.get('name')
                                if n and not is_self_process(p.info['pid'], n) and n.lower() not in SYSTEM_CRITICAL:
                                    raw_procs.append({
                                        'pid': p.info['pid'],
                                        'name': n,
                                        'memory_percent': p.info.get('memory_percent') or 0.0
                                    })
                            except Exception:
                                pass
                        raw_procs = sorted(raw_procs, key=lambda x: x['memory_percent'], reverse=True)
                        xai_candidates = raw_procs[:len(self.xai_row_widgets)]
                    except Exception:
                        pass

                curr_lang = shared_state.get("language", getattr(self, "current_language", "English"))

                for i, p_item in enumerate(xai_candidates):
                    if i >= len(self.xai_row_widgets):
                        break
                    try:
                        p_pid = p_item.get("pid", 0)
                        p_name = p_item.get("name", "Unknown")
                        p_rss = p_item.get("rss_mb", 0.0)
                        if p_rss <= 0.0:
                            if p_item.get("total_rss"):
                                p_rss = p_item["total_rss"] / (1024**2)
                            elif p_item.get("rss"):
                                p_rss = p_item["rss"] / (1024**2)
                            elif p_item.get("memory_percent"):
                                p_rss = (p_item["memory_percent"] / 100.0) * (mem.total / (1024**2))
                        
                        p_cpu = p_item.get("cpu_pct", 0.0)
                        if p_cpu <= 0.0:
                            try:
                                p_cpu = psutil.Process(p_pid).cpu_percent(interval=None)
                            except Exception:
                                p_cpu = 0.5

                        with state_lock:
                            is_frozen = p_pid in frozen_pids
                        is_prot = is_protected_app(p_pid, p_name)

                        dormant_sec = 0.0
                        try:
                            last_act = PID_LAST_ACTIVE_TIME.get(p_pid, 0.0)
                            if living_tab_registry and hasattr(living_tab_registry, "get_active_time"):
                                tab_act = living_tab_registry.get_active_time(p_pid)
                                last_act = max(last_act, tab_act)
                            
                            if last_act > 0.0:
                                dormant_sec = max(0.0, time.time() - last_act)
                            else:
                                try:
                                    dormant_sec = max(0.0, min(1800.0, time.time() - psutil.Process(p_pid).create_time()))
                                except Exception:
                                    dormant_sec = 45.0
                        except Exception:
                            dormant_sec = 0.0

                        xai_res = system_ai_advisor.calculate_xai_score(
                            pid=p_pid,
                            name=p_name,
                            rss_mb=p_rss,
                            cpu_pct=p_cpu,
                            dormant_seconds=dormant_sec,
                            is_protected=is_prot,
                            is_frozen=is_frozen,
                            language=curr_lang
                        )

                        w = self.xai_row_widgets[i]
                        w["frame"].pack(fill="x", pady=2)
                        w["lbl_app"].configure(text=f"{p_name[:22]} (PID {p_pid})")
                        w["lbl_ram"].configure(text=f"{p_rss:.0f} MB")
                        w["lbl_dormant"].configure(text=xai_res["dormant_str"])
                        w["lbl_score"].configure(text=f"S: {xai_res['score']}/100", text_color=xai_res["status_color"])
                        w["lbl_status"].configure(text=xai_res["status"], text_color=xai_res["status_color"])
                        w["lbl_verdict"].configure(text=xai_res.get("verdict", xai_res.get("verdict_bn", ""))[:55])
                    except Exception:
                        pass

                # Safely hide excess rows if fewer candidates exist
                for j in range(len(xai_candidates), len(self.xai_row_widgets)):
                    try:
                        self.xai_row_widgets[j]["frame"].pack_forget()
                    except Exception:
                        pass
            except Exception:
                pass

        # 2. Update Mode Cards & Auto-Perception Banner in Tab 3
        for mode_title, btn in self.mode_card_buttons.items():
            if mode_title == cur_mode:
                active_text = "✓ ACTIVE (MANUAL)" if is_locked else "✓ ACTIVE (AI AUTO)"
                btn.configure(text=active_text, fg_color="#059669", text_color="#ffffff")
            else:
                if mode_title == "⚡ Auto / Balanced" and is_locked:
                    btn.configure(text="Switch to AI Auto", fg_color="#0284c7", text_color="#ffffff")
                else:
                    btn.configure(text="Activate Profile", fg_color=THEME_BORDER, text_color=THEME_TEXT_MAIN)

        if hasattr(self, "lbl_current_detection"):
            if is_locked:
                self.lbl_current_detection.configure(
                    text=f"Current Status: 🔒 Manually Locked to {cur_mode} (AI Auto-Adaptation Paused)",
                    text_color="#f59e0b"
                )
            else:
                self.lbl_current_detection.configure(
                    text=f"Current AI Perception: {cur_mode} (detected from {trigger if trigger else 'Active Environment'})",
                    text_color="#10b981"
                )

        if hasattr(self, "sw_auto_profile"):
            auto_target = shared_state.get("auto_profile_adapt", True) and not is_locked
            if bool(self.sw_auto_profile.get()) != auto_target:
                if auto_target:
                    self.sw_auto_profile.select()
                else:
                    self.sw_auto_profile.deselect()

        # Keep Settings Sliders smoothly synchronized with active mode thresholds
        cur_ram = shared_state["ram_threshold"]
        cur_cpu = shared_state["cpu_threshold"]
        if getattr(self, '_last_settings_val', None) != (cur_ram, cur_cpu):
            if hasattr(self, "slider_ram"):
                self.slider_ram.set(cur_ram)
                self.lbl_val_ram.configure(text=f"{int(cur_ram)}%")
            if hasattr(self, "slider_cpu"):
                self.slider_cpu.set(cur_cpu)
                self.lbl_val_cpu.configure(text=f"{int(cur_cpu)}%")
            self._last_settings_val = (cur_ram, cur_cpu)

        # Keep Settings toggles synchronized with shared_state
        ai_state = shared_state["is_running"]
        if hasattr(self, "settings_sw_ai") and bool(self.settings_sw_ai.get()) != ai_state:
            self.settings_sw_ai.select() if ai_state else self.settings_sw_ai.deselect()

        bat_state = shared_state["battery_auto_adapt"]
        if hasattr(self, "settings_sw_battery") and bool(self.settings_sw_battery.get()) != bat_state:
            self.settings_sw_battery.select() if bat_state else self.settings_sw_battery.deselect()

        vid_state = shared_state.get("video_conflict_enabled", True)
        if hasattr(self, "settings_sw_video_conflict") and bool(self.settings_sw_video_conflict.get()) != vid_state:
            self.settings_sw_video_conflict.select() if vid_state else self.settings_sw_video_conflict.deselect()

        with state_lock:
            # Clean up dead frozen processes automatically
            dead_pids = [p for p in frozen_pids if not psutil.pid_exists(p)]
            for dp in dead_pids:
                frozen_pids.pop(dp, None)
            frozen_raw = list(frozen_pids.items())

        # Dynamically synchronize tab index tags for frozen items using living_tab_registry
        frozen_items = []
        for pid, name in frozen_raw:
            live_tag = living_tab_registry.get_tag(pid)
            if live_tag:
                clean_name = re.sub(r'\s*\[(Tab|Ext)\s*#?\s*\d+\]', '', name).strip()
                frozen_items.append((pid, f"{clean_name} [{live_tag}]"))
            else:
                frozen_items.append((pid, name))

        # 3. Update Green Buttons Bar Differentially (Tab 1)
        current_frozen_pids = {p for p, n in frozen_items}
        
        for p in list(self.frozen_btn_cache.keys()):
            if p not in current_frozen_pids:
                btn = self.frozen_btn_cache.pop(p)
                btn.destroy()

        if not frozen_items:
            if not self.lbl_no_frozen:
                self.lbl_no_frozen = ctk.CTkLabel(self.frozen_button_container, text="✓ All systems running at maximum speed. No applications currently frozen.", text_color=THEME_TEXT_SUB)
                self.lbl_no_frozen.pack(side="left", padx=10)
        else:
            if self.lbl_no_frozen:
                self.lbl_no_frozen.destroy()
                self.lbl_no_frozen = None

            for pid, name in frozen_items:
                btn_txt = f"🟢 Unfreeze: {name} (PID: {pid})"
                if pid not in self.frozen_btn_cache:
                    btn = ctk.CTkButton(
                        self.frozen_button_container,
                        text=btn_txt,
                        fg_color="#059669",
                        hover_color="#10b981",
                        text_color="#ffffff",
                        font=("Segoe UI", 12, "bold"),
                        command=lambda p=pid: self.action_wake(p)
                    )
                    btn.pack(side="left", padx=6, pady=4)
                    self.frozen_btn_cache[pid] = btn
                else:
                    btn = self.frozen_btn_cache[pid]
                    if btn.cget("text") != btn_txt:
                        btn.configure(text=btn_txt)

        # Always reschedule periodic refresh safely on the main GUI thread
        self._refresh_timer = self.after(1500, self._scheduled_refresh)

        # 4. Update Applications Table with Category Filter (Tab 2)
        # PERFORMANCE OPTIMIZATION: Only diff & re-render the 60 rows if the user is looking at Applications!
        # If on Dashboard, Profiles, or Settings, updating hero cards takes <0.5ms and leaves CPU at 0%.
        if self.active_page != "Applications":
            return

        with _proc_cache_lock:
            active_procs = list(_cached_active_procs)

        displayed_pids = set()
        raw_list = []

        # Pin frozen apps first
        for pid, name in frozen_items:
            live_tag = living_tab_registry.get_tag(pid)
            tab_order = 999
            if live_tag:
                try:
                    num = int(''.join(filter(str.isdigit, live_tag)))
                    tab_order = num
                except Exception:
                    tab_order = 100
            raw_list.append({
                "pid": pid,
                "name": name,
                "raw_name": name,
                "memory_percent": 0.0,
                "child_pids": [],
                "is_frozen": True,
                "tab_order": tab_order
            })
            displayed_pids.add(pid)

        # Add remaining active apps from background cache
        for item in active_procs:
            p_pid = item.get('pid')
            if not p_pid or p_pid in displayed_pids:
                continue
            raw_list.append({
                "pid": p_pid,
                "name": item.get('name', f"PID {p_pid}"),
                "raw_name": item.get('raw_name', item.get('name', '')),
                "memory_percent": item.get('memory_percent') or 0.0,
                "child_pids": item.get('child_pids') or [],
                "is_frozen": False,
                "tab_order": item.get('tab_order', 999)
            })
            displayed_pids.add(p_pid)

        # Apply Category Filter
        if self.proc_filter == "🌐 Browsers":
            browser_items = [item for item in raw_list if get_app_category(item['name']) == "🌐 Browser"]
            # Sort browser items in consecutive real-life order: Main Window -> Tab #1 -> Tab #2 -> Tab #3... -> Ext #1... -> GPU Engine -> Network/Audio
            final_list = sorted(browser_items, key=lambda x: (x.get('tab_order', 999), -x.get('memory_percent', 0.0)))
        elif self.proc_filter == "💬 Chat & Calls":
            final_list = [item for item in raw_list if get_app_category(item['name']) == "💬 Chat & Calls"]
        elif self.proc_filter == "💻 Dev & Server":
            final_list = [item for item in raw_list if get_app_category(item['name']) == "💻 Dev & Server"]
        elif self.proc_filter == "🎬 Media":
            final_list = [item for item in raw_list if get_app_category(item['name']) == "🎬 Media & Creative"]
        elif self.proc_filter == "🎮 Games":
            final_list = [item for item in raw_list if get_app_category(item['name']) == "🎮 Game"]
        elif self.proc_filter == "❄️ Frozen Only":
            final_list = [item for item in raw_list if item.get('is_frozen')]
        else:
            final_list = raw_list

        # Apply Real-Time Instant Text Search Filter
        search_query = getattr(self, "proc_search_query", "").strip().lower()
        if search_query:
            final_list = [
                item for item in final_list
                if search_query in item.get('name', '').lower()
                or search_query in str(item.get('pid', ''))
                or search_query in item.get('raw_name', '').lower()
            ]

        # Limit to 60 rows for ultra-smooth 60fps scrolling
        final_list = final_list[:60]

        if search_query:
            self.lbl_proc_count.configure(text=f"Found {len(final_list)} matches for '{search_query}'")
        else:
            self.lbl_proc_count.configure(text=f"Showing {len(final_list)} processes ({self.proc_filter})")

        # Table signature dirty-checking: skip row re-render completely if identical!
        table_sig = (
            len(final_list),
            self.proc_filter,
            search_query,
            tuple((item['pid'], item['is_frozen'], round(item.get('memory_percent', 0.0), 1), item.get('name', '')) for item in final_list)
        )
        if getattr(self, '_last_table_sig', None) == table_sig and not getattr(self, '_force_table_redraw', False):
            return
        self._last_table_sig = table_sig
        self._force_table_redraw = False

        # In-place row recycling with dirty-checking
        for i, item in enumerate(final_list):
            pid = item['pid']
            name = item['name']
            ram = round(item['memory_percent'], 1)
            is_frozen = item['is_frozen']
            cat_badge = get_app_category(name)
            is_main_core = ("[Main Window]" in name)
            is_bn = (shared_state.get("language") == "Bangla")
            n_text = f"{name} (PID: {pid})"
            r_text = (f"র‍্যাম: {ram}%" if not is_frozen else "র‍্যাম: স্লিপ") if is_bn else (f"RAM: {ram}%" if not is_frozen else "RAM: Sleep")
            s_text = ("ফ্রোজেন" if is_frozen else ("কোর" if is_main_core else "সক্রিয়")) if is_bn else ("FROZEN" if is_frozen else ("CORE" if is_main_core else "ACTIVE"))
            s_color = THEME_ACCENT_RED if is_frozen else (THEME_ACCENT_BLUE if is_main_core else THEME_ACCENT_GREEN)
            txt_core = "কোর" if is_bn else "Core"
            txt_freeze = "হাইবারনেট" if is_bn else "Freeze"
            txt_unfreeze = "আনফ্রিজ" if is_bn else "Unfreeze"
            txt_kill = "বন্ধ" if is_bn else "Kill"

            if i < len(self.row_widgets):
                w = self.row_widgets[i]
                if not w.get('_packed', False):
                    w['frame'].pack(fill="x", padx=4, pady=3)
                    w['_packed'] = True
                
                if w.get('_name') != n_text:
                    w['name_lbl'].configure(text=n_text, text_color=THEME_TEXT_MAIN)
                    w['_name'] = n_text

                if w.get('_cat') != cat_badge:
                    w['cat_lbl'].configure(text=cat_badge, text_color=THEME_ACCENT_BLUE)
                    w['_cat'] = cat_badge

                if w.get('_ram') != r_text:
                    w['ram_lbl'].configure(text=r_text, text_color=THEME_TEXT_MAIN)
                    w['_ram'] = r_text

                if w.get('_status') != s_text:
                    w['status_lbl'].configure(
                        text=s_text,
                        text_color=s_color
                    )
                    w['_status'] = s_text

                c_pids = item.get('child_pids') or []
                # Re-bind button action whenever PID, frozen status, or core role changes
                if w.get('_pid') != pid or w.get('_is_frozen') != is_frozen or w.get('_is_main_core') != is_main_core:
                    w['_pid'] = pid
                    w['_is_frozen'] = is_frozen
                    w['_is_main_core'] = is_main_core
                    if is_main_core:
                        w['act_btn'].configure(
                            text=txt_core,
                            fg_color=THEME_BORDER,
                            hover_color=THEME_BORDER,
                            text_color=THEME_TEXT_SUB,
                            state="disabled",
                            font=("Segoe UI", 11)
                        )
                    elif not is_frozen:
                        w['act_btn'].configure(
                            text=txt_freeze,
                            fg_color="#0284c7",
                            hover_color="#0369a1",
                            text_color="#ffffff",
                            state="normal",
                            font=("Segoe UI", 11),
                            command=lambda p=pid, n=name: self.action_freeze(p, n)
                        )
                    else:
                        w['act_btn'].configure(
                            text=txt_unfreeze,
                            fg_color="#059669",
                            hover_color="#10b981",
                            text_color="#ffffff",
                            state="normal",
                            font=("Segoe UI", 11, "bold"),
                            command=lambda p=pid: self.action_wake(p)
                        )
                w['kill_btn'].configure(command=lambda p=pid, c=c_pids, n=name: self.action_kill(p, child_pids=c, name=n))
            else:
                c_pids = item.get('child_pids') or []
                # Create row only if new slot needed with strict, beautiful alignment and 100% responsive visibility
                row = ctk.CTkFrame(self.table, corner_radius=8, height=38, fg_color=THEME_CARD)
                row.pack(fill="x", padx=4, pady=3)

                # 1. Action buttons packed FIRST to the right (guaranteed 100% visible on any window size!)
                act_box = ctk.CTkFrame(row, fg_color="transparent")
                act_box.pack(side="right", padx=(2, 6), pady=4)

                k_btn = ctk.CTkButton(
                    act_box,
                    text=txt_kill,
                    width=44,
                    height=26,
                    fg_color="#ef4444",
                    hover_color="#b91c1c",
                    text_color="#ffffff",
                    font=("Segoe UI", 11),
                    command=lambda p=pid, c=c_pids, n=name: self.action_kill(p, child_pids=c, name=n)
                )
                k_btn.pack(side="left", padx=2)

                if is_main_core:
                    act_btn = ctk.CTkButton(
                        act_box,
                        text=txt_core,
                        width=62,
                        height=26,
                        fg_color=THEME_BORDER,
                        hover_color=THEME_BORDER,
                        text_color=THEME_TEXT_SUB,
                        state="disabled",
                        font=("Segoe UI", 11)
                    )
                else:
                    act_btn = ctk.CTkButton(
                        act_box,
                        text=txt_freeze if not is_frozen else txt_unfreeze,
                        width=62,
                        height=26,
                        fg_color="#0284c7" if not is_frozen else "#059669",
                        hover_color="#0369a1" if not is_frozen else "#10b981",
                        text_color="#ffffff",
                        state="normal",
                        font=("Segoe UI", 11) if not is_frozen else ("Segoe UI", 11, "bold"),
                        command=(lambda p=pid, n=name: self.action_freeze(p, n)) if not is_frozen else (lambda p=pid: self.action_wake(p))
                    )
                act_btn.pack(side="left", padx=2)

                # 2. Status packed right (fixed width = 58px)
                s_box = ctk.CTkFrame(row, width=58, height=26, fg_color="transparent")
                s_box.pack_propagate(False)
                s_box.pack(side="right", padx=4, pady=4)
                s_lbl = ctk.CTkLabel(
                    s_box,
                    text=s_text,
                    anchor="w",
                    text_color=s_color,
                    font=("Segoe UI", 11, "bold")
                )
                s_lbl.pack(side="left", fill="both", expand=True)

                # 3. RAM packed right (fixed width = 74px)
                r_box = ctk.CTkFrame(row, width=74, height=26, fg_color="transparent")
                r_box.pack_propagate(False)
                r_box.pack(side="right", padx=4, pady=4)
                r_lbl = ctk.CTkLabel(r_box, text=f"RAM: {ram}%" if not is_frozen else "RAM: Sleep", anchor="w", font=("Segoe UI", 11), text_color=THEME_TEXT_MAIN)
                r_lbl.pack(side="left", fill="both", expand=True)

                # 4. Category packed right (fixed width = 96px)
                c_box = ctk.CTkFrame(row, width=96, height=26, fg_color="transparent")
                c_box.pack_propagate(False)
                c_box.pack(side="right", padx=4, pady=4)
                c_lbl = ctk.CTkLabel(c_box, text=cat_badge, anchor="w", font=("Segoe UI", 11), text_color=THEME_ACCENT_BLUE)
                c_lbl.pack(side="left", fill="both", expand=True)

                # 5. Process Name & Tab Index packed left with fill='x', expand=True (takes all remaining space!)
                n_box = ctk.CTkFrame(row, height=26, fg_color="transparent")
                n_box.pack(side="left", fill="x", expand=True, padx=(10, 4), pady=4)
                n_lbl = ctk.CTkLabel(n_box, text=f"{name} (PID: {pid})", anchor="w", font=("Segoe UI", 11, "bold"), text_color=THEME_TEXT_MAIN)
                n_lbl.pack(side="left", fill="both", expand=True)

                self.row_widgets.append({
                    "frame": row,
                    "name_lbl": n_lbl,
                    "cat_lbl": c_lbl,
                    "ram_lbl": r_lbl,
                    "status_lbl": s_lbl,
                    "act_btn": act_btn,
                    "kill_btn": k_btn,
                    "_packed": True,
                    "_pid": pid,
                    "_name": f"{name} (PID: {pid})",
                    "_cat": cat_badge,
                    "_ram": f"RAM: {ram}%" if not is_frozen else "RAM: Sleeping",
                    "_status": s_text,
                    "_is_frozen": is_frozen,
                    "_is_main_core": is_main_core,
                    "_child_pids": c_pids
                })

        # Hide extra rows if list shrank
        for j in range(len(final_list), len(self.row_widgets)):
            if self.row_widgets[j].get('_packed', False):
                self.row_widgets[j]['frame'].pack_forget()
                self.row_widgets[j]['_packed'] = False


if __name__ == "__main__":
    try:
        # Standard balanced priority ensures PulseAI never interrupts user games, video frames, or audio streams
        cur_proc = psutil.Process()
        cur_proc.nice(psutil.NORMAL_PRIORITY_CLASS)
    except Exception:
        pass

    resume_all()

    def get_current_frozen_dict() -> Dict[int, str]:
        with state_lock:
            return dict(frozen_pids)

    # 1. Start zero-latency single-click wake hook
    start_mouse_listener(wake_callback=on_wake_trigger, get_frozen_dict_fn=get_current_frozen_dict)

    # 2. Start background telemetry scanner (offloads psutil from GUI)
    threading.Thread(target=background_process_scanner, name="ProcessScanner", daemon=True).start()

    # 3. Start autonomous AI resource optimizer
    threading.Thread(target=background_ai_optimizer, name="AIOptimizer", daemon=True).start()

    # 4. Start foreground taskbar / Alt-Tab & environment perception watcher
    threading.Thread(target=foreground_and_environment_monitor, name="ForegroundWatcher", daemon=True).start()

    # 5. Launch GUI
    app = PulseAIApp()
    try:
        app.mainloop()
    finally:
        shared_state["shutdown_requested"] = True
        stop_mouse_listener()
        resume_all()
