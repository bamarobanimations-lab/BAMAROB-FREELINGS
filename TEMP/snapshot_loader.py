import bpy
import os
import json
from google.cloud import storage
from google.oauth2 import service_account

# === SETUP CREDENTIALS ===
key_path = r"C:\Users\bamar\Documents\GCLOUD-KEYS\freeling-core-key.json"
credentials = service_account.Credentials.from_service_account_file(key_path)
client = storage.Client(credentials=credentials)
bucket = client.get_bucket("freeling-core-data")

# === GET LATEST SNAPSHOT FILE ===
blobs = bucket.list_blobs(prefix="FREELING_CORE_STORAGE/")
snapshots = [b.name for b in blobs if b.name.endswith(".json")]
if not snapshots:
    print("[LOADER] No snapshots found in cloud.")
else:
    latest_file = sorted(snapshots)[-1]
    local_path = os.path.join(
        os.path.expanduser("~"),
        "Desktop",
        "FREELINGS",
        "SNAPSHOTS",
        os.path.basename(latest_file),
    )

    # === DOWNLOAD FILE ===
    blob = bucket.blob(latest_file)
    blob.download_to_filename(local_path)
    print(f"[LOADER] Downloaded snapshot: {latest_file}")

    # === LOAD JSON CONTENT ===
    with open(local_path, "r") as f:
        data = json.load(f)

    # === UPDATE VISUAL FREELINGS ===
    for freeling_data in data.get("freelings", []):
        freeling_id = freeling_data.get("id")
        mood = freeling_data.get("mood")
        location = freeling_data.get("location", [0, 0])

        # Attempt to find object named after the Freeling ID
        obj = bpy.data.objects.get(freeling_id)
        if obj:
            obj.location.x = location[0]
            obj.location.y = location[1]
            # Optionally, change color or custom property for mood
            obj["mood"] = mood
            print(f"[LOADER] Updated {freeling_id} → Pos: {location}, Mood: {mood}")
        else:
            print(f"[LOADER] Object '{freeling_id}' not found in scene.")
