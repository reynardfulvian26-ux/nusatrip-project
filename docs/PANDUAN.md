# Pengujian

## Black-box (isi kolom Hasil saat menguji)
| No | Skenario | Diharapkan | Hasil |
|---|---|---|---|
| 1 | Isi nama, lewati kamera | Masuk dashboard, NARA menyapa nama | |
| 2 | Pindai wajah dengan "Ingat saya", keluar, pindai lagi | Nama dikenali | |
| 3 | Kamera tanpa wajah | Pesan "Wajah tidak terlihat" | |
| 4 | "Pantai budget 2 juta 3 hari" | Katalog kiri terfilter | |
| 5 | Tekan mikrofon, bicara, diam | Terkirim otomatis | |
| 6 | "Berita wisata terbaru" setelah scraping | Tautan berita muncul | |
| 7 | Isi form lalu pesan | Tersimpan, terbuka WhatsApp | |
| 8 | Pesan melebihi sisa kursi | Ditolak | |
| 9 | #admin dengan token salah | Ditolak | |
| 10 | Tampilan HP | Rapi, chat bisa dibuka | |

## Metrik
- Wajah: `python -m scripts.eval_face` (minta izin pemilik foto)
- Suara: `python -m scripts.eval_wer`
- Scraping: `python -m src.scraper.scrape`, lihat `data/scrape_stats.json`
- UAT: 5-10 responden, CSV `responden,q1,...,q10`, lalu `python scripts/sus_score.py sus.csv`
