"""Transkripsi suara bahasa Indonesia dengan faster-whisper (jalan lokal, CPU)."""
import io
from functools import lru_cache

from .. import config


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    return WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")


def transkripsi(data: bytes) -> str:
    segments, _ = _model().transcribe(
        io.BytesIO(data), language="id", vad_filter=True, beam_size=3,
        initial_prompt="NusaTrip open trip: Labuan Bajo, Raja Ampat, Bromo, Rinjani, Toraja, budget juta.")
    return " ".join(s.text.strip() for s in segments).strip()
