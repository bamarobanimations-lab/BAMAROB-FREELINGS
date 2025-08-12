import bpy
import os
import json
from datetime import datetime
from google.cloud import storage
from google.oauth2 import service_account

# === SETUP ===
key_path = r"C:\Users\bamar\Documents\GCLOUD-KEYS\freeling-core-key.json"
credentials = service_account.Credentials.from_service_account_file(key_path)
client = storage.Client(credentials=credentials)
bucket = client.get_bucket("freeling-core-data")

# === SIMULATED DATA FOR NOW ===
simulation_data = {
    "timestamp": datetime.utcnow().isoformat(),
    "tick": 42,
    "freelings": [
        {"id": "alpha", "mood": "curious", "location": [4, 7]},
        {"id": "beta", "mood": "annoyed", "location": [9, 2]}
    ]
}

# === WRITE TO LOCAL JSON FILE ===
filename = f"freeling_snapshot_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"


# === CUSTOM EXPORT LOCATION ===
export_dir = r"C:\Users\bamar\Desktop\FREELINGS"
os.makedirs(export_dir, exist_ok=True)
local_path = os.path.join(export_dir, filename)




with open(local_path, 'w') as f:
    json.dump(simulation_data, f, indent=2)
    print(f"[SIM SYNC] Saved local JSON: {filename}")

# === UPLOAD TO GOOGLE CLOUD ===
blob = bucket.blob(f"FREELING_CORE_STORAGE/{filename}")
blob.upload_from_filename(local_path)
print(f"[SIM SYNC] Uploaded to Cloud: FREELING_CORE_STORAGE/{filename}")
