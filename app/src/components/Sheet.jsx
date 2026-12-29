import { useEffect, useRef } from "react";

export default function Sheet({ judul, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => { const d = ref.current; d.showModal(); return () => d.close(); }, []);
  return (
    <dialog ref={ref} onCancel={(e) => { e.preventDefault(); onClose(); }} onClick={(e) => e.target === ref.current && onClose()}
      className="glass glass-deep muncul gulir m-auto max-h-[92dvh] w-[min(46rem,94vw)] overflow-y-auto rounded-[32px] p-0 text-kabut backdrop:bg-black/50">
      <div className="p-5 sm:p-7">
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 className="text-2xl font-extrabold">{judul}</h2>
          <button className="btn btn-kaca !px-3 !py-1.5" onClick={onClose}>Tutup</button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
