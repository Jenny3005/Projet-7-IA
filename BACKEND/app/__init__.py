"""API de démonstration HandVision : reçoit une image, renvoie le geste reconnu par le CNN."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE / "shared") not in sys.path:
    sys.path.insert(0, str(RACINE / "shared"))
