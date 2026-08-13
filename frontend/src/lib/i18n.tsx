import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { I18nContext, type Language } from "./i18n-context";
import { dictionary, type TranslationKey } from "./dictionary";

const LANGUAGE_STORAGE_KEY = "language";

function getInitialLanguage(): Language {
  const stored = localStorage.getItem(LANGUAGE_STORAGE_KEY);
  if (stored === "id" || stored === "en") return stored;
  // Indonesian is the institutional default; English is opt-in. Browser locale
  // is a poor signal here — plenty of ITB staff run English-locale machines.
  return "id";
}

export const I18nProvider = ({ children }: { children: ReactNode }) => {
  const [lang, setLangState] = useState<Language>(getInitialLanguage);

  useEffect(() => {
    localStorage.setItem(LANGUAGE_STORAGE_KEY, lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next: Language) => setLangState(next), []);

  const t = useCallback(
    (key: TranslationKey, vars?: Record<string, string | number>) => {
      const table = dictionary[lang];
      let text: string = table[key] ?? dictionary.id[key] ?? key;
      if (vars) {
        for (const [name, value] of Object.entries(vars)) {
          text = text.replaceAll(`{${name}}`, String(value));
        }
      }
      return text;
    },
    [lang],
  );

  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};
