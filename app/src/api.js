export async function api(path, { body, headers, ...opt } = {}) {
  const form = body instanceof FormData;
  let res;
  try {
    res = await fetch("/api" + path, {
      ...opt,
      headers: { ...(body && !form ? { "Content-Type": "application/json" } : {}), ...headers },
      body: body && !form ? JSON.stringify(body) : body,
    });
  } catch {
    throw new Error("Server tidak terjangkau. Periksa koneksi lalu coba lagi.");
  }
  if (!res.ok) {
    const d = (await res.json().catch(() => ({}))).detail;
    throw new Error(typeof d === "string" ? d : "Periksa kembali isian yang ditandai.");
  }
  return res.json();
}

export const rupiah = (n) => "Rp" + n.toLocaleString("id-ID");
export const tanggal = (iso) =>
  new Date(iso + "T00:00:00").toLocaleDateString("id-ID", { weekday: "short", day: "numeric", month: "short", year: "numeric" });

export const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* mode privat */ } },
};
