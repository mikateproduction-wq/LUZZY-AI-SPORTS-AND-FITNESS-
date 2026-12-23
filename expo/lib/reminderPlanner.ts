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
