"""
Pathway Narrative Reasoning System
Track A - Kharagpur Data Science Hackathon 2026
"""

__version__ = "1.0.0"
__author__ = "Track A Team"

from . import ingest
from . import chunk
from . import embed
from . import retrieve
from . import reason
from . import classify
from . import utils

__all__ = [
    "ingest",
    "chunk",
    "embed",
    "retrieve",
    "reason",
    "classify",
    "utils",
]
