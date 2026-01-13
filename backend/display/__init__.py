"""Whisplay client module - display and audio control"""

from .display_client import DisplayClient
from .audio_client import AudioClient

__all__ = ["DisplayClient", "AudioClient"]
