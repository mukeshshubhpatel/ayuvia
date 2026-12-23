import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { translate, type MsgKey } from "@shared/messages";
import type { Lang } from "@shared/types";
import { readItem, writeItem } from "./storage";

export { languageName, type MsgKey } from "@shared/messages";

const LANG_KEY = "ac_lang";

interface I18n {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: MsgKey) => string;
}

const I18nContext = createContext<I18n | null>(null);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");

  useEffect(() => {
    readItem(LANG_KEY).then((v) => v === "hi" && setLangState("hi"));
  }, []);

  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    void writeItem(LANG_KEY, l);
  }, []);

  const value = useMemo<I18n>(() => ({ lang, setLang, t: (key) => translate(lang, key) }), [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside LanguageProvider");
  return ctx;
}
