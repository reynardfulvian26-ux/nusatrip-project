import json
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/t.db"
os.environ.update(GROQ_API_KEY="", LLM_API_KEY="", LLM_MODEL="", WA_NUMBER="6280000000000", ADMIN_TOKEN="token-uji-123456")

import pytest
from fastapi.testclient import TestClient

from src.agent import nara_agent
from src.api import main
from src.scraper import scrape


@pytest.fixture()
def c():
    main._hits.clear()
    with TestClient(main.app) as client:
        yield client


def data(c, **ubah):
    tgl = c.get("/api/paket/6").json()["jadwal"][0]["tanggal"]
    return {"package_id": 6, "nama": "Uji Coba", "tempat_lahir": "Bandung", "tanggal_lahir": "2000-01-02",
            "jenis_kelamin": "Perempuan", "jumlah_tiket": 2, "tanggal_berangkat": tgl, **ubah}


def test_30_paket_6_kategori(c):
    p = c.get("/api/paket").json()
    assert len(p) == 30 and len({x["kategori"] for x in p}) == 6


def test_chat_filter_budget_durasi(c):
    r = c.post("/api/chat", json={"pesan": "pantai budget 2 juta 3 hari", "nama": "Rey"}).json()
    semua = {p["id"]: p for p in c.get("/api/paket").json()}
    assert r["paket_ids"] and all(semua[i]["harga"] <= 2_000_000 and semua[i]["durasi_hari"] <= 3 for i in r["paket_ids"])


def test_chat_di_luar_topik(c):
    r = c.post("/api/chat", json={"pesan": "kerjakan PR matematika saya"}).json()
    assert r["paket_ids"] == [] and "wisata" in r["reply"]


def test_chat_kosong_422(c):
    assert c.post("/api/chat", json={"pesan": "   "}).status_code == 422


def test_booking_dan_kuota(c):
    r = c.post("/api/booking", json=data(c))
    assert r.status_code == 201 and r.json()["total"] == 970000 and "wa.me/6280000000000" in r.json()["wa_url"]
    main._hits.clear()
    for _ in range(2):
        assert c.post("/api/booking", json=data(c, jumlah_tiket=10)).status_code == 201
    assert c.post("/api/booking", json=data(c, jumlah_tiket=3)).status_code == 409  # kuota 24, terisi 22


@pytest.mark.parametrize("ubah", [{"nama": ""}, {"jumlah_tiket": 0}, {"jenis_kelamin": "x"},
                                  {"tanggal_lahir": "2999-01-01"}, {"tanggal_berangkat": "2000-01-01"}])
def test_booking_tidak_valid(c, ubah):
    assert c.post("/api/booking", json=data(c, **ubah)).status_code == 422


def test_admin(c):
    assert c.get("/api/admin/booking").status_code == 401
    h = {"X-Admin-Token": "token-uji-123456"}
    c.post("/api/booking", json=data(c, nama="=HYPERLINK(1)"))
    assert c.get("/api/admin/booking", headers=h).status_code == 200
    assert "'=HYPERLINK" in c.get("/api/admin/booking.csv", headers=h).text


def test_login_tanpa_kamera(c):
    assert c.post("/api/login", data={"nama": "Rey"}).json() == {"nama": "Rey", "wajah": "dilewati"}


def test_tool_calling_menyaring_id_dan_url(c, monkeypatch):
    def tool(n, a, i):
        return {"id": i, "function": {"name": n, "arguments": json.dumps(a)}}
    jawaban = iter([
        {"tool_calls": [tool("cari_paket", {"kategori": "bahari"}, "1")]},
        {"tool_calls": [tool("tampilkan_paket", {"ids": [3, 999]}, "2")]},
        {"content": "Coba Karimunjawa https://palsu.example/x"},
    ])
    monkeypatch.setattr(nara_agent, "panggil_llm", lambda m: next(jawaban))
    r = nara_agent.balas_llm("pantai", "Rey", [])
    assert r["paket_ids"] == [3] and "http" not in r["reply"]


def test_cleaning():
    a = {"judul": "Wisata pantai", "ringkasan": "<p>Pantai indah untuk liburan keluarga di akhir pekan</p>",
         "url": "https://a.id/x?utm=1", "sumber": "uji"}
    bersih, s = scrape.cleaning([a, {**a, "url": "https://a.id/x"}, {**a, "judul": "x", "ringkasan": ""}])
    assert len(bersih) == 1 and s["duplikat"] == 1 and s["tidak_lengkap"] == 1 and "<p>" not in bersih[0]["ringkasan"]


def test_parse_rss():
    xml = "<rss><channel><item><title>T</title><link>https://a.id/1</link><description>d</description></item></channel></rss>"
    assert scrape.parse_rss(xml, "s")[0]["url"] == "https://a.id/1"


def test_angka_lisan():
    f = lambda t: nara_agent.baca_budget(nara_agent.angka_dari_kata(t))
    assert f("budget dua juta") == 2_000_000 and f("sejuta saja") == 1_000_000 and f("1,5jt") == 1_500_000
    assert nara_agent.baca_hari(nara_agent.angka_dari_kata("tiga hari")) == 3
