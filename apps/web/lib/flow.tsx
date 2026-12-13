"use client";

// The state of one check, shared by every screen: photo → car → part → scan → result.
// The photo stays in memory only. The language, the lighting and (if the user asks) the car
// are remembered on this phone.

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import type { Analysis, Answers, Family, SizeLevel } from "./api-types";
import { DICT, type Dict, type Lang } from "./i18n";
import type { Photo } from "./image";

export type Theme = "dark" | "light";
export type CarInfo = {
  brandId: string | null;
  make: string;
  makeAr: string;
  model: string;
  modelAr: string;
  year: number;
  colorId: string;
  color: string;
};
export type ExtraDamage = { family: Family; size_level: SizeLevel };
export type ScanState = "idle" | "working" | "done" | "error";

type Flow = {
  lang: Lang;
  t: Dict;
  theme: Theme;
  car: CarInfo | null;
  saveCar: boolean;
  partKey: string | null;
  photo: Photo | null;
  scan: ScanState;
  scanError: string | null;
  analysis: Analysis | null;
  decisions: Record<number, boolean>;
  extra: ExtraDamage[];
  answers: Answers;
  setLang: (l: Lang) => void;
  toggleTheme: () => void;
  setCar: (c: CarInfo, save: boolean) => void;
  setPart: (k: string | null) => void;
  setPhoto: (p: Photo) => void;
  rescan: () => void;
  decide: (id: number, yes: boolean) => void;
  addExtra: (d: ExtraDamage) => void;
  removeExtra: (i: number) => void;
  setAnswers: (a: Answers) => void;
  reset: () => void;
};

const Ctx = createContext<Flow | null>(null);
const KEY = { lang: "fabrika.lang", theme: "fabrika.theme", car: "fabrika.car" };

const read = (k: string) => {
  try {
    return localStorage.getItem(k);
  } catch {
    return null;
  }
};
const write = (k: string, v: string | null) => {
  try {
    if (v === null) localStorage.removeItem(k);
    else localStorage.setItem(k, v);
  } catch {
    /* private mode: nothing is remembered */
  }
};

function isCar(x: unknown): x is CarInfo {
  if (!x || typeof x !== "object") return false;
  const c = x as Record<string, unknown>;
  return typeof c.make === "string" && typeof c.model === "string" && typeof c.year === "number" && typeof c.color === "string" && /^#[0-9a-f]{6}$/i.test(c.color);
}

export function FlowProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("ar");
  const [theme, setTheme] = useState<Theme>("dark");
  const [car, setCarState] = useState<CarInfo | null>(null);
  const [saveCar, setSaveCar] = useState(true);
  const [partKey, setPart] = useState<string | null>(null);
  const [photo, setPhotoState] = useState<Photo | null>(null);
  const [scan, setScan] = useState<ScanState>("idle");
  const [scanError, setScanError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [decisions, setDecisions] = useState<Record<number, boolean>>({});
  const [extra, setExtra] = useState<ExtraDamage[]>([]);
  const [answers, setAnswers] = useState<Answers>({});
  const run = useRef(0);

  // What this phone remembers, read once after the first render.
  useEffect(() => {
    const l = read(KEY.lang);
    if (l === "ar" || l === "en") setLangState(l);
    setTheme(document.documentElement.dataset.theme === "light" ? "light" : "dark");
    try {
      const c = JSON.parse(read(KEY.car) || "null");
      if (isCar(c)) setCarState(c);
    } catch {
      /* a broken saved car is ignored */
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  }, [lang]);

  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    write(KEY.lang, l);
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((old) => {
      const next = old === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      write(KEY.theme, next);
      return next;
    });
  }, []);

  const setCar = useCallback((c: CarInfo, save: boolean) => {
    setCarState(c);
    setSaveCar(save);
    write(KEY.car, save ? JSON.stringify(c) : null);
  }, []);

  const analyze = useCallback(async (p: Photo) => {
    const id = ++run.current;
    setScan("working");
    setScanError(null);
    setAnalysis(null);
    setDecisions({});
    setAnswers({});
    try {
      const form = new FormData();
      form.append("image", p.blob, "photo.jpg");
      const res = await fetch("/api/analyze", { method: "POST", body: form });
      if (id !== run.current) return;
      if (!res.ok) {
        setScanError(res.status === 413 ? "tooBig" : res.status === 429 ? "busy" : "failed");
        setScan("error");
        return;
      }
      const a = (await res.json()) as Analysis;
      if (id !== run.current) return;
      // Damages the model is sure of start confirmed; suggestions wait for the user.
      const d: Record<number, boolean> = {};
      for (const dm of a.damages) if (dm.tier === "auto") d[dm.id] = true;
      setAnalysis(a);
      setDecisions(d);
      setScan("done");
    } catch {
      if (id !== run.current) return;
      setScanError("failed");
      setScan("error");
    }
  }, []);

  const setPhoto = useCallback(
    (p: Photo) => {
      setPhotoState((old) => {
        if (old) URL.revokeObjectURL(old.url);
        return p;
      });
      setExtra([]);
      void analyze(p);
    },
    [analyze],
  );

  const rescan = useCallback(() => {
    if (photo) void analyze(photo);
  }, [photo, analyze]);

  const decide = useCallback((id: number, yes: boolean) => {
    setDecisions((d) => ({ ...d, [id]: yes }));
    setAnswers({});
  }, []);
  const addExtra = useCallback((x: ExtraDamage) => {
    setExtra((e) => (e.length >= 10 ? e : [...e, x]));
    setAnswers({});
  }, []);
  const removeExtra = useCallback((i: number) => {
    setExtra((e) => e.filter((_, j) => j !== i));
    setAnswers({});
  }, []);

  const reset = useCallback(() => {
    run.current++;
    setPhotoState((old) => {
      if (old) URL.revokeObjectURL(old.url);
      return null;
    });
    setPart(null);
    setScan("idle");
    setScanError(null);
    setAnalysis(null);
    setDecisions({});
    setExtra([]);
    setAnswers({});
  }, []);

  const value = useMemo<Flow>(
    () => ({
      lang, t: DICT[lang], theme, car, saveCar, partKey, photo, scan, scanError, analysis, decisions, extra, answers,
      setLang, toggleTheme, setCar, setPart, setPhoto, rescan, decide, addExtra, removeExtra, setAnswers, reset,
    }),
    [lang, theme, car, saveCar, partKey, photo, scan, scanError, analysis, decisions, extra, answers, setLang, toggleTheme, setCar, setPhoto, rescan, decide, addExtra, removeExtra, reset],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useFlow(): Flow {
  const f = useContext(Ctx);
  if (!f) throw new Error("useFlow outside FlowProvider");
  return f;
}
