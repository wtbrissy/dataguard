"""Lightweight, local CSV data-contract validation."""
__version__ = "0.2.0"
from .core import validate, profile, drift

__all__ = ["validate", "profile", "drift"]
