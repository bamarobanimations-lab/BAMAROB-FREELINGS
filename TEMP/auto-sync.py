import bpy
import os
from google.cloud import storage
from google.oauth2 import service_account

# === PATH TO YOUR JSON KEY ===
key_path = r"C:\Users\bamar\Documents\GCLOUD-KEYS\freeling-core-key.json"

# === SET UP CLIENT ===
credentials = service_account.Credentials.from_service_account_file(key_path)
client = storage.Client(credentials=credentials)
bucket = client.get_bucket("freeling-core-data")


# === HANDLER FUNCTION (RUNS ON SAVE) ===
def upload_blend_file(dummy):
    blend_file_path = bpy.data.filepath
    if blend_file_path:
        filename = os.path.basename(blend_file_path)
        blob = bucket.blob(f"blender_exports/{filename}")
        blob.upload_from_filename(blend_file_path)
        print(f"[CLOUD SYNC] Uploaded: {filename}")
    else:
        print("[CLOUD SYNC] Save the file first before syncing.")


# === ADD HANDLER (ONLY ONCE) ===
if upload_blend_file not in bpy.app.handlers.save_post:
    bpy.app.handlers.save_post.append(upload_blend_file)
    print("[CLOUD SYNC] Auto-upload is now enabled on file save.")
else:
    print("[CLOUD SYNC] Handler already active.")
