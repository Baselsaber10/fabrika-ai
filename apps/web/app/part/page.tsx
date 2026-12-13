"use client";

import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { TopBar } from "@/components/TopBar";
import { useFlow } from "@/lib/flow";
import { PARTS, partByKey, partByMesh } from "@/lib/parts";
import styles from "./part.module.css";

const Car3D = dynamic(() => import("@/components/Car3D"), { ssr: false });

export default function PartPage() {
  const { t, lang, car, partKey, setPart } = useFlow();
  const router = useRouter();
  const [turn, setTurn] = useState<{ mesh: number; nonce: number } | null>(null);
  const [toast, setToast] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const chips = useRef<HTMLDivElement>(null);
  const pick = partByKey(partKey);

  useEffect(() => () => clearTimeout(timer.current), []);
  // Keep the picked chip in view when the pick came from the 3D car.
  useEffect(() => {
    chips.current?.querySelector<HTMLElement>('[aria-pressed="true"]')?.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
  }, [partKey]);

  const label = (k: string) => {
    const p = partByKey(k)!;
    return t.part_name[p.api] + t.part.sideShort[p.side];
  };
  function miss() {
    setToast(t.part.notPanel);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setToast(""), 1800);
  }

  return (
    <main className="screen" style={{ minHeight: "100dvh" }}>
      <TopBar back="/car" step={3} />
      <div className="pad" style={{ marginTop: 12 }}>
        <h1>{t.part.h1}</h1>
        <p className="lead">{t.part.sub}</p>
      </div>

      <div className={styles.stage}>
        <Car3D
          paint={car?.color || "#b8bec6"}
          selected={pick?.mesh || 0}
          turnTo={turn}
          onPick={(mesh) => setPart(partByMesh(mesh)?.key || null)}
          onMiss={miss}
          labels={{ loading: t.part.loading, no3d: t.part.no3d, hint: t.part.hint, aria: t.part.sub }}
        />
        <div className={styles.toast} style={{ opacity: toast ? 1 : 0 }} aria-live="polite">{toast ? <span>{toast}</span> : null}</div>
      </div>

      <div className="pad stack" style={{ marginTop: 14 }}>
        <div className={"card row " + (pick ? styles.on : "")} aria-live="polite" style={{ minHeight: 64 }}>
          <span className={styles.dot} />
          <div>
            <div style={{ fontWeight: 600 }}>{pick ? t.part_name[pick.api] : t.part.none}</div>
            <div className="small muted">{pick ? t.part.side[pick.side] : t.part.noneSub}</div>
          </div>
        </div>
        <div>
          <div className="label">{t.part.list}</div>
          <div className="chips" ref={chips} role="group" aria-label={t.part.list}>
            {PARTS.map((p) => (
              <button
                key={p.key}
                type="button"
                className="chip"
                aria-pressed={partKey === p.key}
                onClick={() => {
                  setPart(p.key);
                  if (p.mesh) setTurn({ mesh: p.mesh, nonce: Date.now() });
                }}
              >
                {label(p.key)}
              </button>
            ))}
          </div>
        </div>
        {car ? (
          <div className="small muted">
            {lang === "ar" ? `${car.makeAr} ${car.modelAr === "-" ? "" : car.modelAr} ${car.year}` : `${car.make} ${car.model === "-" ? "" : car.model} ${car.year}`}
          </div>
        ) : null}
      </div>

      <div className="sheet-bottom">
        <button type="button" className="btn btn-primary" disabled={!pick} onClick={() => router.push("/scan")}>{t.cont}</button>
      </div>
    </main>
  );
}
