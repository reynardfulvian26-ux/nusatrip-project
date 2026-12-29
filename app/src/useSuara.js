import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";

const JEDA_HENING = 1500;   // ms diam setelah bicara -> kirim
const BATAS_TUNGGU = 7000;  // ms tanpa suara -> batal
const BATAS_REKAM = 30000;

/* Rekam -> deteksi hening (ambang menyesuaikan kebisingan) -> Whisper -> onTeks */
export function useSuara(onTeks, onError) {
  const [status, setStatus] = useState("diam"); // diam | dengar | proses
  const [level, setLevel] = useState(0);
  const ref = useRef(null);

  const stop = (batal = false) => {
    const r = ref.current;
    if (!r || r.rec.state === "inactive") return;
    r.batal = batal;
    r.rec.stop();
  };
  useEffect(() => () => stop(true), []);

  async function mulai() {
    if (status !== "diam") return;
    setStatus("proses");
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      const ctx = new AudioContext();
      const an = ctx.createAnalyser();
      an.fftSize = 1024;
      ctx.createMediaStreamSource(stream).connect(an);
      const rec = new MediaRecorder(stream);
      const chunks = [];
      const r = (ref.current = { rec, batal: false });
      const buf = new Float32Array(an.fftSize);
      const awal = performance.now();
      let bicara = false, terakhir = awal, dasar = 0.008;
      const timer = setInterval(() => {
        an.getFloatTimeDomainData(buf);
        const rms = Math.sqrt(buf.reduce((s, v) => s + v * v, 0) / buf.length);
        const t = performance.now();
        setLevel(Math.min(rms * 8, 1));
        if (rms > Math.max(0.018, dasar * 2.5)) { bicara = true; terakhir = t; }
        else if (!bicara) dasar = dasar * 0.9 + rms * 0.1;
        if (bicara && t - terakhir > JEDA_HENING) stop();
        else if (!bicara && t - awal > BATAS_TUNGGU) { r.sunyi = true; stop(true); }
        else if (t - awal > BATAS_REKAM) stop();
      }, 80);
      rec.ondataavailable = (e) => chunks.push(e.data);
      rec.onstop = async () => {
        clearInterval(timer);
        stream.getTracks().forEach((x) => x.stop());
        ctx.close();
        setLevel(0);
        if (r.batal) {
          if (r.sunyi) onError("Tidak ada suara yang tertangkap. Tekan mikrofon lalu bicara.");
          return setStatus("diam");
        }
        setStatus("proses");
        const fd = new FormData();
        fd.append("audio", new Blob(chunks, { type: rec.mimeType }), "suara");
        try {
          const { teks } = await api("/voice", { method: "POST", body: fd });
          if (teks) onTeks(teks); else onError("Suaramu belum terdengar jelas. Coba lagi.");
        } catch (e) { onError(e.message); }
        setStatus("diam");
      };
      rec.start();
      setStatus("dengar");
    } catch {
      stream?.getTracks().forEach((x) => x.stop());
      setStatus("diam");
      onError("Mikrofon tidak bisa dibuka. Izinkan akses mikrofon di peramban.");
    }
  }
  return { status, level, mulai, stop };
}
