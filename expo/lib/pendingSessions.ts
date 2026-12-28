/** Séance terminée, gardée sur l'appareil jusqu'à ce que Supabase l'ait enregistrée. */
export interface PendingSession {
  id: string;
  userId: string;
  exerciseKey: string;
  /** XP attendue, affichée tout de suite puis remplacée par la valeur du serveur. */
  xp: number;
  /** Heure de fin selon l'horloge de l'appareil, en millisecondes. */
  completedAt: number;
}

/** Au-delà, le serveur refuse la séance (même limite que complete_exercise). */
export const PENDING_MAX_AGE_MS = 3 * 24 * 60 * 60 * 1000;

function isPendingSession(value: unknown): value is PendingSession {
  if (typeof value !== 'object' || value === null) return false;
  const v = value as Record<string, unknown>;
  return (
    typeof v.id === 'string' &&
    typeof v.userId === 'string' &&
    typeof v.exerciseKey === 'string' &&
    typeof v.xp === 'number' &&
    Number.isFinite(v.xp) &&
    typeof v.completedAt === 'number' &&
    Number.isFinite(v.completedAt)
  );
}

/** Lit la file stockée ; une entrée abîmée ou trop ancienne est écartée. */
export function parsePending(raw: string | null, now: number): PendingSession[] {
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isPendingSession).filter((s) => now - s.completedAt <= PENDING_MAX_AGE_MS);
  } catch {
    return [];
  }
}

/** Délai écoulé depuis la fin de la séance : seule information de temps envoyée au serveur. */
export function secondsSince(completedAt: number, now: number): number {
  return Math.max(0, Math.floor((now - completedAt) / 1000));
}

/** XP à afficher : valeur du serveur, plus les séances de ce compte pas encore envoyées. */
export function displayedXp(serverXp: number, pending: readonly PendingSession[], userId: string): number {
  return pending.reduce((sum, s) => (s.userId === userId ? sum + Math.max(0, s.xp) : sum), serverXp);
}
