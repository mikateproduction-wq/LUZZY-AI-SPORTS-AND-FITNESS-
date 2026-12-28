import type { ActivityDayStats } from '@/types/fitness';

const MONTH_BUCKETS = 6;

/** Jour de la semaine d'une clé AAAA-MM-JJ, lundi = 0. Calculé en UTC, comme la clé elle-même. */
export function weekdayIndex(dateKey: string): number {
  return (new Date(`${dateKey}T00:00:00Z`).getUTCDay() + 6) % 7;
}

function shortDate(dateKey: string): string {
  return `${Number(dateKey.slice(8, 10))}/${Number(dateKey.slice(5, 7))}`;
}

/** Minutes des 7 derniers jours : chaque barre porte le nom de son vrai jour. */
export function weekChart(
  days: readonly ActivityDayStats[],
  weekdayLabels: readonly string[]
): { labels: string[]; values: number[] } {
  const items = days.slice(-7);
  return {
    labels: items.map((d) => weekdayLabels[weekdayIndex(d.dateKey)] ?? ''),
    values: items.map((d) => d.exerciseMinutes),
  };
}

/** Minutes du mois, regroupées en 6 périodes égales ; l'étiquette est le premier jour de la période. */
export function monthChart(days: readonly ActivityDayStats[]): { labels: string[]; values: number[] } {
  const size = Math.max(1, Math.ceil(days.length / MONTH_BUCKETS));
  const labels: string[] = [];
  const values: number[] = [];
  for (let i = 0; i < days.length; i += size) {
    const bucket = days.slice(i, i + size);
    labels.push(shortDate(bucket[0].dateKey));
    values.push(bucket.reduce((sum, d) => sum + d.exerciseMinutes, 0));
  }
  return { labels, values };
}

/** #RRGGBB en rgba(), pour que le graphique suive la couleur du thème choisi. */
export function hexToRgba(hex: string, opacity: number): string {
  const value = /^#([0-9a-f]{6})$/i.exec(hex)?.[1];
  if (!value) return hex;
  const channel = (start: number): number => parseInt(value.slice(start, start + 2), 16);
  return `rgba(${channel(0)}, ${channel(2)}, ${channel(4)}, ${opacity})`;
}
