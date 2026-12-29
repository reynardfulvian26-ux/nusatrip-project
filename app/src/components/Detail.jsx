import { useEffect, useState } from "react";
import { api, rupiah, tanggal } from "../api.js";
import Sheet from "./Sheet.jsx";
import { GambarPaket } from "./Scene.jsx";

export default function Detail({ paket, nama, onClose }) {
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState({ nama, tempat_lahir: "", tanggal_lahir: "", jenis_kelamin: "", jumlah_tiket: 1, tanggal_berangkat: "" });
  const [hasil, setHasil] = useState(null);
  const [error, setError] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const muat = () => api("/paket/" + paket.id).then((d) => {
    setDetail(d);
    setForm((f) => ({ ...f, tanggal_berangkat: f.tanggal_berangkat || d.jadwal.find((j) => j.sisa > 0)?.tanggal || "" }));
  }).catch((e) => setError(e.message));
  useEffect(() => { muat(); }, []);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const sisa = detail?.jadwal.find((j) => j.tanggal === form.tanggal_berangkat)?.sisa ?? 0;

  async function pesan(e) {
    e.preventDefault();
    setSibuk(true); setError("");
    try {
      const r = await api("/booking", { method: "POST", body: { ...form, package_id: paket.id, jumlah_tiket: Number(form.jumlah_tiket) } });
      setHasil(r);
      if (r.wa_url) window.location.assign(r.wa_url);
    } catch (e) { setError(e.message); muat(); }
    setSibuk(false);
  }

  return (
    <Sheet judul={paket.nama} onClose={onClose}>
      <GambarPaket paket={paket} className="h-44 w-full rounded-3xl" />
      <p className="mt-4">{paket.deskripsi}</p>
      <p className="mt-2 text-sm text-kabut/75">{paket.destinasi}, {paket.provinsi}. Titik kumpul: {paket.titik_kumpul}.</p>
      <h3 className="mt-5 font-bold">Rencana perjalanan</h3>
      <ol className="mt-2 space-y-2 border-l-2 border-buih/40 pl-4 text-sm">
        {paket.itinerary.map((a, i) => <li key={i}><b className="text-buih">Hari {i + 1}</b><br />{a}</li>)}
      </ol>
      <h3 className="mt-5 font-bold">Sudah termasuk</h3>
      <p className="mt-1 text-sm">{paket.fasilitas.join(", ")}</p>

      {hasil ? (
        <div className="mt-6 rounded-3xl border border-buih/40 bg-teal/30 p-5" role="status">
          <p className="font-bold">Pesanan {hasil.kode} tersimpan. Total {rupiah(hasil.total)}.</p>
          {hasil.wa_url
            ? <a className="btn btn-utama mt-3 inline-block" href={hasil.wa_url} target="_blank" rel="noreferrer">Buka WhatsApp</a>
            : <p className="mt-2 text-sm">Nomor WhatsApp admin belum diatur (WA_NUMBER di .env). Simpan kode pesananmu.</p>}
        </div>
      ) : (
        <form onSubmit={pesan} className="mt-6 grid gap-3 border-t border-white/15 pt-5 sm:grid-cols-2">
          <h3 className="text-lg font-bold sm:col-span-2">Pesan tiket</h3>
          <label className="text-sm">Nama lengkap<input className="isian mt-1" required minLength={2} maxLength={80} value={form.nama} onChange={set("nama")} /></label>
          <label className="text-sm">Jenis kelamin
            <select className="isian mt-1" required value={form.jenis_kelamin} onChange={set("jenis_kelamin")}>
              <option value="">Pilih</option><option>Laki-laki</option><option>Perempuan</option>
            </select></label>
          <label className="text-sm">Tempat lahir<input className="isian mt-1" required minLength={2} maxLength={60} value={form.tempat_lahir} onChange={set("tempat_lahir")} /></label>
          <label className="text-sm">Tanggal lahir<input type="date" className="isian mt-1" required min="1900-01-01" max={new Date().toLocaleDateString("sv")} value={form.tanggal_lahir} onChange={set("tanggal_lahir")} /></label>
          <label className="text-sm">Tanggal berangkat
            <select className="isian mt-1" required value={form.tanggal_berangkat} onChange={set("tanggal_berangkat")}>
              {detail?.jadwal.map((j) => <option key={j.tanggal} value={j.tanggal} disabled={!j.sisa}>{tanggal(j.tanggal)} (sisa {j.sisa})</option>)}
            </select></label>
          <label className="text-sm">Jumlah tiket<input type="number" className="isian mt-1" required min={1} max={Math.max(1, Math.min(10, sisa))} value={form.jumlah_tiket} onChange={set("jumlah_tiket")} /></label>
          <p className="text-xs text-kabut/70 sm:col-span-2">Data ini disimpan untuk memproses pesananmu dan diteruskan lewat WhatsApp.</p>
          {error && <p role="alert" className="rounded-xl bg-red-950/70 p-3 text-sm sm:col-span-2">{error}</p>}
          <div className="flex flex-wrap items-center justify-between gap-3 sm:col-span-2">
            <span className="text-xl font-extrabold">{rupiah(paket.harga * Math.max(1, Number(form.jumlah_tiket) || 1))}</span>
            <button className="btn btn-utama" disabled={sibuk || !detail || !sisa}>{sibuk ? "Menyimpan…" : "Pesan lewat WhatsApp"}</button>
          </div>
        </form>
      )}
    </Sheet>
  );
}
