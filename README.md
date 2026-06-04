# alarm-clock

A simple Python CLI-based alarm clock that lets you set, list, and delete alarms directly from the terminal.

---

## Requirements

| Requirement | Details |
|---|---|
| Python version | 3.7 or higher |
| OS | Windows, macOS, or Linux |
| Terminal | Any shell (PowerShell, bash, zsh, cmd) |

### Functional Requirements

- Set an alarm for a specific time (`HH:MM` 24-hour format)
- Attach an optional label/message to each alarm
- List all scheduled alarms with their IDs and times
- Delete a specific alarm by its ID
- Play an audible alert when an alarm fires (with a text fallback if no audio device is available)
- Persist alarms across runs using a local JSON file (`alarms.json`)
- Alarms run in background threads so multiple alarms can be active simultaneously

---

## Dependencies

### Standard Library (no install needed)

| Module | Purpose |
|---|---|
| `argparse` | CLI argument parsing |
| `datetime` / `time` | Time comparison and sleep loop |
| `threading` | Background threads for each alarm |
| `json` | Persisting alarms to disk |
| `uuid` | Generating unique alarm IDs |
| `sys` / `os` | Cross-platform system calls |

### Third-Party

| Package | Version | Purpose |
|---|---|---|
| `playsound` | `1.3.0` | Cross-platform audio playback for the alarm sound |

> **Note:** `playsound` is optional. If it is not installed or no audio device is available, the alarm falls back to printing a loud text notification and ringing the terminal bell (`\a`).

Install third-party dependencies:

```bash
pip install -r requirements.txt
```

**requirements.txt**

```
playsound==1.3.0
```

---

## Implementation Plan

### Project Structure

```
alarm-clock/
├── alarm_clock.py      # Core alarm logic (set, list, delete, trigger)
├── main.py             # CLI entry point using argparse
├── alarms.json         # Auto-generated; stores active alarms
├── alarm_sound.wav     # (Optional) custom alarm audio file
├── requirements.txt    # Third-party dependencies
└── README.md
```

### Module Breakdown

#### `alarm_clock.py` — Core Logic

| Function | Description |
|---|---|
| `load_alarms()` | Reads `alarms.json` and returns a list of alarm dicts |
| `save_alarms(alarms)` | Writes the alarm list back to `alarms.json` |
| `add_alarm(time_str, label)` | Validates the time, creates an alarm entry with a UUID, saves it, and starts a watcher thread |
| `delete_alarm(alarm_id)` | Removes an alarm by ID and updates the file |
| `list_alarms()` | Prints all scheduled alarms in a readable table |
| `watch_alarm(alarm)` | Runs in a background thread; sleeps until the target time then calls `trigger_alarm()` |
| `trigger_alarm(alarm)` | Plays the sound (or falls back to terminal bell + text), then removes the alarm from the store |
| `restore_alarms()` | Called on startup to re-arm alarms that were saved but not yet fired |

#### `main.py` — CLI Interface

```
usage: main.py <command> [options]

commands:
  set     Set a new alarm
  list    Show all scheduled alarms
  delete  Remove an alarm by ID
  start   Start the alarm daemon (keeps the process alive to fire alarms)
```

**Examples:**

```bash
python main.py set 07:30
python main.py set 07:30 --label "Morning standup"
python main.py list
python main.py delete <alarm-id>
python main.py start   # blocks; fires any pending alarms
```

### Implementation Steps

1. **Scaffold files** — create `alarm_clock.py`, `main.py`, `requirements.txt`
2. **JSON persistence** — implement `load_alarms` / `save_alarms` using `alarms.json`
3. **Add alarm** — parse and validate `HH:MM`, generate UUID, persist, spawn watcher thread
4. **Watcher thread** — compute seconds until alarm fires, `time.sleep()`, then call `trigger_alarm`
5. **Trigger** — try `playsound`, fall back to `print + \a` if unavailable
6. **List / Delete** — read JSON, display or remove by ID, save
7. **Restore on startup** — on `start` command, load all saved alarms and re-arm any that haven't fired
8. **CLI wiring** — wire subcommands in `main.py` using `argparse.add_subparsers()`

---

## Steps to Run

### 1. Clone the repository

```bash
git clone https://github.com/mamatagupta1411/alarm-clock.git
cd alarm-clock
```

### 2. (Recommended) Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set an alarm

```bash
# Set an alarm for 07:30 with a label
python main.py set 07:30 --label "Wake up"

# Set an alarm without a label
python main.py set 14:00
```

### 5. List alarms

```bash
python main.py list
```

### 6. Delete an alarm

```bash
# Copy the ID shown by `list`, then:
python main.py delete <alarm-id>
```

### 7. Start the alarm daemon

Keep this running in a terminal — it will fire alarms at their scheduled times:

```bash
python main.py start
```

---

## Steps to Test

### Manual smoke test

```bash
# Set an alarm 1–2 minutes from now
python main.py set 07:35 --label "Test alarm"

# Verify it appears
python main.py list

# Start the daemon and wait
python main.py start
# Expected: alarm fires at 07:35 with sound or terminal bell
```

### Unit tests (once test files are added)

```bash
pip install pytest
pytest tests/ -v
```

### Key test cases to cover

| Test | What to verify |
|---|---|
| Valid time parsing | `07:30` is accepted, `25:00` / `abc` are rejected |
| Alarm persistence | `alarms.json` is created and contains the new alarm after `set` |
| List output | Correct alarms are printed after `set` |
| Delete | Alarm is removed from `alarms.json` after `delete` |
| Trigger (mock) | `trigger_alarm()` calls `playsound` or fallback without error |
| Restore on start | Alarms saved in a previous run are re-armed on `start` |

---

## Notes

- Alarm times are interpreted as **today** if the time is still in the future; if the time has already passed for today the alarm will not fire until the next matching time is manually re-set.
- The `playsound` library requires `gstreamer` on Linux. If you hit issues, remove it from `requirements.txt` and the fallback (terminal bell + printed message) will be used automatically.
- All alarm state lives in `alarms.json` in the project directory. Delete this file to reset all alarms.
