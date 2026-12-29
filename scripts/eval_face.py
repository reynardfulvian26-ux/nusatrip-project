"""Metrik wajah: precision, recall, F1, FAR, FRR.
Susunan folder: data/faces/enroll/<nama>/*.jpg  dan  data/faces/test/<nama atau unknown>/*.jpg
python -m scripts.eval_face
"""
from pathlib import Path

from src import config
from src.perception.face_service import cocokkan, embedding_wajah

root = config.ROOT / "data" / "faces"
foto = lambda d: [p for p in d.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
daftar = [(d.name, e) for d in (root / "enroll").iterdir() for f in foto(d) if (e := embedding_wajah(f.read_bytes()))]
tp = fp = fn = tn = 0
for d in (root / "test").iterdir():
    for f in foto(d):
        e = embedding_wajah(f.read_bytes())
        hit = cocokkan(e, daftar) if e else None
        tebak = hit[0] if hit else "unknown"
        if d.name == "unknown":
            tn += tebak == "unknown"
            fp += tebak != "unknown"
        elif tebak == d.name:
            tp += 1
        else:
            fn += 1
            fp += tebak != "unknown"
bagi = lambda a, b: a / b if b else 0.0
p, r = bagi(tp, tp + fp), bagi(tp, tp + fn)
print(f"TP={tp} FP={fp} FN={fn} TN={tn}")
print(f"Precision={p:.3f} Recall={r:.3f} F1={bagi(2 * p * r, p + r):.3f}")
print(f"FAR={bagi(fp, fp + tn):.3f} FRR={bagi(fn, fn + tp):.3f} (ambang {config.FACE_THRESHOLD})")
