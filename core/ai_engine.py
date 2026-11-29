"""
core/ai_engine.py
PulseAI Neuro-Heuristic Autonomous Decision & Anomaly Detection Engine

Features:
1. Multi-Dimensional Process Scoring Matrix (RAM %, CPU %, Idle Duration, Category Weight, Battery Pressure).
2. Real-time Memory Leak & Resource Spike Anomaly Detector (dRAM/dt gradient analysis).
3. Anti-Thrashing Hysteresis Guard (Protects processes recently awakened by the user).
4. Explainable AI (XAI) Telemetry & Audit Logs with human-readable rationale.
"""

import time
import psutil
from typing import Dict, List, Tuple, Set, Optional, Any
from core.telemetry import PID_LAST_ACTIVE_TIME


class ProcessAIFeatureExtractor:
    """Tracks historical process behavior, idle time, and resource consumption gradients."""
    def __init__(self):
        # pid -> [(timestamp, rss_mb), ...]
        self._mem_history: Dict[int, List[Tuple[float, float]]] = {}
        # pid -> timestamp when user manually awakened/unfroze the process
        self._manual_wake_grace: Dict[int, float] = {}
        # Category weight multipliers
        self._category_weights = {
            "⚡ Background App": 1.50,
            "🌐 Browser": 1.15,
            "💻 Dev & Server": 0.80,
            "🎬 Media & Creative": 0.65,
            "💬 Chat & Calls": 0.50,
            "🎮 Game": 0.40,
        }

    def record_manual_wake(self, pid: int):
        """Grants immunity grace period to processes the user deliberately awakened."""
        self._manual_wake_grace[pid] = time.time()

    def is_in_wake_grace_period(self, pid: int, grace_seconds: float = 120.0) -> bool:
        """Returns True if the user manually un-froze this process within the grace period."""
        last_wake = self._manual_wake_grace.get(pid, 0.0)
        return (time.time() - last_wake) < grace_seconds

    def update_memory_telemetry(self, pid: int, rss_mb: float):
        """Records rolling memory footprint to calculate consumption gradients (dRAM/dt)."""
        now = time.time()
        if pid not in self._mem_history:
            self._mem_history[pid] = []
        history = self._mem_history[pid]
        history.append((now, rss_mb))
        # Keep only the last 6 telemetry points (last ~15-20 seconds)
        if len(history) > 6:
            history.pop(0)

    def calculate_memory_leak_gradient(self, pid: int) -> Tuple[float, bool]:
        """
        Calculates memory growth gradient in MB per minute (dRAM/dt).
        Returns: (growth_rate_mb_per_min, is_anomaly)
        """
        history = self._mem_history.get(pid, [])
        if len(history) < 3:
            return 0.0, False

        t_first, m_first = history[0]
        t_last, m_last = history[-1]
        dt_seconds = t_last - t_first

        if dt_seconds < 3.0:
            return 0.0, False

        delta_mb = m_last - m_first
        # Monotonically increasing check
        is_strictly_growing = all(history[i][1] <= history[i+1][1] for i in range(len(history)-1))
        rate_per_min = (delta_mb / dt_seconds) * 60.0

        # Anomaly threshold: Growing steadily > 6.0 MB/minute while idle in background
        is_anomaly = is_strictly_growing and (rate_per_min >= 6.0) and (delta_mb >= 10.0)
        return round(rate_per_min, 2), is_anomaly

    def get_idle_duration_seconds(self, pid: int) -> float:
        """Returns how many seconds the process has been unfocused/idle."""
        last_active = PID_LAST_ACTIVE_TIME.get(pid)
        if not last_active:
            return 300.0  # Default 5 minutes if never seen in foreground
        return max(0.0, time.time() - last_active)

    def get_category_multiplier(self, category_str: str) -> float:
        for k, v in self._category_weights.items():
            if k in category_str or category_str in k:
                return v
        return 1.0

    def cleanup_dead_pids(self, active_pids: Set[int]):
        """Prunes stale history for terminated processes to prevent memory leaks in PulseAI."""
        dead_hist = [p for p in self._mem_history if p not in active_pids]
        for p in dead_hist:
            self._mem_history.pop(p, None)

        dead_grace = [p for p in self._manual_wake_grace if p not in active_pids or (time.time() - self._manual_wake_grace[p] > 300.0)]
        for p in dead_grace:
            self._manual_wake_grace.pop(p, None)


