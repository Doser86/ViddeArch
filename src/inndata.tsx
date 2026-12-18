// ViddeArch – liten innskrivingsdialog (Electron støtter ikke window.prompt).
import { useEffect, useRef, useState } from "react";
import { t } from "./i18n";

export type Sporsmal = { tittel: string; tekst?: string; enhet?: string; verdi?: string; tall?: boolean; ok: (v: string) => void };

export function Inndata({ s, lukk }: { s: Sporsmal; lukk: () => void }) {
  const [v, settV] = useState(s.verdi ?? "");
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => { ref.current?.focus(); ref.current?.select(); }, []);
  const gyldig = !s.tall || (v.trim() !== "" && !isNaN(Number(v.replace(",", "."))));
  const send = () => { if (!gyldig) return; lukk(); s.ok(s.tall ? String(Number(v.replace(",", "."))) : v); };
  return (
    <div className="va-dialog-bak" onClick={lukk}>
      <div className="va-dialog va-inndata" onClick={(e) => e.stopPropagation()}>
        <h3>{s.tittel}</h3>
        {s.tekst && <p className="va-dempet">{s.tekst}</p>}
        <div className="va-rad">
          <input ref={ref} value={v} onChange={(e) => settV(e.target.value)} inputMode={s.tall ? "decimal" : undefined}
            onKeyDown={(e) => { if (e.key === "Enter") send(); if (e.key === "Escape") lukk(); }} />
          {s.enhet && <i>{s.enhet}</i>}
        </div>
        {s.tall && !gyldig && v.trim() !== "" && <p className="va-feiltekst">{t("Skriv et tall, f.eks. 150 eller -20")}</p>}
        <div className="va-rad va-slutt"><button onClick={lukk}>{t("Avbryt")}</button><button className="va-primar" disabled={!gyldig} onClick={send}>{t("OK")}</button></div>
      </div>
    </div>);
}
