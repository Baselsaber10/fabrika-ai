"use client";

import Link from "next/link";
import { TopBar } from "@/components/TopBar";
import { useFlow } from "@/lib/flow";
import styles from "./welcome.module.css";

export default function Welcome() {
  const { t } = useFlow();
  const w = t.welcome;
  return (
    <main className={styles.page}>
      <picture>
        <source media="(min-width: 900px)" srcSet="/img/bg-login-wide.jpg" />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img className={styles.bg} src="/img/bg-login.jpg" alt="" />
      </picture>
      <div className={styles.shade} aria-hidden="true" />
      <TopBar logo glass />

      <div className={styles.sheet}>
        <div className={styles.pill}>
          <span />
          {w.pill}
        </div>
        <h1 className={styles.h1}>
          {w.h1a}
          <br />
          <span>{w.h1b}</span>
        </h1>
        <p className={styles.lead}>{w.lead}</p>

        <Link href="/start" className="btn btn-primary">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z" /><circle cx="12" cy="13.5" r="3.5" /></svg>
          {w.start}
        </Link>

        <div className={styles.divider}>
          <span />
          {w.save}
          <span />
        </div>
        {/* Accounts are not built yet: the buttons show what is coming and do nothing. */}
        <div className={styles.accounts}>
          <button type="button" className={styles.soonBtn} disabled aria-describedby="soon">
            <b className={styles.g} aria-hidden="true">G</b>
            {w.google}
          </button>
          <button type="button" className={styles.soonBtn} disabled aria-describedby="soon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 7l9 6 9-6" /></svg>
            {w.email}
          </button>
        </div>
        <p id="soon" className={styles.note}>{w.note}</p>
      </div>
    </main>
  );
}
