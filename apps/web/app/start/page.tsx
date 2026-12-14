"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { TopBar } from "@/components/TopBar";
import { useFlow } from "@/lib/flow";
import { preparePhoto } from "@/lib/image";
import styles from "./home.module.css";

export default function Home() {
  const { t, setPhoto, reset } = useFlow();
  const router = useRouter();
  const camera = useRef<HTMLInputElement>(null);
  const gallery = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setErr(false);
    try {
      const photo = await preparePhoto(file);
      reset();
      setPhoto(photo); // the check starts now, while the user picks the car and the part
      router.push("/car");
    } catch {
      setErr(true);
      setBusy(false);
    }
  }

  return (
    <main className="screen">
      <div className={styles.hero} aria-hidden="true">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/img/hero-night.jpg" alt="" />
      </div>
      <TopBar back="/" glass />
      <div className={"pad " + styles.body}>
        <div className={styles.pill}>
          <span />
          {t.home.pill}
        </div>
        <h1 className={styles.h1}>{t.home.h1}</h1>
        <p className="lead">{t.home.lead}</p>
        <ol className={styles.steps}>
          {t.home.steps.map((s, i) => (
            <li key={s}>
              <b>{i + 1}</b>
              {s}
            </li>
          ))}
        </ol>
      </div>

      <div className="sheet-bottom stack">
        {err ? <div className="card error small" role="alert">{t.home.badPhoto}</div> : null}
        <button type="button" className="btn btn-primary" disabled={busy} onClick={() => camera.current?.click()}>
          {busy ? <span className="spinner" style={{ width: 22, height: 22 }} /> : (
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z" /><circle cx="12" cy="13.5" r="3.5" /></svg>
          )}
          {busy ? t.home.preparing : t.home.cta}
        </button>
        <button type="button" className="link" style={{ alignSelf: "center" }} disabled={busy} onClick={() => gallery.current?.click()}>
          {t.home.gallery}
        </button>
        <p className="small muted" style={{ margin: 0, textAlign: "center" }}>{t.home.privacy}</p>
        <input ref={camera} className="sr" type="file" accept="image/*" capture="environment" onChange={onFile} tabIndex={-1} aria-hidden="true" />
        <input ref={gallery} className="sr" type="file" accept="image/*" onChange={onFile} tabIndex={-1} aria-hidden="true" />
      </div>
    </main>
  );
}
