import json
import os
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta

ALARMS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alarms.json")

# Tracks running watcher threads keyed by alarm ID so we can cancel them.
_watcher_threads: dict[str, threading.Event] = {}
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_alarms() -> list[dict]:
    if not os.path.exists(ALARMS_FILE):
        return []
    with open(ALARMS_FILE, "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError:
            return []


def save_alarms(alarms: list[dict]) -> None:
    with open(ALARMS_FILE, "w", encoding="utf-8") as fh:
        json.dump(alarms, fh, indent=2)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add_alarm(time_str: str, label: str = "") -> dict:
    """Parse HH:MM, create an alarm entry, persist it, and arm a watcher thread."""
    target = _parse_time(time_str)
    alarm = {
        "id": str(uuid.uuid4())[:8],
        "time": time_str,
        "label": label,
        "target_ts": target.isoformat(),
    }
    with _lock:
        alarms = load_alarms()
        alarms.append(alarm)
        save_alarms(alarms)
    _arm(alarm)
    return alarm


def delete_alarm(alarm_id: str) -> bool:
    """Remove an alarm by ID. Returns True if found and removed."""
    with _lock:
        alarms = load_alarms()
        updated = [a for a in alarms if a["id"] != alarm_id]
        if len(updated) == len(alarms):
            return False
        save_alarms(updated)
    # Cancel the watcher thread if it is still running.
    cancel_evt = _watcher_threads.pop(alarm_id, None)
    if cancel_evt:
        cancel_evt.set()
    return True


def list_alarms() -> list[dict]:
    return load_alarms()


def restore_alarms() -> None:
    """Re-arm any alarms persisted from a previous run that haven't fired yet."""
    now = datetime.now()
    alarms = load_alarms()
    still_valid = []
    for alarm in alarms:
        target = datetime.fromisoformat(alarm["target_ts"])
        if target > now:
            still_valid.append(alarm)
            _arm(alarm)
        # Silently drop alarms whose time has already passed.
    if len(still_valid) != len(alarms):
        save_alarms(still_valid)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _parse_time(time_str: str) -> datetime:
    """Parse HH:MM into a datetime object for today (or tomorrow if time has passed)."""
    try:
        t = datetime.strptime(time_str, "%H:%M")
    except ValueError:
        raise ValueError(f"Invalid time format '{time_str}'. Use HH:MM (24-hour).")
    now = datetime.now()
    target = now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target


def _arm(alarm: dict) -> None:
    """Spawn a background watcher thread for the given alarm."""
    cancel_evt = threading.Event()
    _watcher_threads[alarm["id"]] = cancel_evt
    t = threading.Thread(target=_watch, args=(alarm, cancel_evt), daemon=True)
    t.start()


def _watch(alarm: dict, cancel_evt: threading.Event) -> None:
    target = datetime.fromisoformat(alarm["target_ts"])
    while True:
        remaining = (target - datetime.now()).total_seconds()
        if remaining <= 0:
            break
        # Sleep in short bursts so we can respond to cancellation quickly.
        interval = min(remaining, 5)
        if cancel_evt.wait(timeout=interval):
            return  # Alarm was deleted; stop silently.
    if not cancel_evt.is_set():
        _trigger(alarm)


def _trigger(alarm: dict) -> None:
    label = alarm.get("label") or "Alarm"
    border = "=" * 50
    print(f"\n{border}")
    print(f"  ALARM: {label}  [{alarm['time']}]")
    print(f"{border}\n")
    # Terminal bell — works on most terminals.
    sys.stdout.write("\a")
    sys.stdout.flush()
    _play_sound()
    # Remove the alarm from persistence now that it has fired.
    with _lock:
        alarms = load_alarms()
        alarms = [a for a in alarms if a["id"] != alarm["id"]]
        save_alarms(alarms)
    _watcher_threads.pop(alarm["id"], None)


def _play_sound() -> None:
    """Play an audible alert using the best available method for the current platform."""
    import platform

    system = platform.system()

    # --- Windows: winsound.Beep is stdlib, needs no file or extra package ---
    if system == "Windows":
        try:
            import winsound
            # Three rising beeps: 880 Hz, 1100 Hz, 1320 Hz, each 400 ms
            for freq in (880, 1100, 1320):
                winsound.Beep(freq, 400)
            return
        except Exception:
            pass

    # --- macOS: play a built-in system sound via afplay ---
    if system == "Darwin":
        try:
            import subprocess
            subprocess.run(
                ["afplay", "/System/Library/Sounds/Glass.aiff"],
                check=False, timeout=5,
            )
            return
        except Exception:
            pass

    # --- Linux: try aplay with the ALSA front-left sample ---
    if system == "Linux":
        try:
            import subprocess
            subprocess.run(
                ["aplay", "-q", "/usr/share/sounds/alsa/Front_Left.wav"],
                check=False, timeout=5,
            )
            return
        except Exception:
            pass

    # --- Any platform: try playsound + a local WAV file if one exists ---
    sound_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alarm_sound.wav")
    if os.path.exists(sound_file):
        try:
            from playsound import playsound  # type: ignore
            playsound(sound_file)
            return
        except Exception:
            pass

    # --- Last resort: terminal bell ---
    for _ in range(5):
        sys.stdout.write("\a")
        sys.stdout.flush()
        time.sleep(0.4)
