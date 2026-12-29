import { useState } from "react";
import { api, rupiah } from "../api.js";

export default function Admin() {
  const [token, setToken] = useState("");
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const headers = { "X-Admin-Token": token };
  const muat = async () => {
    setError("");
    try { setRows(await api("/admin/booking", { headers })); } catch (e) { setError(e.message); }
  };
  const ubah = async (id, status) => {
    try { await api("/admin/booking/" + id, { method: "PATCH", headers, body: { status } }); await muat(); } catch (e) { setError(e.message); }
  };
  const unduh = async () => {
    const r = await fetch("/api/admin/booking.csv", { headers });
    if (!r.ok) return setError("Gagal mengunduh.");
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await r.blob()), download: "booking.csv" });
    a.click(); URL.revokeObjectURL(a.href);
  };
  return (
    <main className="mx-auto max-w-6xl p-4">
      <div className="glass glass-deep rounded-[30px] p-6">
        <h1 className="text-2xl font-extrabold">Pesanan masuk</h1>
        <form className="mt-4 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); muat(); }}>
          <input type="password" className="isian !w-72" placeholder="Token admin" aria-label="Token admin" value={token} onChange={(e) => setToken(e.target.value)} />
          <button className="btn btn-utama">{rows ? "Muat ulang" : "Masuk"}</button>
          {rows && <button type="button" className="btn btn-kaca" onClick={unduh}>Unduh CSV</button>}
          <a className="btn btn-kaca" href="#">Kembali</a>
        </form>
        {error && <p role="alert" className="mt-3 rounded-xl bg-red-950/70 p-3 text-sm">{error}</p>}
        {rows && !rows.length && <p className="mt-4">Belum ada pesanan.</p>}
        {rows?.length > 0 && (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full whitespace-nowrap text-left text-sm">
              <thead><tr className="text-buih">{["Kode", "Paket", "Berangkat", "Nama", "Tiket", "Total", "Status"].map((h) => <th key={h} className="py-2 pr-4">{h}</th>)}</tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className="border-t border-white/15">
                    <td className="py-2 pr-4">{r.kode}</td><td className="pr-4">{r.paket}</td><td className="pr-4">{r.tanggal_berangkat}</td>
                    <td className="pr-4">{r.nama}</td><td className="pr-4">{r.jumlah_tiket}</td><td className="pr-4">{rupiah(r.total_harga)}</td>
                    <td><select className="isian !py-1" aria-label={`Status ${r.kode}`} value={r.status} onChange={(e) => ubah(r.id, e.target.value)}>
                      <option>menunggu</option><option>dikonfirmasi</option><option>dibatalkan</option></select></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </main>
  );
}
