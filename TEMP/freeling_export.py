import bpy
import json
import os

# === CONFIG ===

SNAPSHOT_FILE = r"C:/Users/bamar/Desktop/FREELINGS/SNAPSHOTS/freeling_snapshot_20250808_123132.json"


SCALE_BY_GENERATION = True
COLOR_BY_MOOD = True

MOOD_COLORS = {
    "curious":  (0.2, 0.8, 1.0, 1.0),
    "calm":     (0.5, 1.0, 0.5, 1.0),
    "agitated": (1.0, 0.3, 0.3, 1.0),
    "joyful":   (1.0, 0.8, 0.2, 1.0),
    "aloof":    (0.6, 0.6, 1.0, 1.0),
}

# === LOAD SNAPSHOT ===
try:
    with open(SNAPSHOT_FILE, "r") as f:
        data = json.load(f)
        freelings = data.get("population", [])
        if not freelings:
            print(f"[WARNING] No Freelings found in the snapshot!")
except FileNotFoundError:
    print("[ERROR] Snapshot file not found:", SNAPSHOT_FILE)
