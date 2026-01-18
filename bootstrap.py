import sys
from pathlib import Path

gdbscripts_path = Path(__file__).parent / "src"
sys.path.insert(0, str(gdbscripts_path))