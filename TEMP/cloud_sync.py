import os
import bpy
from google.cloud import storage


# STEP 1: Tell Python where your key is
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = (
    r"C:\Users\bamar\Documents\GCLOUD-KEYS/freeling-core-key.json"
)


# STEP 2: Connect to GCP
client = storage.Client()
bucket = client.get_bucket("freeling-core-data")

# STEP 3: Upload your current .blend file
blend_file_path = bpy.data.filepath
if blend_file_path:
    filename = os.path.basename(blend_file_path)
    blob = bucket.blob(f"blender_exports/{filename}")
    blob.upload_from_filename(blend_file_path)
    print(f"Uploaded {filename} to blender_exports/{filename}")
else:
    print("No file saved yet. Please save your Blender file first.")
