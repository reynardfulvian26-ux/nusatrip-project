import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useSuara } from "../useSuara.js";

const CONTOH = ["Pantai budget 2 juta, 3 hari", "Gunung untuk pemula", "Berita wisata terbaru"];

export default function Chat({ nama, onHasil }) {
  const [pesan, setPesan] = useState([{ role: "assistant", content: `Halo ${nama}! Saya NARA. Mau liburan ke mana, berapa hari, dan budget berapa?` }]);
  const [teks, setTeks] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const [bacakan, setBacakan] = useState(false);
  const [error, setError] = useState("");
  const ujung = useRef(null);
  const terkini = useRef({});
  terkini.current = { pesan, sibuk, bacakan };

  useEffect(() => { ujung.current.scrollTop = ujung.current.scrollHeight; }, [pesan, sibuk]);
  useEffect(() => () => window.speechSynthesis?.cancel(), []);

  async function kirim(isi) {
    const { pesan, sibuk, bacakan } = terkini.current;
    isi = isi.trim().slice(0, 500);
    if (!isi || sibuk) return;
    terkini.current.sibuk = true;
    setError(""); setTeks(""); setSibuk(true);
    setPesan((p) => [...p, { role: "user", content: isi }]);
    try {
      const r = await api("/chat", { method: "POST", body: { pesan: isi, nama, riwayat: pesan.slice(-8).map(({ role, content }) => ({ role, content: content.slice(0, 2000) })) } });
      setPesan((p) => [...p, { role: "assistant", content: r.reply, links: r.links }]);
      onHasil(r.paket_ids);
      if (bacakan && window.speechSynthesis) {
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(r.reply.replace(/[•—]/g, ","));
        u.lang = "id-ID";
        speechSynthesis.speak(u);
      }
    } catch (e) { setError(e.message); setTeks(isi); }
    setSibuk(false);
  }

  const suara = useSuara(kirim, setError);
  const dengar = suara.status === "dengar";

  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="flex items-center justify-between gap-2 border-b border-white/15 p-4">
        <div>
          <h2 className="text-lg font-extrabold">NARA</h2>
          <p className="text-xs text-kabut/70">Asisten perjalananmu</p>
        </div>
        <button className="btn btn-kaca !px-3 !py-1.5 !text-xs" aria-pressed={bacakan} onClick={() => { speechSynthesis?.cancel(); setBacakan(!bacakan); }}>Bacakan jawaban</button>
      </header>
      <div ref={ujung} className="gulir flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
        {pesan.map((m, i) => (
          <div key={i} className={"muncul w-fit max-w-[88%] whitespace-pre-line rounded-3xl px-4 py-2.5 text-sm leading-relaxed " + (m.role === "user" ? "ml-auto rounded-br-md bg-senja text-[#2b1d00]" : "rounded-bl-md border border-white/15 bg-black/25")}>
            {m.content}
            {m.links?.map((l) => /^https?:\/\//.test(l.url) && (
              <a key={l.url} href={l.url} target="_blank" rel="noreferrer noopener" className="mt-2 block rounded-2xl bg-white/10 p-2.5 hover:bg-white/20">
                <span className="block font-semibold">{l.judul}</span>
                <span className="text-xs text-buih">{l.sumber}</span>
              </a>
            ))}
          </div>
        ))}
        {sibuk && <p className="text-sm text-buih">NARA sedang mencari…</p>}
      </div>
      {pesan.length === 1 && (
        <div className="flex flex-wrap gap-2 px-4 pb-2">
          {CONTOH.map((c) => <button key={c} className="btn btn-kaca !px-3 !py-1.5 !text-xs" onClick={() => kirim(c)}>{c}</button>)}
        </div>
      )}
      {error && <p role="alert" className="mx-4 mb-2 rounded-xl bg-red-950/70 p-2.5 text-xs">{error}</p>}
      <form className="flex items-center gap-2 p-3" onSubmit={(e) => { e.preventDefault(); kirim(teks); }}>
        <button type="button" onClick={dengar ? () => suara.stop() : suara.mulai} disabled={suara.status === "proses" || sibuk}
          aria-label={dengar ? "Selesai bicara" : "Bicara ke NARA"}
          className={"grid h-11 w-11 shrink-0 cursor-pointer place-items-center rounded-full border border-white/30 disabled:opacity-50 " + (dengar ? "bg-senja text-laut" : "bg-white/10")}
          style={{ boxShadow: dengar ? `0 0 0 ${4 + suara.level * 14}px rgb(242 187 42 / .28)` : undefined }}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></svg>
        </button>
        <input className="isian !rounded-full" value={teks} onChange={(e) => setTeks(e.target.value)} maxLength={500} aria-label="Pesan untuk NARA"
          placeholder={dengar ? "Mendengarkan… diam untuk mengirim" : suara.status === "proses" ? "Mengubah suara jadi teks…" : "Tulis pesan"} />
        <button className="btn btn-utama shrink-0" disabled={sibuk || !teks.trim()}>Kirim</button>
      </form>
    </div>
  );
}
