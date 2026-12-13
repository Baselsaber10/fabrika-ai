"use client";

import Link from "next/link";
import { useFlow } from "@/lib/flow";

type Props = { back?: string; step?: number; glass?: boolean; logo?: boolean };

/** Back button, step, and the lighting and language switches every screen has. */
export function TopBar({ back, step, glass, logo }: Props) {
  const { t, lang, setLang, theme, toggleTheme } = useFlow();
  const cls = "icon-btn" + (glass ? " glass" : "");
  return (
    <div className="top">
      {back ? (
        <Link href={back} className={cls} aria-label={t.back}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ transform: lang === "ar" ? "none" : "scaleX(-1)" }}>
            <path d="M9 6l6 6-6 6" />
          </svg>
        </Link>
      ) : logo ? (
        <div className="logo" style={glass ? { color: "#f2f4f7" } : undefined}>
          fabrika<span>.</span>
        </div>
      ) : (
        <span />
      )}
      {step ? <span className="step">{t.stepOf(step)}</span> : null}
      <div className="end">
        <button type="button" className={cls} onClick={toggleTheme} aria-label={t.themeAria}>
          {theme === "dark" ? (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" /></svg>
          ) : (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></svg>
          )}
        </button>
        <button type="button" className={cls} onClick={() => setLang(lang === "ar" ? "en" : "ar")} aria-label={t.langAria}>
          {t.langBtn}
        </button>
      </div>
    </div>
  );
}
