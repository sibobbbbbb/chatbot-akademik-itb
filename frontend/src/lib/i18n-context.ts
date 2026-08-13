import { createContext, useContext } from "react";
import type { TranslationKey } from "./dictionary";

export type Language = "id" | "en";

export const LANGUAGE_LABELS: Record<Language, string> = {
  id: "Bahasa Indonesia",
  en: "English",
};

export interface I18nContextValue {
  lang: Language;
  setLang: (lang: Language) => void;
  /** Look up a key in the active language. `vars` fills `{name}` placeholders. */
  t: (key: TranslationKey, vars?: Record<string, string | number>) => string;
}

export const I18nContext = createContext<I18nContextValue | null>(null);

export const useI18n = () => {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used within an I18nProvider");
  return ctx;
};
