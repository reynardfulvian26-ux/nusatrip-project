"""Backend FastAPI. Dokumentasi interaktif: /docs"""
import csv
import io
import logging
import secrets
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select

from .. import config
from ..agent import nara_agent
from ..db import Booking, ScrapedArticle, Session, TripPackage, User, init_db, package_dict
from ..perception import face_service, speech_service

log = logging.getLogger("api")
MAKS_UPLOAD = 5 * 1024 * 1024
_hits: dict[str, deque] = defaultdict(deque)
_booking_lock = threading.Lock()


@asynccontextmanager
async def lifespan(_):
    init_db()
    yield


app = FastAPI(title="NusaTrip API", version="1.0", lifespan=lifespan)


def batasi(nama: str, per_menit: int):
    def cek(request: Request):
        q = _hits[f"{nama}:{request.client.host if request.client else '-'}"]
        t = time.monotonic()
        while q and t - q[0] > 60:
            q.popleft()
        if len(q) >= per_menit:
            raise HTTPException(429, "Terlalu banyak permintaan. Coba lagi sebentar.")
        q.append(t)
    return Depends(cek)


def baca_upload(f: UploadFile) -> bytes:
    data = f.file.read(MAKS_UPLOAD + 1)
    if len(data) > MAKS_UPLOAD:
        raise HTTPException(413, "File terlalu besar (maks. 5 MB).")
    if not data:
        raise HTTPException(422, "File kosong.")
    return data


def hari_ini() -> date:
    return datetime.now(timezone(timedelta(hours=7))).date()


def jadwal() -> list[str]:
    """Keberangkatan setiap Jumat, 6 minggu ke depan (minimal H-3)."""
    d = hari_ini() + timedelta(days=3)
    d += timedelta(days=(4 - d.weekday()) % 7)
    return [(d + timedelta(weeks=i)).isoformat() for i in range(6)]


def terisi(s, package_id: int, tanggal: str) -> int:
    return s.scalar(select(func.coalesce(func.sum(Booking.jumlah_tiket), 0)).where(
        Booking.package_id == package_id, Booking.tanggal_berangkat == tanggal,
        Booking.status != "dibatalkan"))


@app.get("/api/config")
def konfigurasi():
    return {"llm": bool(config.LLM_API_KEY and config.LLM_MODEL), "whatsapp": bool(config.WA_NUMBER)}


@app.get("/api/paket")
def daftar_paket():
    with Session() as s:
        return [package_dict(p) for p in s.scalars(select(TripPackage).order_by(TripPackage.id))]


@app.get("/api/paket/{pid}")
def detail_paket(pid: int):
    with Session() as s:
        p = s.get(TripPackage, pid)
        if not p:
            raise HTTPException(404, "Paket tidak ditemukan.")
        sisa = [{"tanggal": t, "sisa": max(p.kuota - terisi(s, pid, t), 0)} for t in jadwal()]
        return {**package_dict(p), "jadwal": sisa}


@app.get("/api/berita")
def berita(limit: int = 6):
    return nara_agent.cari_berita("", max(1, min(limit, 30)))


