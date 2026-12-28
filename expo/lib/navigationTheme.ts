/** Réglages de navigation sans dépendance native (testables). */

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
