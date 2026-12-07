const REGIONAL_INDICATOR_A = 0x1f1e6;
const ASCII_A = 65;

/**
 * Drapeau emoji à partir d'un code ISO 3166-1 alpha-2 (ex. "CD" → 🇨🇩).
 * Renvoie une chaîne vide si le code est absent ou invalide.
 */
export function countryFlag(code: string | null | undefined): string {
  if (!code || !/^[A-Za-z]{2}$/.test(code)) return '';
  return String.fromCodePoint(
    ...code
      .toUpperCase()
      .split('')
      .map((c) => REGIONAL_INDICATOR_A + c.charCodeAt(0) - ASCII_A)
  );
}