@app.post("/api/login", dependencies=[batasi("login", 20)])
def login(nama: str = Form(min_length=1, max_length=60), ingat: bool = Form(False),
          foto: UploadFile | None = File(None)):
    nama = " ".join(nama.split())
    if not nama:
        raise HTTPException(422, "Nama wajib diisi.")
    if foto is None:
        return {"nama": nama, "wajah": "dilewati"}
    data = baca_upload(foto)
    try:
        emb = face_service.embedding_wajah(data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        log.exception("modul wajah gagal")
        raise HTTPException(503, "Pengenalan wajah belum siap. Pilih lanjut tanpa kamera.")
    if emb is None:
        raise HTTPException(422, "Wajah tidak terlihat. Hadap kamera dengan cahaya cukup.")
    with Session() as s:
        users = {u.id: u for u in s.scalars(select(User).where(User.face_token.is_not(None)))}
        cocok = face_service.cocokkan(emb, [(u.id, u.face_embedding) for u in users.values()])
        if cocok:
            return {"nama": users[cocok[0]].name, "wajah": "dikenali", "skor": round(cocok[1], 3)}
        if not ingat:  # tanpa persetujuan, biometrik tidak disimpan
            return {"nama": nama, "wajah": "terdeteksi"}
        token = secrets.token_urlsafe(32)
        s.add(User(name=nama, face_embedding=emb, face_token=token))
        s.commit()
    return {"nama": nama, "wajah": "disimpan", "token": token}


@app.delete("/api/wajah")
def hapus_wajah(x_face_token: str = Header(min_length=20)):
    with Session() as s:
        users = list(s.scalars(select(User).where(User.face_token == x_face_token)))
        for u in users:
            s.delete(u)
        s.commit()
    return {"dihapus": len(users)}


@app.post("/api/voice", dependencies=[batasi("voice", 20)])
def voice(audio: UploadFile = File(...)):
    data = baca_upload(audio)
    try:
        return {"teks": speech_service.transkripsi(data)}
    except Exception:
        log.exception("whisper gagal")
        raise HTTPException(503, "Transkripsi belum siap. Ketik pesanmu dulu.")


class Pesan(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ChatIn(BaseModel):
    pesan: str = Field(min_length=1, max_length=500)
    nama: str = Field("Kak", max_length=60)
    riwayat: list[Pesan] = Field(default_factory=list, max_length=20)

    @field_validator("pesan")
    @classmethod
    def tidak_kosong(cls, v):
        if not v.strip():
            raise ValueError("Pesan kosong")
        return v.strip()


@app.post("/api/chat", dependencies=[batasi("chat", 30)])
def chat(body: ChatIn):
    return nara_agent.balas(body.pesan, body.nama, [m.model_dump() for m in body.riwayat])


class BookingIn(BaseModel):
    package_id: int
    nama: str = Field(min_length=2, max_length=80)
    tempat_lahir: str = Field(min_length=2, max_length=60)
    tanggal_lahir: date
    jenis_kelamin: Literal["Laki-laki", "Perempuan"]
    jumlah_tiket: int = Field(ge=1, le=10)
    tanggal_berangkat: str

    @field_validator("nama", "tempat_lahir")
    @classmethod
    def rapikan(cls, v):
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Terlalu pendek")
        return v

    @field_validator("tanggal_lahir")
    @classmethod
    def masuk_akal(cls, v):
        if not date(1900, 1, 1) <= v <= hari_ini():
            raise ValueError("Tanggal lahir tidak valid")
        return v


@app.post("/api/booking", status_code=201, dependencies=[batasi("booking", 8)])
def booking(b: BookingIn):
    if b.tanggal_berangkat not in jadwal():
        raise HTTPException(422, "Tanggal berangkat tidak tersedia.")
    with _booking_lock, Session() as s:
        p = s.get(TripPackage, b.package_id, with_for_update=True)
        if not p:
            raise HTTPException(404, "Paket tidak ditemukan.")
        sisa = p.kuota - terisi(s, p.id, b.tanggal_berangkat)
        if b.jumlah_tiket > sisa:
            raise HTTPException(409, f"Sisa kursi {max(sisa, 0)}. Kurangi tiket atau pilih tanggal lain.")
        row = Booking(**b.model_dump(exclude={"tanggal_lahir"}), tanggal_lahir=b.tanggal_lahir.isoformat(),
                      kode="NT-" + secrets.token_hex(4).upper(), total_harga=p.harga * b.jumlah_tiket)
        s.add(row)
        s.commit()
    rp = f"{row.total_harga:,}".replace(",", ".")
    pesan = (f"Halo NusaTrip, saya ingin memesan open trip.\n\nKode: {row.kode}\nPaket: {p.nama}\n"
             f"Berangkat: {row.tanggal_berangkat}\nNama: {row.nama}\n"
             f"TTL: {row.tempat_lahir}, {b.tanggal_lahir:%d-%m-%Y}\nJenis kelamin: {row.jenis_kelamin}\n"
             f"Jumlah tiket: {row.jumlah_tiket}\nTotal: Rp{rp}")
    wa = f"https://wa.me/{config.WA_NUMBER}?text={quote(pesan)}" if config.WA_NUMBER else None
    return {"kode": row.kode, "total": row.total_harga, "wa_url": wa}


# ---------- admin ----------
def admin(request: Request, x_admin_token: str = Header("")):
    if len(config.ADMIN_TOKEN) < 12:
        raise HTTPException(403, "Admin nonaktif. Isi ADMIN_TOKEN (min. 12 karakter) di .env.")
    q = _hits[f"admin:{request.client.host if request.client else '-'}"]
    while q and time.monotonic() - q[0] > 60:
        q.popleft()
    if len(q) >= 10:
        raise HTTPException(429, "Terlalu banyak percobaan.")
    if not secrets.compare_digest(x_admin_token.encode(), config.ADMIN_TOKEN.encode()):
        q.append(time.monotonic())
        raise HTTPException(401, "Token admin salah.")


def semua_booking():
    kolom = [c.name for c in Booking.__table__.columns]
    with Session() as s:
        rows = s.execute(select(Booking, TripPackage.nama).join(TripPackage).order_by(Booking.id.desc()))
        return [{**{k: getattr(b, k) for k in kolom}, "paket": n, "created_at": b.created_at.isoformat()}
                for b, n in rows]


@app.get("/api/admin/booking", dependencies=[Depends(admin)])
def admin_booking():
    return semua_booking()


class StatusIn(BaseModel):
    status: Literal["menunggu", "dikonfirmasi", "dibatalkan"]


@app.patch("/api/admin/booking/{bid}", dependencies=[Depends(admin)])
def ubah_status(bid: int, body: StatusIn):
    with _booking_lock, Session() as s:
        b = s.get(Booking, bid)
        if not b:
            raise HTTPException(404, "Pesanan tidak ditemukan.")
        if b.status == "dibatalkan" and body.status != "dibatalkan":
            p = s.get(TripPackage, b.package_id, with_for_update=True)
            if b.jumlah_tiket > p.kuota - terisi(s, p.id, b.tanggal_berangkat):
                raise HTTPException(409, "Kursi sudah terisi orang lain.")
        b.status = body.status
        s.commit()
    return {"ok": True}


@app.get("/api/admin/booking.csv", dependencies=[Depends(admin)])
def ekspor():
    rows = semua_booking()
    out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, list(rows[0]))
        w.writeheader()
        for r in rows:  # cegah rumus berbahaya saat dibuka di Excel
            w.writerow({k: "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v for k, v in r.items()})
    return Response("\ufeff" + out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=booking.csv"})


dist = config.ROOT / "app" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
