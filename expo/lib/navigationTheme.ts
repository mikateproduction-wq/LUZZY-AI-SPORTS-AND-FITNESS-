/**
 * Couleurs de navigation dérivées du thème de l'application, sans dépendance native (testable).
 * Sans elles, React Navigation peint son fond clair par défaut derrière les écrans : il apparaît
 * comme un flash blanc pendant la transition entre deux onglets.
 */

/** Vrai si une couleur #RRGGBB est sombre (luminance perçue). */
export function isDarkColor(hex: string): boolean {
  const match = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex);
  if (!match) return false;
  const [r, g, b] = match.slice(1).map((part) => parseInt(part, 16));
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 < 0.5;
}

/** Durée du changement d'onglet, en millisecondes. */
export const TAB_CROSS_FADE_MS = 200;

/**
 * Opacité d'un onglet selon sa progression (0 : affiché, ±1 : masqué). Les deux onglets suivent des
 * progressions complémentaires (p et 1 - p) : le plateau à 1 jusqu'à ±0,5 garantit qu'à tout instant
 * l'un des deux est totalement opaque.
 */
export const TAB_CROSS_FADE = {
  inputRange: [-1, -0.5, 0, 0.5, 1],
  outputRange: [0, 1, 1, 1, 0],
};
