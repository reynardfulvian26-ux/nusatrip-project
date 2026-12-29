import { useEffect, useState } from "react";
import { store } from "./api.js";
import Admin from "./components/Admin.jsx";
import Dashboard from "./components/Dashboard.jsx";
import Onboarding from "./components/Onboarding.jsx";
import { Latar } from "./components/Scene.jsx";

export default function App() {
  const [user, setUser] = useState(() => store.get("nt-user", null));
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const h = () => setHash(location.hash);
    const kilau = (e) => {
      const el = e.target.closest?.(".glass");
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty("--x", e.clientX - r.left + "px");
      el.style.setProperty("--y", e.clientY - r.top + "px");
    };
    addEventListener("hashchange", h);
    addEventListener("pointermove", kilau, { passive: true });
    return () => { removeEventListener("hashchange", h); removeEventListener("pointermove", kilau); };
  }, []);
  const masuk = (u) => { const v = u && { nama: u.nama }; setUser(v); store.set("nt-user", v); };

  return (
    <>
      <Latar />
      <svg width="0" height="0" className="absolute" aria-hidden="true">
        <filter id="lensa" colorInterpolationFilters="sRGB">
          <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="1" seed="4" result="n" />
          <feDisplacementMap in="SourceGraphic" in2="n" scale="24" xChannelSelector="R" yChannelSelector="G" />
        </filter>
      </svg>
      {hash === "#admin" ? <Admin /> : user ? <Dashboard user={user} onKeluar={() => masuk(null)} /> : <Onboarding onMasuk={masuk} />}
    </>
  );
}
