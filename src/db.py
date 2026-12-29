"""Tabel: users, trip_packages, scraped_articles, bookings (sesuai rancangan)."""
import json
import re
from datetime import datetime, timezone

from sqlalchemy import (JSON, DateTime, ForeignKey, Integer, String, Text,
                        create_engine, select)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import DATABASE_URL, ROOT


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    face_embedding: Mapped[list | None] = mapped_column(JSON, nullable=True)
    face_token: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class TripPackage(Base):
    __tablename__ = "trip_packages"
    id: Mapped[int] = mapped_column(primary_key=True)
    nama: Mapped[str] = mapped_column(String(120))
    destinasi: Mapped[str] = mapped_column(String(80))
    provinsi: Mapped[str] = mapped_column(String(60))
    kategori: Mapped[str] = mapped_column(String(30), index=True)
    harga: Mapped[int] = mapped_column(Integer)
    durasi_hari: Mapped[int] = mapped_column(Integer)
    titik_kumpul: Mapped[str] = mapped_column(String(80))
    kuota: Mapped[int] = mapped_column(Integer)
    deskripsi: Mapped[str] = mapped_column(Text)
    itinerary: Mapped[list] = mapped_column(JSON)
    fasilitas: Mapped[list] = mapped_column(JSON)
    foto_url: Mapped[str | None] = mapped_column(String(300), nullable=True)


class ScrapedArticle(Base):
    __tablename__ = "scraped_articles"
    id: Mapped[int] = mapped_column(primary_key=True)
    judul: Mapped[str] = mapped_column(String(300))
    tanggal: Mapped[str] = mapped_column(String(40), default="")
    kategori: Mapped[str] = mapped_column(String(40), default="wisata")
    ringkasan: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(String(500), unique=True)
    sumber: Mapped[str] = mapped_column(String(60))
    diambil_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    kode: Mapped[str] = mapped_column(String(16), unique=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("trip_packages.id"), index=True)
    nama: Mapped[str] = mapped_column(String(80))
    tempat_lahir: Mapped[str] = mapped_column(String(60))
    tanggal_lahir: Mapped[str] = mapped_column(String(10))
    jenis_kelamin: Mapped[str] = mapped_column(String(12))
    jumlah_tiket: Mapped[int] = mapped_column(Integer)
    tanggal_berangkat: Mapped[str] = mapped_column(String(10))
    total_harga: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), default="menunggu")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


url = re.sub(r"^postgres(ql)?://", "postgresql+psycopg2://", DATABASE_URL)
engine = create_engine(
    url, pool_pre_ping=True,
    connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
)
Session = sessionmaker(engine, expire_on_commit=False)


def init_db():
    """Buat tabel, lalu isi 30 paket demo jika masih kosong."""
    Base.metadata.create_all(engine)
    with Session() as s:
        if s.scalar(select(TripPackage.id).limit(1)) is None:
            data = json.loads((ROOT / "data" / "packages.json").read_text("utf-8"))
            s.add_all(TripPackage(**p) for p in data)
            s.commit()


def package_dict(p: TripPackage) -> dict:
    return {c.name: getattr(p, c.name) for c in TripPackage.__table__.columns}
