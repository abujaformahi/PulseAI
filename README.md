# PulseAI

**PulseAI**: An LLM-powered autonomous Windows system optimizer agent combining a 0ms offline neuro-heuristic core with Google Gemini Cloud AI. Features non-destructive 3-stage memory trimming (`EmptyWorkingSet`), kernel thread suspension (`NtSuspendProcess`), WASAPI audio immunity, and intelligent multi-video dynamic priority arbitration.

---

## 🚀 Key Features
- **0ms Offline Neuro-Heuristic Engine**: Real-time process monitoring and intelligent resource throttling.
- **Non-Destructive Memory Trimming**: Utilizes Windows `EmptyWorkingSet` to safely free unused RAM without crashing applications.
- **Kernel Thread Suspension**: Background suspension via `NtSuspendProcess` for heavy idle tasks.
- **WASAPI Audio Immunity**: Prevents suspension of apps actively playing audio.
- **CustomTkinter GUI Dashboard**: Modern dark/light interface with real-time CPU/RAM meters and pinned frozen application trays.
- **Cloud AI Integration**: Powered by Google Gemini for intelligent system diagnostics and optimization advice.

---

## 📁 Project Structure
- `app.py`: Graphical Dashboard & primary application entrypoint.
- `config.py`: System critical whitelist and heavy app immunity lists.
- `whitelist.json`: User-customized whitelist for apps that must never be suspended.
- `settings.example.json`: Configuration template for API keys and UI preferences.
- `pulseai.ico`: Application icon.
- `core/`:
  - `ai_advisor.py`: Gemini-powered system optimization advisor.
  - `ai_engine.py`: Dynamic process heuristics and decision engine.
  - `audio_guard.py`: WASAPI-based audio detection guard.
  - `mouse_listener.py`: Activity listener for auto-wake triggers.
  - `spatial_guard.py`: Window visibility and split-screen detection.
  - `telemetry.py`: Real-time system performance metrics collector.
- `run.bat`: Launcher script to run the app quickly.
- `build_exe.bat`: PyInstaller build script for creating a standalone executable.
- `requirements.txt`: Python package dependencies.

---

## 🛠️ Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/abujaformahi/PulseAI.git
   cd PulseAI
   ```

2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure settings**:
   Copy `settings.example.json` to `settings.json` and optionally add your Gemini API key:
   ```powershell
   cp settings.example.json settings.json
   ```

4. **Run the Application**:
   Double-click `run.bat` or run:
   ```powershell
   python app.py
   ```

---

## 📦 Building Standalone Executable
Run `build_exe.bat` to package PulseAI into a portable Windows executable using PyInstaller.
