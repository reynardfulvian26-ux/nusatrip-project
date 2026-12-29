"""Skor System Usability Scale. CSV: responden,q1..q10 (nilai 1-5). python scripts/sus_score.py sus.csv"""
import csv
import sys

skor = []
with open(sys.argv[1], encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        n = [int(r[f"q{i}"]) for i in range(1, 11)]
        if not all(1 <= v <= 5 for v in n):
            sys.exit(f"Nilai harus 1-5: {r}")
        skor.append(2.5 * sum(v - 1 if i % 2 == 0 else 5 - v for i, v in enumerate(n)))
        print(r["responden"], skor[-1])
print(f"Rata-rata SUS: {sum(skor) / len(skor):.1f} dari {len(skor)} responden")
