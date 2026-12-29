"""Sapaan lewat wajah (InsightFace). Formalitas, BUKAN autentikasi keamanan."""
import logging
from functools import lru_cache

import cv2
import numpy as np

from .. import config

log = logging.getLogger("face")


@lru_cache(maxsize=1)
def _app():
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name=config.FACE_MODEL, allowed_modules=["detection", "recognition"],
                       providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(320, 320))
    return app


def decode(data: bytes) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("File bukan gambar yang valid")
    return img


def embedding_wajah(data: bytes) -> list[float] | None:
    """Embedding wajah terbesar, atau None jika tidak ada wajah."""
    faces = _app().get(decode(data))
    if not faces:
        return None
    f = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
    return [float(v) for v in f.normed_embedding]


def ada_wajah(data: bytes) -> bool:
    return embedding_wajah(data) is not None


def cocokkan(emb: list[float], daftar: list[tuple[int, list[float]]], ambang: float | None = None):
    """(id, skor) paling mirip di atas ambang, atau None. Embedding sudah ternormalisasi."""
    ambang = config.FACE_THRESHOLD if ambang is None else ambang
    best = max(((i, float(np.dot(emb, e))) for i, e in daftar), key=lambda x: x[1], default=None)
    return best if best and best[1] >= ambang else None
