import sys
import os

freelings_path = os.path.expanduser("C:/Users/bamar/Desktop/FREELINGS")
if freelings_path not in sys.path:
    sys.path.append(freelings_path)


import importlib

# Import all modules
import freeling_core
import freeling_loader
import freeling_world
import freeling_snapshot

# Reload to apply any edits made since last run
importlib.reload(freeling_core)
importlib.reload(freeling_loader)
importlib.reload(freeling_world)
importlib.reload(freeling_snapshot)

# STEP 1: Initialize the world
print("\n🌍 Initializing world...")
world = freeling_world.create_world()

# STEP 2: Load base logic
print("🧠 Loading core logic...")
freeling_core.initialize(world)

# STEP 3: Run one simulation tick
print("⏱️ Running simulation tick...")
freeling_core.tick(world)

# STEP 4: Save snapshot
print("💾 Saving snapshot...")
freeling_snapshot.save_snapshot(world, "freeling-core-snapshot.json")

# STEP 5: Load snapshot into new world
print("🔄 Reloading snapshot...")
new_world = freeling_snapshot.load_snapshot("freeling-core-snapshot.json")

# STEP 6: Tick the reloaded world
print("🔁 Ticking loaded snapshot...")
freeling_core.tick(new_world)

print("✅ Test complete. Snapshot and reload successful.")
