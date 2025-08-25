#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from core_world import World


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", choices=["aquarium", "town"], default="aquarium")
    ap.add_argument("--ticks", type=int, default=20)
    args = ap.parse_args()

    w = World()
    summary = w.run(ticks=args.ticks, preset=args.preset)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
