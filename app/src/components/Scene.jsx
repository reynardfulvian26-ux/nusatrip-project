import { useId } from "react";

/* Ilustrasi asli: kepulauan saat senja. Tanpa foto pihak ketiga. */
export function Latar() {
  return (
    <svg className="fixed inset-0 -z-10 h-full w-full" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id="langit" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#052e3a" /><stop offset=".42" stopColor="#0f766e" />
          <stop offset=".62" stopColor="#e9925a" /><stop offset=".7" stopColor="#f7c95c" />
        </linearGradient>
        <linearGradient id="air" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#14877c" /><stop offset="1" stopColor="#031f23" />
        </linearGradient>
      </defs>
      <rect width="1440" height="900" fill="url(#langit)" />
      <circle cx="930" cy="540" r="95" fill="#ffe08a" />
      <g className="awan" fill="#fff" opacity=".14" style={{ filter: "blur(14px)" }}>
        <rect x="140" y="170" width="360" height="26" rx="13" /><rect x="260" y="205" width="250" height="18" rx="9" />
        <rect x="980" y="280" width="420" height="22" rx="11" />
      </g>
      <path d="M-20 620 200 380q22-20 46 0L330 450l60 40 110 130Z" fill="#146158" />
      <path d="M480 620 660 470l40 8 36-10 190 152Z" fill="#1a6f62" opacity=".85" />
      <path d="M990 620c60-70 110-40 160-110 40-55 90-30 130 20 50 60 100 30 180 90Z" fill="#105248" />
      <rect y="618" width="1440" height="282" fill="url(#air)" />
      <g className="ombak" stroke="#ffd98a" strokeLinecap="round" strokeWidth="5" opacity=".55">
        <path d="M860 640h150M890 668h90M850 700h60M945 704h110M905 745h70" />
      </g>
      <path d="M-20 790c140-90 250-60 360-20s170 70 260 130H-20Z" fill="#04282a" />
      <g transform="translate(40 130) scale(.85)" stroke="#04282a" strokeWidth="11" strokeLinecap="round" fill="none">
        <path d="M150 790q10-110 55-175" />
        <path d="M205 615q-55-35-105 5M205 615q-20-60-85-55M205 615q30-55 90-40M205 615q55-15 85 35" />
      </g>
      <path d="m1100 790 130 0-24 30h-84Zm62-8v-120l62 108Zm-10 0v-92l-46 92Z" fill="#eef8f6" opacity=".85" />
    </svg>
  );
}

const TEMA = {
  bahari: ["#0a5c78", "#2fc4c0"], pegunungan: ["#2b3a67", "#f0975f"], budaya: ["#6b2f3a", "#e0a54a"],
  petualangan: ["#14503c", "#7cc36a"], alam: ["#1f6254", "#d8c46a"], relaksasi: ["#4b4a84", "#f2a7a0"],
};

export function GambarPaket({ paket, className = "" }) {
  const id = useId();
  if (paket.foto_url) return <img src={paket.foto_url} alt={paket.destinasi} className={"object-cover " + className} />;
  const [a, b] = TEMA[paket.kategori] || TEMA.alam;
  const g = (paket.id % 5) * 34;
  const darat = {
    bahari: <><path d={`M${20 + g} 112q30-50 62-8 16-22 40 8Z`} fill="#0d4a3f" /><path d="M0 112h320v48H0Z" fill="#0b6f86" /><path d={`M${190 - g / 2} 128l44 0-9 10h-26Zm22-3V92l22 30Z`} fill="#fff" /></>,
    pegunungan: <><path d={`M-20 160 ${70 + g} 46l26 26 20-18 110 106Z`} fill="#1d2448" /><path d={`M${50 + g} 72 ${70 + g} 46l26 26-14-4-10 10-9-9Z`} fill="#fff" opacity=".85" /><path d="M150 160l90-78 100 78Z" fill="#141a36" /></>,
    budaya: <g transform={`translate(${g / 2 + 40} 0)`} fill="#3a1620"><path d="M40 160v-22h20v-18h16V98h14V74l10-20 10 20v24h14v22h16v18h20v22Z" /><path d="M-60 160v-14h380v14Z" /></g>,
    petualangan: <><path d={`M0 0h70l${20 + g / 3} 90-30 70H0ZM320 0h-80l-40 100 30 60h90Z`} fill="#0c3226" /><path d="M110 160q70-35 30-70 45 20 75 70Z" fill="#8fe3e0" /></>,
    alam: <><path d={`M-10 160c50-${60 + g / 4} 110-60 170-18s110-40 170-30v48Z`} fill="#43753f" /><path d="M-10 160q120-55 340-8v8Z" fill="#234b32" /><circle cx={80 + g} cy="104" r="14" fill="#173826" /><path d={`M${80 + g} 108v26`} stroke="#173826" strokeWidth="4" /></>,
    relaksasi: <><path d="M0 116h320v44H0Z" fill="#35689a" /><path d="M0 160q90-48 190-14t130 8v6Z" fill="#f3d9a4" /><path d={`M${60 + g / 2} 146q4-50 30-72m0 0q-34-14-44 16m44-16q10-30 42-16m-42 16q34-4 40 24`} stroke="#23344f" strokeWidth="5" fill="none" /></>,
  }[paket.kategori];
  return (
    <svg viewBox="0 0 320 160" preserveAspectRatio="xMidYMid slice" className={className} role="img" aria-label={`Ilustrasi ${paket.destinasi}`}>
      <defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={a} /><stop offset="1" stopColor={b} /></linearGradient></defs>
      <rect width="320" height="160" fill={`url(#${id})`} />
      <circle cx={250 - g} cy="46" r="18" fill="#fff3c4" />
      {darat}
    </svg>
  );
}
