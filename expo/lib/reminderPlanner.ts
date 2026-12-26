/** Nombre de rappels planifiés d'avance (iOS en accepte 64 au maximum). */
export const REMINDER_HORIZON_DAYS = 14;

export type ReminderKind = 'start' | 'resume' | 'streak';

export interface PlannedReminder {
  date: Date;
  kind: ReminderKind;
  /** Longueur de la série à citer dans le message (0 hors rappel de série). */
  days: number;
}

export interface ReminderInput {
  now: Date;
  hour: number;
  minute: number;
  trainedToday: boolean;
  streakDays: number;
}

/**
 * Un rappel par jour à l'heure choisie. Le message suit la série :
 * « streak » tant qu'elle peut encore être prolongée ce jour-là, « resume » après une coupure,
 * « start » si aucune série n'a commencé. Le plan est recalculé à chaque ouverture et séance.
 */
export function planReminders({ now, hour, minute, trainedToday, streakDays }: ReminderInput): PlannedReminder[] {
  const streak = Math.max(0, Math.floor(streakDays), trainedToday ? 1 : 0);
  const planned: PlannedReminder[] = [];

  for (let offset = 0; offset < REMINDER_HORIZON_DAYS; offset++) {
    // Construction calendaire : l'heure reste juste lors des changements d'heure.
    const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() + offset, hour, minute, 0, 0);
    if (date.getTime() <= now.getTime()) continue;
    if (offset === 0 && trainedToday) continue;

    // Le jour de repos hebdomadaire prolonge d'un jour la période où la série reste sauvable.
    const alive = streak > 0 && offset <= (trainedToday ? 2 : 1);
    const kind: ReminderKind = alive ? 'streak' : streak > 0 ? 'resume' : 'start';
    planned.push({ date, kind, days: alive ? streak : 0 });
  }

  return planned;
}

/**
 * Android livre un rappel avec un retard (jusqu'à une heure, davantage en économie d'énergie).
 * Au-delà de ce délai, un rappel non livré est considéré comme perdu.
 */
export const LATE_DELIVERY_WINDOW_MS = 2 * 60 * 60 * 1000;

const pad = (value: number): string => String(value).padStart(2, '0');

/** Identifiant stable d'un rappel : le même jour à la même heure donne toujours la même valeur. */
export function reminderId(date: Date): string {
  const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  return `reminder-${day}-${pad(date.getHours())}${pad(date.getMinutes())}`;
}

/**
 * Rappel dont l'heure est passée mais que le système peut encore livrer : il ne doit pas être annulé
 * quand l'utilisateur ouvre l'app. Null si l'heure n'est pas passée, si le délai est dépassé ou si la
 * séance du jour est déjà faite.
 */
export function lateReminderId({
  now,
  hour,
  minute,
  trainedToday,
}: Pick<ReminderInput, 'now' | 'hour' | 'minute' | 'trainedToday'>): string | null {
  if (trainedToday) return null;
  for (const offset of [0, -1]) {
    const due = new Date(now.getFullYear(), now.getMonth(), now.getDate() + offset, hour, minute, 0, 0);
    const late = now.getTime() - due.getTime();
    if (late >= 0 && late <= LATE_DELIVERY_WINDOW_MS) return reminderId(due);
  }
  return null;
}
