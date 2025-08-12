"""
Optional wrapper that simply delegates to core/core_simulation.py.
Keeps legacy entrypoints working if anything still points at core_loader.py.
"""

from core.core_simulation import main

if __name__ == "__main__":
    raise SystemExit(main())
