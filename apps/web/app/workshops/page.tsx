"use client";

import { TopBar } from "@/components/TopBar";
import { useFlow } from "@/lib/flow";
import styles from "./workshops.module.css";

export default function WorkshopsPage() {
  const { t, lang } = useFlow();
  return (
    <main className="screen">
      <div className={styles.hero} aria-hidden="true">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/img/workshop.jpg" alt="" />
      </div>
      <TopBar back="/result" glass />
      <div className={"pad " + styles.head}>
        <h1>{t.workshops.h1}</h1>
        <p className="lead">{t.workshops.lead}</p>
      </div>
      <div className="pad stack" style={{ marginTop: 16 }}>
        {t.workshops.items.map((w) => (
          <a key={w.q} className={"card " + styles.item} href={"https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(w.q)} target="_blank" rel="noopener noreferrer">
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600 }}>{w.t}</div>
              <div className="small muted">{w.d}</div>
            </div>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ transform: lang === "ar" ? "none" : "scaleX(-1)", color: "var(--muted)" }}><path d="M15 6l-6 6 6 6" /></svg>
          </a>
        ))}
        <p className="small muted">{t.workshops.tip}</p>
      </div>
    </main>
  );
}