class PulseAINeuroEngine:
    """
    Multi-Factor Neuro-Heuristic Autonomous Decision Matrix
    Scores and ranks processes for suspension based on multi-dimensional telemetry:
    1. Memory pressure (RSS MB & Memory %)
    2. CPU consumption
    3. Idle duration (LRU inactivity)
    4. Category affinity (Background vs Dev vs Media)
    5. Memory leak gradient anomaly
    6. Battery conservation pressure
    """
    def __init__(self):
        self.feature_extractor = ProcessAIFeatureExtractor()

    def evaluate_candidates(
        self,
        candidate_procs: List[Dict[str, Any]],
        active_pid: Optional[int],
        active_audio_pids: Set[int],
        visible_pids: Set[int],
        active_meeting_pids: Set[int],
        protected_pids: Set[int],
        is_on_battery: bool = False,
        battery_percent: float = 100.0
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
        """
        Evaluates and scores all eligible processes.
        Returns:
            - best_target: The top-ranked process to suspend (or None)
            - ranked_candidates: List of all eligible processes sorted by AI score
            - audit_summary: Explanation and breakdown of protected vs eligible processes
        """
        current_pids = {p.get('pid') for p in candidate_procs if p.get('pid')}
        self.feature_extractor.cleanup_dead_pids(current_pids)

        ranked: List[Dict[str, Any]] = []
        protection_audit = {
            "protected_audio": 0,
            "protected_visible": 0,
            "protected_meeting": 0,
            "protected_foreground": 0,
            "protected_user_grace": 0,
            "protected_system": 0
        }

        # Battery conservation multiplier (if on battery and < 35%, elevate background throttling)
        battery_multiplier = 1.0
        if is_on_battery:
            if battery_percent < 25.0:
                battery_multiplier = 1.45
            elif battery_percent < 50.0:
                battery_multiplier = 1.25
            else:
                battery_multiplier = 1.10

        for p in candidate_procs:
            pid = p.get('pid')
            name = p.get('name', '')
            if not pid or pid <= 4:
                continue

            child_pids = set(p.get('child_pids') or [])
            all_target_pids = {pid} | child_pids

            # Immunity Auditing
            if pid == active_pid or active_pid in all_target_pids:
                protection_audit["protected_foreground"] += 1
                continue
            if any(p_id in active_audio_pids for p_id in all_target_pids):
                protection_audit["protected_audio"] += 1
                continue
            if any(p_id in visible_pids for p_id in all_target_pids):
                protection_audit["protected_visible"] += 1
                continue
            if any(p_id in active_meeting_pids for p_id in all_target_pids):
                protection_audit["protected_meeting"] += 1
                continue
            if pid in protected_pids or any(p_id in protected_pids for p_id in all_target_pids):
                protection_audit["protected_system"] += 1
                continue
            if self.feature_extractor.is_in_wake_grace_period(pid):
                protection_audit["protected_user_grace"] += 1
                continue

            # Telemetry Metrics
            mem_pct = float(p.get('memory_percent', 0.0))
            rss_mb = float(p.get('memory_rss', 0.0)) / (1024 * 1024)
            cpu_pct = float(p.get('cpu_percent', 0.0))
            category = p.get('category', '⚡ Background App')

            # Update memory gradient tracking
            self.feature_extractor.update_memory_telemetry(pid, rss_mb)
            leak_rate, is_leak_anomaly = self.feature_extractor.calculate_memory_leak_gradient(pid)

            # Idle time metric
            idle_seconds = self.feature_extractor.get_idle_duration_seconds(pid)
            idle_minutes = round(idle_seconds / 60.0, 1)

            # --- Multi-Dimensional Composite Scoring Model ---
            # 1. RAM Score: Base 2.5x memory percentage + RSS weight
            ram_score = (mem_pct * 2.5) + (min(rss_mb, 2048.0) / 40.0)

            # 2. CPU Inefficiency Score: Penalize high background CPU that isn't interactive
            cpu_score = min(cpu_pct, 40.0) * 1.2

            # 3. Idle Duration Weight: Inactivity increases freeze safety
            # Scale from 0 to 20 points for idle up to 15 minutes
            idle_score = min(idle_seconds / 900.0, 1.0) * 20.0

            # 4. Memory Leak Penalty: If process is leaking RAM, boost priority significantly
            leak_score = 30.0 if is_leak_anomaly else 0.0

            # Raw Component Sum
            raw_score = ram_score + cpu_score + idle_score + leak_score

            # Category Safety Multiplier
            cat_multiplier = self.feature_extractor.get_category_multiplier(category)

            # Final Composite AI Score
            final_score = round(raw_score * cat_multiplier * battery_multiplier, 2)

            # Human-Readable Explainability Statement
            reasons = [
                f"RAM: {rss_mb:.1f}MB ({mem_pct:.1f}%)",
                f"Idle: {idle_minutes}m",
                f"Cat: {category.split()[1] if ' ' in category else category}"
            ]
            if cpu_pct > 3.0:
                reasons.append(f"CPU: {cpu_pct:.1f}%")
            if is_leak_anomaly:
                reasons.append(f"⚠️ Leak: +{leak_rate}MB/m")
            if is_on_battery:
                reasons.append(f"Battery Saver ({battery_percent:.0f}%)")

            rationale = " | ".join(reasons)

            entry = {
                "pid": pid,
                "name": name,
                "score": final_score,
                "rss_mb": rss_mb,
                "mem_pct": mem_pct,
                "cpu_pct": cpu_pct,
                "idle_minutes": idle_minutes,
                "is_leak_anomaly": is_leak_anomaly,
                "leak_rate": leak_rate,
                "category": category,
                "rationale": rationale
            }
            ranked.append(entry)

        # Sort descending by AI score
        ranked.sort(key=lambda x: x["score"], reverse=True)

        best_target = ranked[0] if ranked else None
        return best_target, ranked, protection_audit


# Global Engine Instance
pulse_ai_engine = PulseAINeuroEngine()
