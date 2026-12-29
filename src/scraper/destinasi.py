"""Pengetahuan per destinasi (Wikipedia Indonesia, CC BY-SA) + tautan untuk jawaban NARA.

python -m src.scraper.destinasi
"""
import time

import requests
from sqlalchemy import select

from ..db import ScrapedArticle, Session, TripPackage, init_db, now

API = "https://id.wikipedia.org/w/api.php"
UA = {"User-Agent": "NusaTripBot/1.0 (proyek edukasi)"}

# destinasi di database -> judul halaman Wikipedia (ubah di sini jika meleset)
JUDUL = {
    "Labuan Bajo": "Labuan Bajo", "Raja Ampat": "Kepulauan Raja Ampat",
    "Karimunjawa": "Kepulauan Karimunjawa", "Kepulauan Derawan": "Kepulauan Derawan",
    "Pulau Pahawang": "Pulau Pahawang", "Gunung Bromo": "Gunung Bromo",
    "Gunung Rinjani": "Gunung Rinjani", "Dataran Tinggi Dieng": "Dataran Tinggi Dieng",
    "Gunung Kerinci": "Gunung Kerinci", "Gunung Papandayan": "Gunung Papandayan",
    "Yogyakarta": "Borobudur", "Tana Toraja": "Kabupaten Tana Toraja",
    "Desa Kanekes": "Kanekes, Leuwidamar, Lebak", "Ubud": "Ubud", "Trowulan": "Trowulan",
    "Pangandaran": "Kabupaten Pangandaran", "Sukabumi": "Kabupaten Sukabumi",
    "Gunungkidul": "Gua Pindul", "Kawah Ijen": "Kawah Ijen", "Loksado": "Loksado",
    "Pulau Sumba": "Pulau Sumba", "Danau Toba": "Danau Toba",
    "Tanjung Puting": "Taman Nasional Tanjung Puting", "Wakatobi": "Kabupaten Wakatobi",
    "Belitung": "Pulau Belitung", "Nusa Penida": "Nusa Penida",
    "Gili Trawangan": "Gili Trawangan", "Ciwidey": "Ciwidey", "Lembah Harau": "Lembah Harau",
    "Pantai Selatan Yogyakarta": "Pantai Parangtritis",
}


def ambil_halaman(judul: str) -> dict | None:
    """{judul, ringkasan, url} atau None jika halaman tidak ada."""
    for coba in range(4):
        r = requests.get(API, headers=UA, timeout=20, params={
            "action": "query", "format": "json", "formatversion": 2, "redirects": 1, "titles": judul,
            "prop": "extracts|info", "exintro": 1, "explaintext": 1, "inprop": "url"})
        if r.status_code != 429 or coba == 3:
            break
        jeda = r.headers.get("Retry-After", "")
        time.sleep(min(int(jeda) if jeda.isdigit() else 10 * (coba + 1), 60))  # server minta pelan
    r.raise_for_status()
    hal = r.json()["query"]["pages"][0]
    teks = " ".join(hal.get("extract", "").split())
    if hal.get("missing") or len(teks) < 60:
        return None
    return {"judul": hal["title"], "ringkasan": teks[:1200], "url": hal["fullurl"]}


def simpan(destinasi: str, hal: dict):
    kunci = f"info:{destinasi}"
    with Session() as s:
        row = (s.scalar(select(ScrapedArticle).where(ScrapedArticle.kategori == kunci))
               or s.scalar(select(ScrapedArticle).where(ScrapedArticle.url == hal["url"]))
               or ScrapedArticle(url=hal["url"]))
        row.kategori, row.sumber, row.diambil_pada = kunci, "Wikipedia", now()
        row.judul, row.ringkasan, row.url = hal["judul"], hal["ringkasan"], hal["url"]
        s.add(row)
        s.commit()


def jalankan():
    init_db()
    with Session() as s:
        daftar = sorted(set(s.scalars(select(TripPackage.destinasi))))
    gagal = []
    for d in daftar:
        try:
            hal = ambil_halaman(JUDUL.get(d, d))
            if hal:
                simpan(d, hal)
                print(f"OK    {d} -> {hal['url']}")
            else:
                gagal.append(d)
                print(f"TIDAK ADA  {d} (judul: {JUDUL.get(d, d)})")
        except requests.RequestException as e:
            gagal.append(d)
            kode = getattr(e.response, "status_code", "")
            print(f"GAGAL {d}: {type(e).__name__} {kode}")
        time.sleep(3)
    print(f"\n{len(daftar) - len(gagal)} dari {len(daftar)} destinasi tersimpan. Belum: {', '.join(gagal) or '-'}")


def info_destinasi(destinasi: str) -> str:
    with Session() as s:
        row = s.scalar(select(ScrapedArticle).where(ScrapedArticle.kategori == f"info:{destinasi}"))
        return row.ringkasan[:150] if row else ""


def tautan_destinasi(destinasi: str) -> list[dict]:
    """Halaman Wikipedia destinasi + maks. 1 berita yang judulnya menyebut destinasi itu."""
    with Session() as s:
        info = s.scalar(select(ScrapedArticle).where(ScrapedArticle.kategori == f"info:{destinasi}"))
        berita = s.scalar(select(ScrapedArticle).where(
            ~ScrapedArticle.kategori.like("info:%"), ScrapedArticle.judul.ilike(f"%{destinasi}%"))
            .order_by(ScrapedArticle.diambil_pada.desc()).limit(1))
    return [{"judul": a.judul, "url": a.url, "sumber": a.sumber, "tanggal": a.tanggal or ""}
            for a in (info, berita) if a]


def lengkapi(hasil: dict) -> dict:
    """Samakan kartu dengan paket yang disebut di jawaban, lalu tempelkan tautannya."""
    with Session() as s:
        paket = {p.id: p for p in s.scalars(select(TripPackage))}
    teks = hasil["reply"].lower()
    disebut = sorted((teks.find(p.nama.lower()), p.id) for p in paket.values() if p.nama.lower() in teks)
    ids = [i for _, i in disebut][:3] or hasil["paket_ids"]
    links = [l for i in ids for l in tautan_destinasi(paket[i].destinasi)] + hasil["links"]
    return {**hasil, "paket_ids": ids, "links": list({l["url"]: l for l in links}.values())[:6]}


if __name__ == "__main__":
    jalankan()