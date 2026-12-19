/** Durées et réglages partagés par toutes les animations de l'application (en millisecondes). */
export const MOTION = {
  fast: 150,
  base: 250,
  slow: 400,
  count: 600,
  celebrate: 1200,
} as const;

/** Ressort par défaut des animations de retour (rebond léger, sans oscillation excessive). */
export const SPRING = { tension: 160, friction: 11 } as const;

export const CONFETTI_COLORS = ['#4ECDC4', '#FFD166', '#EF476F', '#06D6A0', '#118AB2', '#FFFFFF'] as const;

export interface ConfettiPiece {
  angle: number;
  distance: number;
  spin: number;
  color: string;
}

/**
 * Trajectoires des confettis : déterministes (pas de hasard), réparties sur 360°.
 * Une même combinaison d'entrée donne toujours le même rendu.
 */
export function confettiPieces(count = 18): ConfettiPiece[] {
  return Array.from({ length: count }, (_, i) => ({
    angle: (i / count) * Math.PI * 2 + (i % 2 === 0 ? -0.15 : 0.15),
    distance: 90 + (i % 3) * 25,
    spin: (i % 2 === 0 ? 1 : -1) * (180 + (i % 4) * 90),
    color: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
  }));
}

/**
 * Vrai si le rang est passé à un rang supérieur. `order` va du plus bas au plus haut.
 * Un rang inconnu ou une première visite (`previous` absent) ne déclenchent rien.
 */
export function rankIncreased(previous: string | null, next: string, order: readonly string[]): boolean {
  if (!previous) return false;
  const from = order.indexOf(previous);
  const to = order.indexOf(next);
  return from !== -1 && to !== -1 && to > from;
}

/** Fraction bornée entre 0 et 1 (barres de progression, anneaux). */
export function clampProgress(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.min(Math.max(value, 0), 1);
}

/**
 * Identifiant de la semaine ISO (ex. "2026-W51") d'une date, en temps local.
 * Sert à savoir si une première séance a déjà été célébrée cette semaine.
 */
export function isoWeekId(date: Date): string {
  const target = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
  const dayNumber = (target.getUTCDay() + 6) % 7;
  target.setUTCDate(target.getUTCDate() - dayNumber + 3);
  const firstThursday = new Date(Date.UTC(target.getUTCFullYear(), 0, 4));
  const week = 1 + Math.round(((target.getTime() - firstThursday.getTime()) / 86400000 - 3 + ((firstThursday.getUTCDay() + 6) % 7)) / 7);
  return `${target.getUTCFullYear()}-W${String(week).padStart(2, '0')}`;
}
