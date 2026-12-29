"""Vercel entrypoint for the Retail Intelligence AI FastAPI application."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"

# The existing backend modules use top-level imports (core, rag, agents).
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from main import app  # noqa: E402
