"""Word Error Rate. Isi data/audio/referensi.csv (kolom: file,teks). python -m scripts.eval_wer"""
import csv
import re

import jiwer

from src import config
from src.perception.speech_service import transkripsi

folder = config.ROOT / "data" / "audio"
norm = lambda t: " ".join(re.sub(r"[^\w\s]", " ", t.lower()).split())
ref, hyp = [], []
with open(folder / "referensi.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        h = transkripsi((folder / r["file"]).read_bytes())
        ref.append(norm(r["teks"]))
        hyp.append(norm(h))
        print(f"{r['file']}: {h}  (WER {jiwer.wer(ref[-1], hyp[-1]):.2f})")
print(f"\nWER keseluruhan: {jiwer.wer(ref, hyp):.3f} dari {len(ref)} sampel")
