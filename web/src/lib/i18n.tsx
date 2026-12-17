// EN/VI as inline pairs next to their use (D10.8): t("Files", "Tệp"). Language kept in localStorage `dh-lang`.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export type Lang = "en" | "vi";
const KEY = "dh-lang";

type I18n = { lang: Lang; setLang: (lang: Lang) => void; t: (en: string, vi: string) => string };
const Ctx = createContext<I18n | null>(null);

/** The saved language; English unless the user picked Vietnamese. */
export function storedLang(): Lang {
  const saved = typeof localStorage !== "undefined" ? localStorage.getItem(KEY) : null;
  return saved === "vi" ? "vi" : "en";
}

export function I18nProvider({ children, lang: forced }: { children: ReactNode; lang?: Lang }) {
  const [lang, setState] = useState<Lang>(forced ?? storedLang);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  const setLang = useCallback((next: Lang) => {
    localStorage.setItem(KEY, next);
    setState(next);
  }, []);
  const value = useMemo<I18n>(() => ({ lang, setLang, t: (en, vi) => (lang === "vi" ? vi : en) }), [lang, setLang]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useI18n(): I18n {
  const value = useContext(Ctx);
  if (!value) throw new Error("useI18n outside I18nProvider");
  return value;
}

export function useT(): I18n["t"] {
  return useI18n().t;
}
