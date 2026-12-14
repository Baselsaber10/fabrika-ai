"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { TopBar } from "@/components/TopBar";
import { BRANDS, COLORS, norm, years, type Brand } from "@/lib/cars";
import { useFlow } from "@/lib/flow";
import styles from "./car.module.css";

export default function CarPage() {
  const { t, lang, car, saveCar, setCar } = useFlow();
  const router = useRouter();
  const saved = car ? BRANDS.find((b) => b.id === car.brandId) || null : null;
  const [brand, setBrand] = useState<Brand | null>(saved);
  const [custom, setCustom] = useState<string | null>(car && !car.brandId ? car.make : null);
  const [model, setModel] = useState<string>(car?.model || "");
  const [year, setYear] = useState<number>(car?.year || new Date().getFullYear() - 3);
  const [colorId, setColorId] = useState<string>(car?.colorId || "silver");
  const [save, setSave] = useState<boolean>(saveCar);
  const [q, setQ] = useState("");
  const [all, setAll] = useState(false);

  const name = (x: { ar: string; en: string }) => (lang === "ar" ? x.ar : x.en);
  const results = useMemo(() => {
    const n = norm(q);
    if (!n) return [];
    const out: { brand: Brand; model?: string }[] = [];
    for (const b of BRANDS) {
      if (norm(b.ar).includes(n) || norm(b.en).includes(n)) out.push({ brand: b });
      for (const m of b.models) if (norm(m.ar).includes(n) || norm(m.en).includes(n)) out.push({ brand: b, model: m.en });
    }
    return out.slice(0, 12);
  }, [q]);

  function pickBrand(b: Brand, m?: string) {
    setBrand(b);
    setCustom(null);
    setModel(m || "");
    setQ("");
    setAll(false);
  }

  const modelObj = brand?.models.find((m) => m.en === model);
  const ready = (brand && modelObj) || (custom && custom.length > 0);

  function next() {
    const color = COLORS.find((c) => c.id === colorId) || COLORS[1];
    if (brand && modelObj) {
      setCar({ brandId: brand.id, make: brand.en, makeAr: brand.ar, model: modelObj.en, modelAr: modelObj.ar, year, colorId: color.id, color: color.hex }, save);
    } else if (custom) {
      setCar({ brandId: null, make: custom.slice(0, 40), makeAr: custom.slice(0, 40), model: "-", modelAr: "-", year, colorId: color.id, color: color.hex }, save);
    } else return;
    router.push("/part");
  }

  const popular = BRANDS.filter((b) => b.pop);
  return (
    <main className="screen">
      <div className={styles.band} aria-hidden="true">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/img/detail-lamp.jpg" alt="" />
      </div>
      <TopBar back="/start" step={2} glass />
      <div className={"pad " + styles.head}>
        <h1>{t.car.h1}</h1>
        <p className="lead">{t.car.sub}</p>
      </div>

      <div className="pad stack" style={{ marginTop: 18 }}>
        <input className="field" type="search" value={q} onChange={(e) => setQ(e.target.value.slice(0, 40))} placeholder={t.car.search} aria-label={t.car.search} enterKeyHint="search" />

        {q ? (
          <div className="card stack" aria-live="polite">
            <div className="label" style={{ margin: 0 }}>{t.car.results}</div>
            {results.length === 0 ? <div className="small muted">{t.car.none}</div> : null}
            {results.map((r, i) => (
              <button key={i} type="button" className={styles.result} onClick={() => pickBrand(r.brand, r.model)}>
                {name(r.brand)}
                {r.model ? " · " + name(r.brand.models.find((m) => m.en === r.model)!) : ""}
              </button>
            ))}
            <button type="button" className="link" style={{ alignSelf: "flex-start" }} onClick={() => { setCustom(q.trim()); setBrand(null); setModel(""); setQ(""); }}>
              {t.car.custom(q.trim())}
            </button>
          </div>
        ) : (
          <div>
            <div className="label">{t.car.popular}</div>
            <div className="chips wrap">
              {popular.map((b) => (
                <button key={b.id} type="button" className="chip" aria-pressed={brand?.id === b.id} onClick={() => pickBrand(b)}>{name(b)}</button>
              ))}
              <button type="button" className="chip" aria-expanded={all} onClick={() => setAll(!all)}>{t.car.all(BRANDS.length)}</button>
            </div>
            {all ? (
              <div className={"card " + styles.all}>
                {[...BRANDS].sort((a, b) => name(a).localeCompare(name(b), lang)).map((b) => (
                  <button key={b.id} type="button" className={styles.result} onClick={() => pickBrand(b)}>{name(b)}</button>
                ))}
              </div>
            ) : null}
          </div>
        )}

        {brand || custom ? (
          <div className="card stack">
            <div className="row" style={{ justifyContent: "space-between" }}>
              <b>{brand ? name(brand) : custom}</b>
              {custom ? <span className="small muted">✎</span> : null}
            </div>
            <div className={styles.grid}>
              {brand ? (
                <label className="stack" style={{ gap: 6 }}>
                  <span className="label" style={{ margin: 0 }}>{t.car.model}</span>
                  <select className="field" value={model} onChange={(e) => setModel(e.target.value)}>
                    <option value="" disabled>{t.car.pickModel}</option>
                    {brand.models.map((m) => (
                      <option key={m.en} value={m.en}>{name(m)} · {t.car.body[m.body]}</option>
                    ))}
                  </select>
                </label>
              ) : null}
              <label className="stack" style={{ gap: 6 }}>
                <span className="label" style={{ margin: 0 }}>{t.car.year}</span>
                <select className="field" value={year} onChange={(e) => setYear(Number(e.target.value))}>
                  {years().map((y) => <option key={y} value={y}>{y}</option>)}
                </select>
              </label>
            </div>
            <div>
              <div className="label">{t.car.color}</div>
              <div className="swatches" role="group" aria-label={t.car.color}>
                {COLORS.map((c) => (
                  <button key={c.id} type="button" className="sw" style={{ background: c.hex }} aria-label={name(c)} aria-pressed={colorId === c.id} onClick={() => setColorId(c.id)} />
                ))}
              </div>
            </div>
            <label className="row small">
              <input type="checkbox" checked={save} onChange={(e) => setSave(e.target.checked)} style={{ width: 20, height: 20, accentColor: "var(--accent)" }} />
              {t.car.save}
            </label>
          </div>
        ) : null}
      </div>

      <div className="sheet-bottom">
        <button type="button" className="btn btn-primary" disabled={!ready} onClick={next}>{t.cont}</button>
      </div>
    </main>
  );
}
