"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { TopBar } from "@/components/TopBar";
import type { Advice, AdviseRequest, Answers, Question } from "@/lib/api-types";
import { useFlow } from "@/lib/flow";
import { partByKey } from "@/lib/parts";
import { drawReport, shareReport } from "@/lib/report";
import styles from "./result.module.css";

export default function ResultPage() {
  const { t, lang, car, partKey, photo, analysis, decisions, extra, answers, setAnswers, reset } = useFlow();
  const router = useRouter();
  const part = partByKey(partKey);
  const [advice, setAdvice] = useState<Advice | null>(null);
  const [err, setErr] = useState(false);
  const [skipped, setSkipped] = useState<Set<Question>>(new Set());
  const [sharing, setSharing] = useState(false);

  const confirmed = useMemo(() => (analysis?.damages || []).filter((d) => decisions[d.id]), [analysis, decisions]);
  const request: AdviseRequest | null = useMemo(() => {
    if (!car || !part) return null;
    return {
      car: { make: car.make, model: car.model, year: car.year },
      part: part.api,
      side: part.side,
      damages: [...confirmed.map((d) => ({ family: d.family, size_level: d.size_level })), ...extra],
      answers,
    };
  }, [car, part, confirmed, extra, answers]);

  useEffect(() => {
    if (!request || request.damages.length === 0) return;
    const ctrl = new AbortController();
    setErr(false);
    fetch("/api/advise", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request), signal: ctrl.signal })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((a: Advice) => setAdvice(a))
      .catch((e) => { if (!(e instanceof DOMException && e.name === "AbortError")) setErr(true); });
    return () => ctrl.abort();
  }, [request]);

  if (!car || !part || !photo) {
    return (
      <main className="screen">
        <TopBar back="/start" />
        <div className="pad stack" style={{ marginTop: 40 }}>
          <div className="card">{t.scan.noPhoto}</div>
          <Link className="btn btn-primary" href="/start">{t.home.cta}</Link>
        </div>
      </main>
    );
  }

  const answer = (q: Question, v: boolean | null) => {
    if (v === null) setSkipped((s) => new Set(s).add(q));
    else setAnswers({ ...answers, [q]: v } as Answers);
  };
  const open = (advice?.questions || []).filter((q) => !skipped.has(q));
  const cost = advice?.cost;
  const fmt = (n: number) => n.toLocaleString(lang === "ar" ? "ar-EG" : "en-US");
  const costLine = cost?.status === "estimated" && cost.min != null && cost.max != null ? `${fmt(cost.min)} – ${fmt(cost.max)} ${t.result.egp}` : null;
  const carLine = lang === "ar" ? `${car.makeAr} ${car.modelAr === "-" ? "" : car.modelAr} ${car.year}`.replace(/\s+/g, " ") : `${car.make} ${car.model === "-" ? "" : car.model} ${car.year}`.replace(/\s+/g, " ");
  const partLine = t.part_name[part.api] + (part.side === "center" ? "" : " · " + t.part.side[part.side]);

  async function share() {
    if (!advice || !photo) return;
    setSharing(true);
    try {
      const blob = await drawReport({ lang, t, photo, damages: confirmed, carLine, partLine, advice, costLine });
      await shareReport(blob, t.result.reportTitle);
    } finally {
      setSharing(false);
    }
  }

  return (
    <main className="screen">
      <TopBar back="/scan" />
      <div className="pad" style={{ marginTop: 12 }}>
        <h1>{t.result.h1}</h1>
        <p className="lead">{partLine} · {carLine}</p>
      </div>

      <div className="pad stack" style={{ marginTop: 16 }}>
        {err ? (
          <div className="card error" role="alert">{t.result.failed}</div>
        ) : !advice ? (
          <div className="card row"><span className="spinner" style={{ width: 22, height: 22 }} />{t.result.loading}</div>
        ) : (
          <>
            {open.length ? (
              <div className={"card stack " + styles.ask}>
                <b>{t.result.questionsTitle}</b>
                {open.map((q) => (
                  <div key={q} className="stack" style={{ gap: 8 }}>
                    <div>{t.questions[q]}</div>
                    <div className="row" role="group" aria-label={t.questions[q]}>
                      <button type="button" className="chip" aria-pressed={answers[q] === true} onClick={() => answer(q, true)}>{t.result.yes}</button>
                      <button type="button" className="chip" aria-pressed={answers[q] === false} onClick={() => answer(q, false)}>{t.result.no}</button>
                      <button type="button" className="chip" onClick={() => answer(q, null)}>{t.result.unsure}</button>
                    </div>
                  </div>
                ))}
              </div>
            ) : null}

            <div className={"card " + (advice.method ? (advice.keeps_factory_paint ? styles.ok : styles.warn) : "")} aria-live="polite">
              <div className={styles.verdict}>{advice.method ? (advice.keeps_factory_paint ? t.result.fabrika : t.result.notFabrika) : t.result.pending}</div>
              {advice.method ? <div className="small" style={{ marginTop: 4 }}>{advice.keeps_factory_paint ? t.result.fabrikaSub : t.result.notFabrikaSub}</div> : null}
            </div>

            <div className={"card " + styles.facts}>
              {advice.method ? (
                <div>
                  <div className="label">{t.result.method}</div>
                  <div className={styles.big}>{t.method[advice.method] || advice.method}</div>
                  {advice.alternatives.length ? <div className="small muted">{t.result.alt} {advice.alternatives.map((m) => t.method[m] || m).join("، ")}</div> : null}
                </div>
              ) : null}
              <div>
                <div className="label">{t.result.depth}</div>
                <div className={styles.big}>{t.depthName[advice.depth]}</div>
              </div>
              {advice.method ? (
                <div>
                  <div className="label">{t.result.cost}</div>
                  {costLine ? (
                    <>
                      <div className={styles.big}>{costLine}</div>
                      {cost?.note === "part_price_not_included" ? <div className="small muted">{t.result.partPrice}</div> : null}
                      {cost?.as_of ? <div className="small muted">{t.result.asOf(cost.as_of)}</div> : null}
                    </>
                  ) : (
                    <div className="small muted">{cost?.note === "no_price_for_this_case" ? t.result.noCostCase : t.result.noCost}</div>
                  )}
                </div>
              ) : null}
            </div>

            {advice.notes.filter((n) => t.note[n]).map((n) => <div key={n} className="card small">{t.note[n]}</div>)}
            <p className="small muted" style={{ margin: 0 }}>{t.result.disclaimer}</p>
          </>
        )}
      </div>

      <div className="sheet-bottom stack">
        <button type="button" className="btn btn-primary" disabled={!advice || sharing} onClick={share}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 20l1.3-3.9A8 8 0 1 1 8 19.2z" /></svg>
          {t.result.share}
        </button>
        <div className="row">
          <Link className="btn btn-small" style={{ flex: 1 }} href="/workshops">{t.result.workshops}</Link>
          <button type="button" className="btn btn-small" style={{ flex: 1 }} onClick={() => { reset(); router.push("/start"); }}>{t.result.again}</button>
        </div>
      </div>
    </main>
  );
}
