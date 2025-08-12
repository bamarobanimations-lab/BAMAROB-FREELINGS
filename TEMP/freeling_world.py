# world_env.py

import random
import time
import bpy
import sys
import os

# Add the Blender .blend file directory to the path
script_dir = os.path.dirname(bpy.data.filepath)
if script_dir not in sys.path:
    sys.path.append(script_dir)

from freeling_core import Freeling


class FreelingWorld:
    def __init__(self):
        self.freelings = []
        self.time = 0  # Simulated ticks
        self.environment_events = [
            "a glowing cube pulses nearby",
            "wind brushes against the wall",
            "a flickering light casts shadows",
            "a mechanical whir echoes faintly",
            "an object crashes in the distance"
        ]

    def add_freeling(self, freeling):
        self.freelings.append(freeling)

    def generate_event(self):
        return random.choice(self.environment_events)

    def tick(self):
        """Run one cycle of the simulation."""
        self.time += 1
        print(f"\n=== Tick {self.time} ===")
        event = self.generate_event()
        print(f"World event: {event}")

        for freeling in self.freelings:
            freeling.perceive(event)
            freeling.act()
            freeling.think(f"What do you make of: {event}")

    def run_simulation(self, ticks=3, delay=1.0):
        """Run the world for a number of cycles."""
        for _ in range(ticks):
            self.tick()
            time.sleep(delay)
    
    def create_world():
        """Create and return a basic starter world dictionary"""
        return {
            "name": "FreelingTown",
            "entities": [],
            "settings": {
                "tick": 0,
                "weather": "clear",
                "cycle": "day"
            }
        }

    
    
 

# === RUN TEST ===
if __name__ == "__main__":
    world = FreelingWorld()
    wiggles = Freeling("Wiggles")
    world.add_freeling(wiggles)
    world.run_simulation(ticks=5, delay=1.5)
