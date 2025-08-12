# core_freeling.py – Blender compatible + Copilot ready

import os
import sys

# 1. Add project root (contains /modules)
ROOT = r"C:\Users\bamar\Desktop\QUICK TRY"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# 2. Add Blender's site-packages (for external Python packages)
BLENDER_SITE_PACKAGES = r"C:\Program Files\Blender Foundation\Blender 3.6\3.6\python\lib\site-packages"
if BLENDER_SITE_PACKAGES not in sys.path:
    sys.path.append(BLENDER_SITE_PACKAGES)



# freeling_core.py
import random
import uuid
import json
from datetime import datetime

# Constants
MAX_MEMORY = 10
MUTATION_CHANCE = 0.1

# ENVIRONMENT ZONES (Used to seed Freelings in test)
ZONES = ["plains", "coastal", "forest", "highlands"]

# === CLASS DEFINITIONS ===

class Freeling:
    def __init__(self, location=None, parent_ids=None):
        self.id = str(uuid.uuid4())
        self.location = location or random.choice(ZONES)
        self.memory = []
        self.age = 0
        self.generation = 1
        self.parent_ids = parent_ids or []
        self.mood = random.choice(["curious", "calm", "agitated"])
        self.learn_rate = random.uniform(0.5, 1.5)
        self.mutation_history = []

    def think(self):
        thought = f"{self.mood}-{random.randint(0,999)}"
        self.store_memory(thought)
        self.age += 1

    def store_memory(self, data):
        if len(self.memory) >= MAX_MEMORY:
            self.memory.pop(0)
        self.memory.append(data)

    def mutate(self):
        if random.random() < MUTATION_CHANCE:
            mutation_type = random.choice(["mood", "learn_rate"])
            if mutation_type == "mood":
                old = self.mood
                self.mood = random.choice(["curious", "calm", "agitated", "joyful", "aloof"])
            elif mutation_type == "learn_rate":
                old = self.learn_rate
                self.learn_rate *= random.uniform(0.9, 1.1)
            self.mutation_history.append((mutation_type, datetime.now().isoformat()))

    def reproduce(self, other):
        child = Freeling(location=self.location, parent_ids=[self.id, other.id])
        child.generation = max(self.generation, other.generation) + 1
        return child

# === SNAPSHOT MANAGER ===

class Freeling:
    def __init__(self, id=None):
        self.id = id
        self.location = None
        self.memory = []
        self.age = 0
        self.mood = "neutral"

    def think(self):
        pass

    def mutate(self):
        pass

    def reproduce(self, other):
        # Just create a clone for now
        return Freeling()
        pass
    
    def perceive(self, event):
        """Handle a world event (minimal stub so world sim can call it)."""
        # Store the latest event (expand however you want later)
        self.last_event = event
        # Optionally keep a short event log:
        if not hasattr(self, "events"):
            self.events = []
        self.events.append(event)




class Snapshot:
    @staticmethod
    def save(population, tick, path="snapshots/"):
        data = {
            "tick": tick,
            "timestamp": datetime.now().isoformat(),
            "population": [vars(f) for f in population]
        }
        filename = f"{path}snapshot_tick_{tick}.json"
        with open(filename, "w") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def load(file_path):
        with open(file_path, "r") as f:
            data = json.load(f)
        return [Freeling.from_dict(fd) for fd in data["population"]]

# === RECONSTRUCTOR ===

def freeling_from_dict(data):
    f = Freeling()
    f.id = data["id"]
    f.location = data["location"]
    f.memory = data["memory"]
    f.age = data["age"]
