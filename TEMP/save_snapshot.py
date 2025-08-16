import os
import time
import json

# --- Create the timestamped filename ---
timestamp = time.strftime("%Y%m%d_%H%M%S")
filename = f"snapshot_{timestamp}.json"

# --- Build the full path ---
save_dir = os.path.join(os.path.expanduser("~"), "Desktop", "FREELINGS", "SNAPSHOTS")
if not os.path.exists(save_dir):
    os.makedirs(save_dir)  # Make sure the directory exists

full_path = os.path.join(save_dir, filename)

# --- Example data to save (replace with your real snapshot data) ---
data = {
    "status": "snapshot saved",
    "time": timestamp,
    "freelings": [],  # Insert your actual freeling data here
}

# --- Save the file ---
with open(full_path, "w") as f:
    json.dump(data, f, indent=2)

print(f"[FREELING SNAPSHOT] Saved to: {full_path}")
