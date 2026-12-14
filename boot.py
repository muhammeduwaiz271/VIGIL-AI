"""Portable entry. Isolated CPython ignores user site and PYTHONPATH."""
import sys
from pathlib import Path
import os
import time
start = time.perf_counter()
home = Path(__file__).resolve().parent
sys.path.insert(0,str(home))
if "--check" in sys.argv:
    log = Path(os.environ["LOCALAPPDATA"])/"VigilAI"/"selfcheck.txt"
    log.parent.mkdir(exist_ok=True,parents=True)
    sys.stdout = sys.stderr = log.open("w",encoding="utf8",buffering=1)
from launch_vigil import main
main()
