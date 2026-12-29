import { useEffect, useMemo, useState } from "react";
import { api, rupiah, store } from "../api.js";
import Chat from "./Chat.jsx";
import Detail from "./Detail.jsx";
import Sheet from "./Sheet.jsx";
import { GambarPaket } from "./Scene.jsx";

const KATEGORI = [["", "Semua"], ["bahari", "Bahari"], ["pegunungan", "Pegunungan"], ["budaya", "Budaya & sejarah"], ["petualangan", "Petualangan"], ["alam", "Eksplorasi alam"], ["relaksasi", "Relaksasi"], ["favorit", "Favorit"]];

export default function Dashboard({ user, onKeluar }) {
  const [paket, setPaket] = useState(null);
  const [error, setError] = useState("");
  const [kategori, setKategori] = useState("");
  const [cari, setCari] = useState("");
  const [urut, setUrut] = useState("");
  const [rekom, setRekom] = useState([]);
  const [favorit, setFavorit] = useState(() => store.get("nt-favorit", []));
  const [banding, setBanding] = useState([]);
  const [lihatBanding, setLihatBanding] = useState(false);
  const [detail, setDetail] = useState(null);
  const [chatHp, setChatHp] = useState(false);
  const [adaWajah, setAdaWajah] = useState(() => !!store.get("nt-wajah"));

  const muat = () => { setError(""); api("/paket").then(setPaket).catch((e) => setError(e.message)); };
  useEffect(muat, []);

  const tampil = useMemo(() => {
    if (!paket) return [];
    if (rekom.length) return rekom.map((id) => paket.find((p) => p.id === id)).filter(Boolean);
    const q = cari.toLowerCase();
    const l = paket.filter((p) => (!kategori || (kategori === "favorit" ? favorit.includes(p.id) : p.kategori === kategori))
      && `${p.nama} ${p.destinasi} ${p.provinsi}`.toLowerCase().includes(q));
    if (urut) l.sort((a, b) => (urut === "murah" ? a.harga - b.harga : urut === "mahal" ? b.harga - a.harga : a.durasi_hari - b.durasi_hari));
    return l;
  }, [paket, rekom, kategori, cari, urut, favorit]);

  const toggleFavorit = (id) => {
    const f = favorit.includes(id) ? favorit.filter((x) => x !== id) : [...favorit, id];
    setFavorit(f); store.set("nt-favorit", f);
  };
  const toggleBanding = (id) => setBanding((b) => (b.includes(id) ? b.filter((x) => x !== id) : b.length < 3 ? [...b, id] : b));
  const hapusWajah = async () => {
    try {
      await api("/wajah", { method: "DELETE", headers: { "X-Face-Token": store.get("nt-wajah") } });
      store.set("nt-wajah", null); setAdaWajah(false);
    } catch (e) { setError(e.message); }
  };
  const dipilih = banding.map((id) => paket?.find((p) => p.id === id)).filter(Boolean);

  return (
    <div className="flex h-dvh flex-col gap-3 p-3 lg:p-4">
      <header className="glass flex shrink-0 items-center justify-between rounded-full px-5 py-2.5">
        <div className="flex items-center gap-2.5">
          <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" fill="#f2bb2a" /><path d="M3 21 12 9l5 7 3-4 9 10q-13 8-26-1Z" fill="#052e2e" /></svg>
          <span className="text-xl font-extrabold tracking-tight">NusaTrip</span>
        </div>
        <div className="flex items-center gap-2">
          {adaWajah && <button className="btn btn-kaca !px-3 !py-1.5 !text-xs" onClick={hapusWajah}>Hapus data wajah</button>}
          <span className="grid h-9 w-9 place-items-center rounded-full bg-buih font-extrabold text-laut">{user.nama[0].toUpperCase()}</span>
          <span className="hidden max-w-32 truncate font-semibold sm:block">{user.nama}</span>
          <button className="btn btn-kaca !px-3 !py-1.5 !text-xs" onClick={onKeluar}>Keluar</button>
        </div>
      </header>

      <div className="flex min-h-0 flex-1 gap-4">
        <main className="gulir min-w-0 flex-1 overflow-y-auto pb-24 lg:pb-2">
          <div className="glass sticky top-0 z-20 rounded-[28px] p-3">
            <div className="flex flex-wrap gap-2">
              <input className="isian !w-auto flex-1 !rounded-full" placeholder="Cari tempat atau provinsi" aria-label="Cari paket" value={cari} onChange={(e) => { setCari(e.target.value); setRekom([]); }} />
              <select className="isian !w-auto !rounded-full" aria-label="Urutkan" value={urut} onChange={(e) => { setUrut(e.target.value); setRekom([]); }}>
                <option value="">Urutan awal</option><option value="murah">Termurah</option><option value="mahal">Termahal</option><option value="singkat">Tersingkat</option>
              </select>
            </div>
            <div className="gulir mt-2 flex gap-2 overflow-x-auto pb-1">
              {KATEGORI.map(([k, l]) => <button key={k} className="btn btn-kaca shrink-0 !px-3 !py-1.5 !text-xs" aria-pressed={!rekom.length && kategori === k} onClick={() => { setKategori(k); setRekom([]); }}>{l}</button>)}
            </div>
          </div>

          {rekom.length > 0 && (
            <div className="muncul mt-3 flex items-center justify-between gap-3 rounded-full bg-senja px-5 py-2 text-sm font-bold text-[#2b1d00]" role="status">
              <span>Pilihan NARA untukmu</span>
              <button className="cursor-pointer underline" onClick={() => setRekom([])}>Lihat semua</button>
            </div>
          )}
          {error && <div role="alert" className="glass mt-3 rounded-3xl p-5">{error} <button className="btn btn-kaca ml-2" onClick={muat}>Muat ulang</button></div>}
          {!paket && !error && <p className="mt-6 text-center">Memuat paket…</p>}
          {paket && !tampil.length && <p className="glass mt-3 rounded-3xl p-6 text-center">Paket tidak ditemukan. Ubah kata kunci atau pilih Semua.</p>}

          <ul className="mt-3 grid gap-4 [grid-template-columns:repeat(auto-fill,minmax(min(100%,17rem),1fr))]">
            {tampil.map((p) => (
              <li key={p.id} className="glass flex flex-col rounded-[30px] p-2.5">
                <div className="relative">
                  <GambarPaket paket={p} className="h-36 w-full rounded-[22px]" />
                  <button className="lensa glass absolute right-2 top-2 grid h-10 w-10 cursor-pointer place-items-center rounded-full text-lg" aria-pressed={favorit.includes(p.id)} aria-label={`Favoritkan ${p.nama}`} onClick={() => toggleFavorit(p.id)}>
                    {favorit.includes(p.id) ? "♥" : "♡"}
                  </button>
                </div>
                <div className="flex flex-1 flex-col p-2.5">
                  <h3 className="text-lg font-extrabold leading-snug">{p.nama}</h3>
                  <p className="text-sm text-kabut/75">{p.provinsi}, {p.durasi_hari} hari</p>
                  <p className="mt-2 flex-1 text-sm text-kabut/90">{p.deskripsi}</p>
                  <p className="mt-3 text-xl font-extrabold text-senja">{rupiah(p.harga)} <span className="text-xs font-medium text-kabut/70">per orang</span></p>
                  <div className="mt-2 flex gap-2">
                    <button className="btn btn-utama flex-1" onClick={() => setDetail(p)}>Lihat & pesan</button>
                    <button className="btn btn-kaca" aria-pressed={banding.includes(p.id)} disabled={!banding.includes(p.id) && banding.length >= 3} onClick={() => toggleBanding(p.id)}>Bandingkan</button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-center text-xs text-kabut/70">Harga dan jadwal saat ini adalah data demo.</p>
        </main>

        <aside className={"glass glass-deep z-30 overflow-hidden rounded-[30px] lg:static lg:flex lg:w-[25rem] lg:shrink-0 lg:flex-col " + (chatHp ? "fixed inset-2 flex flex-col" : "hidden")}>
          {chatHp && <button className="btn btn-kaca m-2 shrink-0 lg:hidden" onClick={() => setChatHp(false)}>Lihat katalog</button>}
          <div className="min-h-0 flex-1"><Chat nama={user.nama} onHasil={(ids) => ids.length && setRekom(ids)} /></div>
        </aside>
      </div>

      {!chatHp && <button className="btn btn-utama fixed bottom-5 right-5 z-30 lg:!hidden" onClick={() => setChatHp(true)}>Tanya NARA</button>}
      {dipilih.length >= 2 && !chatHp && <button className="btn fixed bottom-5 left-5 z-30 bg-white text-laut shadow-xl" onClick={() => setLihatBanding(true)}>Bandingkan {dipilih.length} paket</button>}
      {lihatBanding && (
        <Sheet judul="Perbandingan paket" onClose={() => setLihatBanding(false)}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[28rem] text-left text-sm">
              <tbody>
                {[["Paket", "nama"], ["Harga", "harga"], ["Durasi", "durasi_hari"], ["Lokasi", "provinsi"], ["Titik kumpul", "titik_kumpul"], ["Fasilitas", "fasilitas"]].map(([l, k]) => (
                  <tr key={k} className="border-b border-white/15 align-top">
                    <th className="py-2 pr-3 text-buih">{l}</th>
                    {dipilih.map((p) => <td key={p.id} className="py-2 pr-3">{k === "harga" ? rupiah(p[k]) : k === "durasi_hari" ? `${p[k]} hari` : [].concat(p[k]).join(", ")}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Sheet>
      )}
      {detail && <Detail paket={detail} nama={user.nama} onClose={() => setDetail(null)} />}
    </div>
  );
}
