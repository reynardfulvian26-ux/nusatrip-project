"""Scraper berita wisata: patuh robots.txt, jeda antar permintaan, cleaning, deduplikasi.

python -m src.scraper.scrape
Hasil: data/raw_articles.csv, data/articles.csv, data/scrape_stats.json, tabel scraped_articles.
"""
import csv
import html
import json
import re
import time
from urllib import robotparser
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup
from sqlalchemy import select

from ..config import ROOT
from ..db import ScrapedArticle, Session, init_db

UA = "NusaTripBot/1.0 (proyek edukasi)"
JEDA = 2.0
KUNCI = re.compile(r"wisata|turis|pariwisata|liburan|pantai|gunung|pulau|desa|candi|destinasi|travel|trip|danau|museum", re.I)
KOLOM = ["judul", "tanggal", "kategori", "ringkasan", "url", "sumber"]
_robots: dict[str, robotparser.RobotFileParser] = {}


def bersihkan(teks: str) -> str:
    teks = BeautifulSoup(html.unescape(teks or ""), "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", teks).strip()


def url_bersih(url: str) -> str:
    u = urlsplit(url.strip())
    return urlunsplit((u.scheme, u.netloc.lower(), u.path, "", ""))


def boleh(url: str) -> bool:
    u = urlsplit(url)
    base = f"{u.scheme}://{u.netloc}"
    if base not in _robots:
        rp = robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=15)
            if r.status_code >= 500 or r.status_code in (401, 403):
                rp.disallow_all = True
            else:
                rp.parse(r.text.splitlines() if r.ok else [])
        except requests.RequestException:
            rp.disallow_all = True
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def ambil(url: str) -> str:
    if not boleh(url):
        raise PermissionError(f"ditolak robots.txt: {url}")
    for coba in range(3):
        time.sleep(JEDA * (coba + 1))
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
            r.raise_for_status()
            return r.text
        except requests.RequestException:
            if coba == 2:
                raise
    return ""


def parse_rss(xml: str, sumber: str) -> list[dict]:
    soup = BeautifulSoup(xml, "xml")
    teks = lambda item, tag: item.find(tag).get_text() if item.find(tag) else ""
    return [{"judul": teks(i, "title"), "tanggal": teks(i, "pubDate"), "kategori": teks(i, "category") or "wisata",
             "ringkasan": teks(i, "description"), "url": teks(i, "link"), "sumber": sumber}
            for i in soup.find_all("item")]


def parse_html(page: str, cfg: dict) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    links = [url_bersih(urljoin(cfg["url"], a["href"])) for a in soup.find_all("a", href=True)]
    return list(dict.fromkeys(l for l in links if cfg["pola_link"] in l and l != url_bersih(cfg["url"])))[:15]


def parse_artikel(page: str, url: str, sumber: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")

    def meta(*nama):
        for n in nama:
            tag = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n})
            if tag and tag.get("content"):
                return tag["content"]
        return ""

    return {"judul": meta("og:title") or (soup.title.get_text() if soup.title else ""),
            "tanggal": meta("article:published_time", "publishdate", "content_PublishedDate"),
            "kategori": meta("article:section") or "wisata",
            "ringkasan": meta("og:description", "description"), "url": url, "sumber": sumber}


def cleaning(rows: list[dict]) -> tuple[list[dict], dict]:
    urls, juduls, hasil = set(), set(), []
    stat = {"mentah": len(rows), "duplikat": 0, "tidak_lengkap": 0, "bukan_wisata": 0}
    for r in rows:
        r = {k: bersihkan(r.get(k, "")) if k != "url" else url_bersih(r.get(k, "")) for k in KOLOM}
        if not r["judul"] or not r["url"].startswith("http") or len(r["ringkasan"]) < 30:
            stat["tidak_lengkap"] += 1
        elif r["url"] in urls or r["judul"].lower() in juduls:
            stat["duplikat"] += 1
        elif not KUNCI.search(f"{r['judul']} {r['ringkasan']}"):
            stat["bukan_wisata"] += 1
        else:
            urls.add(r["url"])
            juduls.add(r["judul"].lower())
            r["judul"], r["ringkasan"] = r["judul"][:300], r["ringkasan"][:600]
            hasil.append(r)
    stat["bersih"] = len(hasil)
    return hasil, stat


def tulis_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, KOLOM, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def simpan(rows: list[dict]) -> int:
    with Session() as s:
        ada = set(s.scalars(select(ScrapedArticle.url)))
        baru = [ScrapedArticle(**r) for r in rows if r["url"] not in ada]
        s.add_all(baru)
        s.commit()
    return len(baru)


def jalankan() -> dict:
    init_db()
    raw, sumber_stat = [], {}
    for cfg in json.loads((ROOT / "data" / "sources.json").read_text("utf-8")):
        berhasil = gagal = 0
        try:
            page = ambil(cfg["url"])
            if cfg["tipe"] == "rss":
                items = parse_rss(page, cfg["sumber"])
                raw += items
                berhasil = len(items)
            else:
                for link in parse_html(page, cfg):
                    try:
                        raw.append(parse_artikel(ambil(link), link, cfg["sumber"]))
                        berhasil += 1
                    except (requests.RequestException, PermissionError) as e:
                        gagal += 1
                        print("  gagal:", e)
        except (requests.RequestException, PermissionError) as e:
            gagal += 1
            print(f"{cfg['sumber']} gagal: {e}")
        sumber_stat[cfg["sumber"]] = {"berhasil": berhasil, "gagal": gagal}
        print(f"{cfg['sumber']}: {berhasil} berhasil, {gagal} gagal")
    bersih, stat = cleaning(raw)
    tulis_csv(ROOT / "data" / "raw_articles.csv", raw)
    tulis_csv(ROOT / "data" / "articles.csv", bersih)
    stat.update(masuk_database=simpan(bersih), sumber=sumber_stat)
    (ROOT / "data" / "scrape_stats.json").write_text(json.dumps(stat, indent=2), "utf-8")
    return stat


if __name__ == "__main__":
    print(json.dumps(jalankan(), indent=2))
