"""Global Configuration for PulseAI Pro"""
import os

TELEMETRY_SAMPLE_INTERVAL = 1.0
AGENT_OPTIMIZE_COOLDOWN = 10.0
CPU_INTERVENTION_THRESHOLD = 85.0
APP_IDLE_GRACE_PERIOD = 300.0

RAM_THRESHOLD_DEFAULT = 80.0
CPU_THRESHOLD_DEFAULT = 85.0

LOG_FILE_PATH = os.path.abspath("pulse_audit.log")

SYSTEM_CRITICAL_PROCESSES = {
    "system", "system idle process", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe",
    "memory compression", "explorer.exe", "taskhostw.exe", "spoolsv.exe",
    "runtimebroker.exe", "sihost.exe", "shellexperiencehost.exe",
    "startmenuexperiencehost.exe", "searchapp.exe", "searchindexer.exe",
    "python.exe", "conhost.exe", "cmd.exe", "powershell.exe", "windowsterminal.exe"
}

HEAVY_PROTECTED_APPS = {
    "hd-player.exe", "bluestacks.exe", "bstkplayer.exe", "nox.exe", "ldplayer.exe",
    "dnplayer.exe", "vboxheadless.exe", "vmware.exe", "qemu-system-x86_64.exe",
    "premiere.exe", "afterfx.exe", "resolve.exe", "blender.exe", "photoshop.exe",
    "illustrator.exe", "obs64.exe", "audition.exe", "filmora.exe",
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe",
    "code.exe", "idea64.exe", "pycharm64.exe", "studio64.exe", "devenv.exe",
    "steam.exe", "epicgameslauncher.exe", "riotclientservices.exe", "valorant.exe"
}
