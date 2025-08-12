import os
import json
from datetime import datetime

# Define the snapshot folder path
SNAPSHOT_FOLDER = os.path.join(os.path.expanduser("~"), "Desktop", "FREELINGS", "SNAPSHOTS")

def save_snapshot(data):
    """Save a snapshot of the simulation state to a JSON file."""
    os.makedirs(SNAPSHOT_FOLDER, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"freeling_state_{timestamp}.json"
    path = os.path.join(SNAPSHOT_FOLDER, filename)

    with open(path, 'w') as f:
        json.dump(data, f, indent=4)
    
    print(f"✅ Snapshot saved: {filename}")
    return path

def get_latest_snapshot_file():
    """Return the filename of the most recent snapshot in the folder."""
    try:
        files = [
            f for f in os.listdir(SNAPSHOT_FOLDER)
            if f.startswith("freeling_state_") and f.endswith(".json")
        ]
        files.sort(reverse=True)
        return os.path.join(SNAPSHOT_FOLDER, files[0]) if files else None
    except Exception as e:
        print(f"⚠️ Error fetching latest snapshot: {e}")
        return None

def load_latest_snapshot():
    """Load and return the most recent snapshot as a Python dictionary."""
    latest_file = get_latest_snapshot_file()
    if not latest_file:
        print("⚠️ No snapshot found.")
        return None
    
    with open(latest_file, 'r') as f:
        data = json.l
