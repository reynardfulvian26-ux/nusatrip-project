import { useEffect, useRef, useState } from "react";
import { api, store } from "../api.js";

export default function Onboarding({ onMasuk }) {
  const [nama, setNama] = useState("");
  const [tahap, setTahap] = useState("nama");
  const [izin, setIzin] = useState(false);
  const [ingat, setIngat] = useState(false);
  const [aktif, setAktif] = useState(false);
  const [sibuk, setSibuk] = useState(false);
  const [error, setError] = useState("");
  const video = useRef(null);
  const stream = useRef(null);

  const matikan = () => { stream.current?.getTracks().forEach((t) => t.stop()); stream.current = null; setAktif(false); };
  useEffect(() => matikan, []);

  async function nyalakan() {
    setError("");
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: { width: 640, facingMode: "user" } });
      stream.current = s;
      video.current.srcObject = s;
      await video.current.play();
      setAktif(true);
    } catch {
      setError("Kamera tidak bisa dibuka. Izinkan akses (perlu localhost atau HTTPS), atau lanjut tanpa kamera.");
    }
  }

  async function kirim(foto) {
    setSibuk(true); setError("");
    const fd = new FormData();
    fd.append("nama", nama.trim());
    fd.append("ingat", ingat);
    if (foto) fd.append("foto", foto, "wajah.jpg");
    try {
      const r = await api("/login", { method: "POST", body: fd });
      if (r.token) store.set("nt-wajah", r.token);
      matikan();
      onMasuk(r);
    } catch (e) { setError(e.message); } finally { setSibuk(false); }
  }

  function potret() {
    const v = video.current;
    const c = document.createElement("canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d").drawImage(v, 0, 0);
    c.toBlob(kirim, "image/jpeg", 0.9);
  }

  return (
    <main className="grid min-h-dvh items-center gap-8 p-5 lg:grid-cols-[1.2fr_1fr] lg:p-16">
      <div className="max-w-xl self-start pt-6 lg:self-center lg:pt-0">
        <h1 className="text-5xl font-extrabold leading-[1.02] tracking-tight drop-shadow-lg lg:text-7xl">Nusantara, tinggal kamu sebut.</h1>
        <p className="mt-5 max-w-md text-lg text-kabut/90">NusaTrip mencarikan open trip sesuai budget dan waktumu. Ngobrol saja dengan NARA, ketik atau bicara.</p>
      </div>
      <section className="glass w-full max-w-md justify-self-center rounded-[32px] p-7" aria-label="Masuk">
        {tahap === "nama" ? (
          <form onSubmit={(e) => { e.preventDefault(); if (nama.trim()) setTahap("wajah"); }}>
            <label htmlFor="nama" className="text-2xl font-bold">Siapa namamu?</label>
            <input id="nama" className="isian mt-4" value={nama} onChange={(e) => setNama(e.target.value)} maxLength={60} autoFocus placeholder="Nama panggilan" />
            <button className="btn btn-utama mt-4 w-full" disabled={!nama.trim()}>Lanjut</button>
          </form>
        ) : (
          <div>
            <h2 className="text-2xl font-bold">Hai, {nama.trim()}</h2>
            <p className="mt-1 text-sm text-kabut/80">Kamera opsional, hanya untuk sapaan. Ini bukan kunci keamanan.</p>
            <div className="relative mx-auto mt-4 aspect-square w-52 overflow-hidden rounded-full border border-white/30 bg-black/40">
              <video ref={video} muted playsInline className="h-full w-full -scale-x-100 object-cover" />
              {!aktif && <span className="absolute inset-0 grid place-items-center text-sm text-kabut/70">Kamera mati</span>}
            </div>
            <label className="mt-4 flex gap-2 text-sm">
              <input type="checkbox" checked={izin} onChange={(e) => { setIzin(e.target.checked); if (!e.target.checked) { matikan(); setIngat(false); } }} />
              Saya setuju foto wajah diproses untuk sapaan. Foto tidak disimpan.
            </label>
            <label className="mt-2 flex gap-2 text-sm">
              <input type="checkbox" checked={ingat} disabled={!izin} onChange={(e) => setIngat(e.target.checked)} />
              Ingat wajah saya (menyimpan pola angka wajah, bisa dihapus kapan saja).
            </label>
            {aktif
              ? <button className="btn btn-utama mt-4 w-full" onClick={potret} disabled={sibuk}>{sibuk ? "Memindai…" : "Pindai wajah"}</button>
              : <button className="btn btn-utama mt-4 w-full" onClick={nyalakan} disabled={!izin}>Nyalakan kamera</button>}
            <button className="btn btn-kaca mt-2 w-full" onClick={() => kirim(null)} disabled={sibuk}>Lanjut tanpa kamera</button>
          </div>
        )}
        {error && <p role="alert" className="mt-3 rounded-xl bg-red-950/70 p-3 text-sm">{error}</p>}
      </section>
    </main>
  );
}
