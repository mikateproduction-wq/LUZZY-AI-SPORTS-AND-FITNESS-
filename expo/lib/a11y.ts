/**
 * Accessibilité : tailles de zones tactiles.
 * Apple recommande 44 x 44 pt, Google 48 x 48 dp. Les calculs ci-dessous
 * visent le seuil le plus strict (48) pour satisfaire les deux plateformes.
 */

export const MIN_TOUCH_TARGET_PT = 44;
export const MIN_TOUCH_TARGET_DP = 48;

/** Renvoie la dimension d'une zone tactile : jamais inférieure à 44. */
export function ensureMinTouchTarget(size: number, minimum: number = MIN_TOUCH_TARGET_PT): number {
  return Math.max(size, minimum);
}

/**
 * Marge tactile (hitSlop) à ajouter autour d'un élément de taille `size`
 * pour atteindre 48 x 48, sans modifier son apparence.
 */
export function touchHitSlop(size: number): { top: number; bottom: number; left: number; right: number } {
  const padding = (ensureMinTouchTarget(size, MIN_TOUCH_TARGET_DP) - size) / 2;
  return { top: padding, bottom: padding, left: padding, right: padding };
}
