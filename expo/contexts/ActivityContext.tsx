import createContextHook from '@nkzw/create-context-hook';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { ActivityDayStats, ActivityState } from '@/types/fitness';
import { logger } from '@/utils/logger';
import { secureStorage } from '@/utils/secureStorage';
import { useAuth } from '@/contexts/AuthContext';
import { getAuthUserId } from '@/lib/supabase';
import { pullDailyActivity, pullStreak, pushDailyActivity } from '@/lib/supabaseSync';

const ACTIVITY_STORAGE_KEY = '@fitness_activity_v1';
const MAX_DAYS_STORED = 35;
const MAX_DAILY_EXERCISE_MINUTES = 360;
const MAX_DAILY_EXERCISES = 30;
const MAX_DAILY_EXERCISE_CALORIES = 4000;
const MAX_SESSION_MINUTES = 180;
const MAX_SESSION_CALORIES = 2000;

function toDateKey(date: Date) {
  return date.toISOString().slice(0, 10);
}

function makeEmptyDay(dateKey: string): ActivityDayStats {
  return {
    dateKey,
    exerciseMinutes: 0,
    exercisesCompleted: 0,
    caloriesFromExercises: 0,
    totalCalories: 0,
  };
}

function recomputeDayTotals(day: ActivityDayStats): ActivityDayStats {
  const exerciseMinutes = Math.min(MAX_DAILY_EXERCISE_MINUTES, clampInt(day.exerciseMinutes));
  const exercisesCompleted = Math.min(MAX_DAILY_EXERCISES, clampInt(day.exercisesCompleted));
  const caloriesFromExercises = Math.min(MAX_DAILY_EXERCISE_CALORIES, clampInt(day.caloriesFromExercises));
  const totalCalories = caloriesFromExercises;

  return {
    dateKey: /^\d{4}-\d{2}-\d{2}$/.test(day.dateKey) ? day.dateKey : toDateKey(new Date()),
    exerciseMinutes,
    exercisesCompleted,
    caloriesFromExercises,
    totalCalories,
  };
}

function ensureRollingDays(map: Record<string, ActivityDayStats>, days: number) {
  const out: Record<string, ActivityDayStats> = {};
  const allowedKeys = new Set<string>();
  const now = new Date();

  for (let i = 0; i < days; i += 1) {
    const d = new Date(now);
    d.setDate(now.getDate() - i);
    allowedKeys.add(toDateKey(d));
  }

  for (const key of allowedKeys) {
    const day = map[key];
    out[key] = day ? recomputeDayTotals({ ...day, dateKey: key }) : makeEmptyDay(key);
  }

  return out;
}

function clampInt(value: number) {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.floor(value));
}

type StoredActivity = {
  /** Compte propriétaire : l'activité d'un compte n'est jamais montrée à un autre. */
  userId?: string;
  byDate: Record<string, ActivityDayStats>;
  lastSavedAt: string;
};

