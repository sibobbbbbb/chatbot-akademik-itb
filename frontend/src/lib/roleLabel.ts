import type { TranslationKey } from "./dictionary";

/**
 * The API returns roles as Indonesian slugs (mahasiswa / dosen / tendik). They
 * are rendered straight into the UI, so they need translating like any other
 * label — an English interface otherwise shows "Mahasiswa" next to "Student".
 * Unknown values fall through unchanged rather than being swallowed.
 */
export const roleLabel = (
  role: string | undefined,
  t: (key: TranslationKey) => string,
) => {
  switch (role?.toLowerCase()) {
    case "mahasiswa":
      return t("role.mahasiswa");
    case "dosen":
      return t("role.dosen");
    case "tendik":
      return t("role.tendik");
    default:
      return role ?? "";
  }
};
