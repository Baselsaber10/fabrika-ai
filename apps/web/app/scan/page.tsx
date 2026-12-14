"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { TopBar } from "@/components/TopBar";
import { FAMILIES, SIZES, type Family, type SizeLevel } from "@/lib/api-types";
import { useFlow } from "@/lib/flow";
import styles from "./scan.module.css";

export default function ScanPage() {
  const { t, photo, scan, scanError, analysis, decisions, decide, extra, addExtra, removeExtra, rescan } = useFlow();
  const router = useRouter();
  const [adding, setAdding] = useState(false);
  const [fam, setFam] = useState<Family>("panel");
  const [size, setSize] = useState<SizeLevel>("small");

  if (!photo) {
    return (
      <main className="screen">
        <TopBar back="/start" step={4} />
        <div className="pad stack" style={{ marginTop: 40 }}>
          <div className="card">{t.scan.noPhoto}</div>
          <Link className="btn btn-primary" href="/start">{t.home.cta}</Link>
        </div>
      </main>
    );
  }

  const damages = analysis?.damages || [];
  const confirmed = damages.filter((d) => decisions[d.id]).length + extra.length;
  const aspect = photo.width / photo.height;

  return (
    <main className="screen">
      <TopBar back="/part" step={4} />
      <div className="pad" style={{ marginTop: 12 }}>
        <h1>{scan === "working" ? t.scan.h1 : scan === "done" ? (damages.length ? t.scan.found(damages.length) : t.scan.nothing) : t.scan.h1}</h1>
        <p className="lead" aria-live="polite">{scan === "working" ? t.scan.working : scan === "done" && !damages.length ? t.scan.nothingSub : ""}</p>
      </div>

      <div className="pad" style={{ marginTop: 14 }}>
        <div className={styles.photo} style={{ aspectRatio: String(aspect) }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={photo.url} alt="" />
          {scan === "working" ? (
            <div className={styles.hud} aria-hidden="true">
              <i className={styles.line} />
              <b /><b /><b /><b />
            </div>
          ) : null}
          {scan === "done" ? (
            <svg className={styles.overlay} viewBox={`0 0 ${aspect} 1`} preserveAspectRatio="none" aria-hidden="true">
              {damages.map((d) =>
                d.polygons.map((poly, i) => (
                  <polygon
                    key={d.id + "-" + i}
                    points={poly.map(([x, y]) => `${x * aspect},${y}`).join(" ")}
                    className={decisions[d.id] === false ? styles.rejected : d.tier === "auto" || decisions[d.id] ? styles.sure : styles.maybe}
                  />
                )),
              )}
            </svg>
          ) : null}
        </div>
      </div>

      <div className="pad stack" style={{ marginTop: 14 }}>
        {scan === "error" ? (
          <div className="card error stack" role="alert">
            <div>{scanError === "tooBig" ? t.scan.tooBig : scanError === "busy" ? t.scan.busy : t.scan.failed}</div>
            <button type="button" className="btn btn-small" onClick={rescan}>{t.retry}</button>
          </div>
        ) : null}

        {damages.map((d, n) => {
          const yes = decisions[d.id];
          return (
            <div key={d.id} className={"card " + styles.item + (yes === false ? " " + styles.off : "")}>
              <span className={styles.num + " " + (d.tier === "auto" ? styles.numSure : styles.numMaybe)}>{n + 1}</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600 }}>{t.damage[d.damage_class] || d.damage_class} · {t.size[d.size_level]}</div>
                <div className="small muted">{d.tier === "auto" ? t.scan.sure : t.scan.suggested}</div>
              </div>
              <div className="row" style={{ gap: 6 }} role="group">
                <button type="button" className="chip" aria-pressed={yes === true} onClick={() => decide(d.id, true)}>{t.scan.yes}</button>
                <button type="button" className="chip" aria-pressed={yes === false} onClick={() => decide(d.id, false)}>{t.scan.no}</button>
              </div>
            </div>
          );
        })}

        {extra.map((x, i) => (
          <div key={"x" + i} className={"card " + styles.item}>
            <span className={styles.num + " " + styles.numSure}>+</span>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600 }}>{t.family[x.family]} · {t.size[x.size_level]}</div>
              <div className="small muted">{t.scan.yours}</div>
            </div>
            <button type="button" className="chip" onClick={() => removeExtra(i)}>{t.scan.remove}</button>
          </div>
        ))}

        {scan === "done" || scan === "error" ? (
          adding ? (
            <div className="card stack">
              <b>{t.scan.addTitle}</b>
              <div>
                <div className="label">{t.scan.kind}</div>
                <div className="chips wrap">
                  {FAMILIES.map((f) => <button key={f} type="button" className="chip" aria-pressed={fam === f} onClick={() => setFam(f)}>{t.family[f]}</button>)}
                </div>
              </div>
              <div>
                <div className="label">{t.scan.size}</div>
                <div className="chips wrap">
                  {SIZES.map((s) => <button key={s} type="button" className="chip" aria-pressed={size === s} onClick={() => setSize(s)}>{t.size[s]}</button>)}
                </div>
              </div>
              <div className="row">
                <button type="button" className="btn btn-small btn-primary" onClick={() => { addExtra({ family: fam, size_level: size }); setAdding(false); }}>{t.scan.save}</button>
                <button type="button" className="btn btn-small" onClick={() => setAdding(false)}>{t.scan.cancel}</button>
              </div>
            </div>
          ) : (
            <button type="button" className="link" style={{ alignSelf: "flex-start" }} onClick={() => setAdding(true)}>{t.scan.add}</button>
          )
        ) : null}
      </div>

      <div className="sheet-bottom stack">
        {scan === "done" && confirmed === 0 ? <div className="small muted" style={{ textAlign: "center" }}>{t.scan.needOne}</div> : null}
        <button type="button" className="btn btn-primary" disabled={confirmed === 0} onClick={() => router.push("/result")}>{t.scan.cta}</button>
      </div>
    </main>
  );
}
