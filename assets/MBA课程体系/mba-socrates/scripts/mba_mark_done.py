#!/usr/bin/env python3
"""
MBA Mark-Done Script

Updates mba_state.json after completing MBA questions.
Call this after finishing a study session to update the streak tracker.

Usage:
  python3 scripts/mba_mark_done.py 5          # Add 5 to total_done
  python3 scripts/mba_mark_done.py add 3      # Same as above
  python3 scripts/mba_mark_done.py set 50     # Set total_done to 50 exactly
  python3 scripts/mba_mark_done.py            # Default: add 1
"""
import json
import os
import sys
from datetime import date

SCRIPTS_DIR = os.path.expanduser("~/.hermes/scripts")
STATE_FILE = os.path.join(SCRIPTS_DIR, "mba_state.json")

def load_state():
    default = {
        "last_completed_date": None,
        "total_done": 0,
        "streak_days": 0,
    }
    if not os.path.exists(STATE_FILE):
        return default
    try:
        with open(STATE_FILE) as f:
            return {**default, **json.load(f)}
    except (json.JSONDecodeError, IOError):
        return default

def save_state(state):
    os.makedirs(SCRIPTS_DIR, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def main():
    state = load_state()
    today = date.today().isoformat()

    # Parse args
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        increment = 1
    elif args[0] == "add" and len(args) > 1:
        increment = int(args[1])
    elif args[0] == "set" and len(args) > 1:
        state["total_done"] = int(args[1])
        state["last_completed_date"] = today
        save_state(state)
        print(f"✅ Total_done set to {state['total_done']} for {today}")
        return
    else:
        try:
            increment = int(args[0])
        except ValueError:
            print(f"Usage: {sys.argv[0]} [add|set] <number>", file=sys.stderr)
            sys.exit(1)

    state["total_done"] += increment
    state["last_completed_date"] = today
    save_state(state)

    print(f"✅ Added {increment} questions. Total: {state['total_done']}/{260} (as of {today})")
    print(f"📅 Streak reset — tomorrow's reminder will be gentle!")

if __name__ == "__main__":
    main()
