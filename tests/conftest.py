import sys
from pathlib import Path

# make `flightlog` and the test helpers importable without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
