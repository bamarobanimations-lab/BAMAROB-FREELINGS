#!/usr/bin/env python3
"""
core_world.py — minimal world engine for THE PROJECT

Implements:
- World.tick(dt): sense -> think -> act -> resolve -> log
- Entity base with free-will-ish goals (curiosity/social/energy)
- ReproductionQueue (FIFO; births on every 4th stored coupling)
- Presets: Comet Aquarium (empty start), Town Variant

Notes:
- Keep it lightweight; we’ll iterate behaviors later.
"""
from __future__ import annotations
import math, random, time
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional

# ---- Config -----------------------------------------------------------------
DEFAULT_SEED = 42
AQUARIUM_START_COUNT = 10
WORLD_SIZE = (100.0, 100.0)  # x,y bounds


# ---- Entity -----------------------------------------------------------------
@dataclass
class MemoryItem:
    t: int
    event: str
    data: dict


@dataclass
class Entity:
    eid: int
    name: str
    x: float
    y: float
    energy: float = 100.0
    mood: float = 0.0
    age: int = 0
    traits: Dict[str, float] = field(
        default_factory=lambda: {"curiosity": 0.6, "sociability": 0.4}
    )
    memory: List[MemoryItem] = field(default_factory=list)

    def sense(self, world: "World") -> Dict:
        # Nearby entities within radius
        near = []
        for e in world.entities:
            if e.eid == self.eid:
                continue
            if (e.x - self.x) ** 2 + (e.y - self.y) ** 2 <= 8**2:
                near.append(e.eid)
        return {"nearby": near, "energy": self.energy}

    def think(self, obs: Dict) -> Dict:
        # Simple utility: explore if curious or move toward others if sociable (and energy allows)
        goal = "idle"
        if self.energy > 15:
            if (
                len(obs["nearby"]) > 0
                and self.traits["sociability"] >= self.traits["curiosity"]
            ):
                goal = "socialize"
            else:
                goal = "explore"
        return {"goal": goal}

    def act(self, world: "World", plan: Dict) -> None:
        g = plan["goal"]
        if g == "explore":
            # random walk
            ang = random.random() * 2 * math.pi
            self.x = max(0.0, min(WORLD_SIZE[0], self.x + math.cos(ang) * 1.5))
            self.y = max(0.0, min(WORLD_SIZE[1], self.y + math.sin(ang) * 1.5))
            self.energy -= 1.0
            self.mood += 0.02
        elif g == "socialize":
            self.mood += 0.05
            self.energy -= 0.5
        else:
            self.mood += 0.0  # idle
            self.energy -= 0.2
        # decay/age
        self.age += 1
        self.mood = max(-1.0, min(1.0, self.mood))
        if self.energy < 0:
            self.energy = 0

    def log(self, t: int, event: str, data: dict) -> None:
        self.memory.append(MemoryItem(t=t, event=event, data=data))
        # keep last N
        if len(self.memory) > 64:
            self.memory.pop(0)


# ---- Reproduction Queue (Town rule) -----------------------------------------
@dataclass
class Couple:
    a: int
    b: int
    t: int


@dataclass
class ReproductionQueue:
    stored: List[Couple] = field(default_factory=list)
    births: int = 0

    def store(self, a: int, b: int, t: int):
        self.stored.append(Couple(a=a, b=b, t=t))

    def should_birth(self) -> bool:
        # Birth on every 4th stored coupling
        return len(self.stored) > 0 and (len(self.stored) % 4 == 0)

    def pop_for_birth(self) -> Optional[Couple]:
        if self.should_birth():
            self.births += 1
            return self.stored.pop(0)  # FIFO
        return None


# ---- World ------------------------------------------------------------------
@dataclass
class World:
    seed: int = DEFAULT_SEED
    tick_count: int = 0
    entities: List[Entity] = field(default_factory=list)
    mode: str = "aquarium"  # "aquarium" or "town"
    repro: ReproductionQueue = field(default_factory=ReproductionQueue)

    def reset(self, preset: str = "aquarium"):
        random.seed(self.seed)
        self.tick_count = 0
        self.entities = []
        self.mode = preset
        if preset == "aquarium":
            for i in range(AQUARIUM_START_COUNT):
                self.entities.append(
                    Entity(
                        eid=i,
                        name=f"F{i}",
                        x=random.uniform(0, WORLD_SIZE[0]),
                        y=random.uniform(0, WORLD_SIZE[1]),
                    )
                )
        elif preset == "town":
            for i in range(6):  # smaller start; town grows via queue rule
                self.entities.append(
                    Entity(
                        eid=i,
                        name=f"T{i}",
                        x=random.uniform(40, 60),
                        y=random.uniform(40, 60),
                        traits={"curiosity": 0.3, "sociability": 0.7},
                    )
                )

    def step(self, dt: float = 1.0):
        t = self.tick_count
        # sense/think/act
        for e in list(self.entities):
            obs = e.sense(self)
            plan = e.think(obs)
            e.act(self, plan)
            e.log(
                t,
                plan["goal"],
                {"x": e.x, "y": e.y, "energy": e.energy, "mood": e.mood},
            )

        # simple pairing heuristic (town mode): pair nearest neighbors randomly and store couplings
        if self.mode == "town" and len(self.entities) >= 2:
            ids = [e.eid for e in self.entities if e.energy > 10]
            random.shuffle(ids)
            for i in range(0, len(ids) - 1, 2):
                a, b = ids[i], ids[i + 1]
                self.repro.store(a, b, t)

            couple = self.repro.pop_for_birth()
            if couple:
                new_id = max(e.eid for e in self.entities) + 1
                parent_a = next((e for e in self.entities if e.eid == couple.a), None)
                parent_b = next((e for e in self.entities if e.eid == couple.b), None)
                # child traits = simple average (we’ll improve later)
                traits = {"curiosity": 0.5, "sociability": 0.5}
                if parent_a and parent_b:
                    traits["curiosity"] = (
                        parent_a.traits.get("curiosity", 0.5)
                        + parent_b.traits.get("curiosity", 0.5)
                    ) / 2
                    traits["sociability"] = (
                        parent_a.traits.get("sociability", 0.5)
                        + parent_b.traits.get("sociability", 0.5)
                    ) / 2
                self.entities.append(
                    Entity(
                        eid=new_id,
                        name=f"T{new_id}",
                        x=random.uniform(40, 60),
                        y=random.uniform(40, 60),
                        traits=traits,
                    )
                )

        self.tick_count += 1

    def run(self, ticks: int = 10, preset: str = "aquarium"):
        self.reset(preset=preset)
        for _ in range(ticks):
            self.step(1.0)
        # summary for snapshots/weekly digests
        return {
            "ticks": self.tick_count,
            "entity_count": len(self.entities),
            "mode": self.mode,
            "repro_stored": len(self.repro.stored),
            "repro_births": self.repro.births,
        }