export const [ActivityProvider, useActivity] = createContextHook(() => {
  const { user } = useAuth();
  const userId = user?.id ?? null;
  const userIdRef = useRef<string | null>(userId);
  const [byDate, setByDate] = useState<Record<string, ActivityDayStats>>(() => {
    const todayKey = toDateKey(new Date());
    return { [todayKey]: makeEmptyDay(todayKey) };
  });

  const [isLoading, setIsLoading] = useState<boolean>(true);
  // Série de jours consécutifs actifs, calculée côté serveur (get_my_streak). 0 hors connexion.
  const [streak, setStreak] = useState<number>(0);
  const persist = useCallback(async (nextByDate: Record<string, ActivityDayStats>) => {
    try {
      const payload: StoredActivity = {
        userId: userIdRef.current ?? undefined,
        byDate: nextByDate,
        lastSavedAt: new Date().toISOString(),
      };
      await secureStorage.setItem(ACTIVITY_STORAGE_KEY, JSON.stringify(payload));
      logger.log('[Activity] persisted', { keys: Object.keys(nextByDate).length });
    } catch (error) {
      logger.error('[Activity] persist error', error);
    }
  }, []);

  const mergeFromCloud = useCallback(
    async (accountId: string, localByDate: Record<string, ActivityDayStats>) => {
      try {
        const { data, error } = await pullDailyActivity(accountId, MAX_DAYS_STORED);
        if (error || !data?.length || userIdRef.current !== accountId) return;

        // Per-metric max merge — neither side can lose progress.
        let changed = false;
        const merged: Record<string, ActivityDayStats> = { ...localByDate };
        for (const row of data) {
          const day = merged[row.activity_date] ?? makeEmptyDay(row.activity_date);
          const next: ActivityDayStats = {
            dateKey: row.activity_date,
            exerciseMinutes: Math.max(day.exerciseMinutes, clampInt(row.exercise_minutes)),
            exercisesCompleted: Math.max(day.exercisesCompleted, clampInt(row.exercises_completed)),
            caloriesFromExercises: Math.max(
              day.caloriesFromExercises,
              clampInt(row.calories_from_exercises)
            ),
            totalCalories: 0,
          };
          next.totalCalories = next.caloriesFromExercises;
          if (
            next.exerciseMinutes !== day.exerciseMinutes ||
            next.exercisesCompleted !== day.exercisesCompleted ||
            next.caloriesFromExercises !== day.caloriesFromExercises
          ) {
            merged[row.activity_date] = next;
            changed = true;
          }
        }

        if (changed) {
          setByDate(merged);
          void persist(merged);
        }
      } catch (error) {
        logger.error('[Activity] cloud merge error', error);
      }
    },
    [persist]
  );

  /** Activité gardée sur l'appareil, puis complétée par Supabase, y compris après une réinstallation. */
  const load = useCallback(async (accountId: string) => {
    let stored: Record<string, ActivityDayStats> = {};
    try {
      // secureStorage.getItem migre automatiquement les anciens formats en
      // clair vers le stockage sécurisé puis détruit les copies plain-text.
      const raw = await secureStorage.getItem(ACTIVITY_STORAGE_KEY);
      const parsed = raw ? (JSON.parse(raw) as StoredActivity) : null;
      const sameAccount = !parsed?.userId || parsed.userId === accountId;
      if (parsed?.byDate && typeof parsed.byDate === 'object' && sameAccount) stored = parsed.byDate;
    } catch (error) {
      logger.error('[Activity] load error', error);
      try { await secureStorage.removeItem(ACTIVITY_STORAGE_KEY); } catch { /* ignore */ }
    }
    if (userIdRef.current !== accountId) return;
    const ensured = ensureRollingDays(stored, MAX_DAYS_STORED);
    setByDate(ensured);
    await mergeFromCloud(accountId, ensured);
  }, [mergeFromCloud]);

  const ensureToday = useCallback(
    (input: Record<string, ActivityDayStats>) => {
      const key = toDateKey(new Date());
      if (input[key]) return input;
      return { ...input, [key]: makeEmptyDay(key) };
    },
    []
  );

  const refreshStreak = useCallback(async () => {
    try {
      const userId = await getAuthUserId();
      if (!userId) return;
      const { data, error } = await pullStreak(toDateKey(new Date()));
      if (error || data === null) return;
      setStreak(data);
    } catch (error) {
      logger.error('[Activity] streak error', error);
    }
  }, []);

  const updateDay = useCallback(
    (dateKey: string, updater: (prev: ActivityDayStats) => ActivityDayStats) => {
      setByDate((prev) => {
        const ensured = ensureToday(prev);
        const base = ensured[dateKey] ?? makeEmptyDay(dateKey);
        const nextDay = recomputeDayTotals(updater(base));
        const nextByDate = { ...ensured, [dateKey]: nextDay };
        void persist(nextByDate);
        // Mirror the day up to Supabase (fire-and-forget, offline-safe).
        void (async () => {
          const userId = await getAuthUserId();
          if (!userId) return;
          const error = await pushDailyActivity(userId, nextDay);
          // La série ne se recalcule qu'une fois la journée réellement enregistrée côté serveur.
          if (!error) void refreshStreak();
        })();
        return nextByDate;
      });
    },
    [ensureToday, persist, refreshStreak]
  );

  useEffect(() => {
    userIdRef.current = userId;
    if (!userId) {
      setByDate(ensureToday({}));
      setStreak(0);
      return;
    }
    void load(userId).finally(() => setIsLoading(false));
    void refreshStreak();
  }, [ensureToday, load, refreshStreak, userId]);

  const addExerciseSession = useCallback(
    (minutes: number, calories: number) => {
      const key = toDateKey(new Date());
      updateDay(key, (day) => ({
        ...day,
        exerciseMinutes: clampInt(day.exerciseMinutes + Math.min(clampInt(minutes), MAX_SESSION_MINUTES)),
        exercisesCompleted: clampInt(day.exercisesCompleted + 1),
        caloriesFromExercises: clampInt(day.caloriesFromExercises + Math.min(clampInt(calories), MAX_SESSION_CALORIES)),
      }));
    },
    [updateDay]
  );

  const addExerciseMinutes = useCallback(
    (minutes: number) => {
      const key = toDateKey(new Date());
      updateDay(key, (day) => ({
        ...day,
        exerciseMinutes: clampInt(day.exerciseMinutes + Math.min(clampInt(minutes), MAX_SESSION_MINUTES)),
      }));
    },
    [updateDay]
  );


  const refresh = useCallback(async () => {
    if (userId) await load(userId);
  }, [load, userId]);

  const resetToday = useCallback(() => {
    const key = toDateKey(new Date());
    updateDay(key, () => makeEmptyDay(key));
  }, [updateDay]);

  const clearAllActivity = useCallback(async () => {
    const todayKey = toDateKey(new Date());
    const empty = { [todayKey]: makeEmptyDay(todayKey) };
    setByDate(empty);
    setStreak(0);
    try {
      await secureStorage.removeItem(ACTIVITY_STORAGE_KEY);
    } catch (error) {
      logger.error('[Activity] clear all error', error);
    }
  }, []);

  const rollingWeek = useMemo(() => {
    const out: ActivityDayStats[] = [];
    const now = new Date();
    for (let i = 6; i >= 0; i -= 1) {
      const d = new Date(now);
      d.setDate(now.getDate() - i);
      const key = toDateKey(d);
      out.push(recomputeDayTotals(byDate[key] ?? makeEmptyDay(key)));
    }
    return out;
  }, [byDate]);

  const rollingMonth = useMemo(() => {
    const out: ActivityDayStats[] = [];
    const now = new Date();
    for (let i = 29; i >= 0; i -= 1) {
      const d = new Date(now);
      d.setDate(now.getDate() - i);
      const key = toDateKey(d);
      out.push(recomputeDayTotals(byDate[key] ?? makeEmptyDay(key)));
    }
    return out;
  }, [byDate]);

  const today = useMemo(() => {
    const key = toDateKey(new Date());
    return recomputeDayTotals(byDate[key] ?? makeEmptyDay(key));
  }, [byDate]);

  const state: ActivityState = useMemo(
    () => ({
      today,
      week: rollingWeek,
      month: rollingMonth,
    }),
    [rollingMonth, rollingWeek, today]
  );

  return useMemo(() => ({
    ...state,
    streak,
    isLoading,
    addExerciseSession,
    addExerciseMinutes,
    resetToday,
    refresh,
    clearAllActivity,
  }), [state, streak, isLoading, addExerciseSession, addExerciseMinutes, refresh, resetToday, clearAllActivity]);
});
