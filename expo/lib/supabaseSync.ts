/**
 * Supabase sync layer — user tables only (client-writable), local storage
 * stays the offline cache and is never deleted.
 *
 * Merge policies:
 * - user_fitness_profiles: local profile wins if present (user just edited
 *   it), remote fills the gap on a fresh install.
 * - daily_activity: per-metric max merge — neither side can lose progress.
 * - user_xp: monotonic — XP can only ever go UP (max of local and remote);
 *   `rank` is computed server-side and never written by the client.
 */

import { clampWeeklyGoal } from "@/lib/plan";
import type { ActivityDayStats, FitnessGoal, FitnessLevel, Gender, UserProfile } from "@/types/fitness";
import { logger } from "@/utils/logger";
import { isSecureUrl, sanitizeName, sanitizeText, clampInt } from "@/utils/validation";
import { supabaseRequest, type SupabaseError } from "@/lib/supabase";

/** Field limits mirrored by the database CHECK constraints. */
const LIMITS = {
  name: 60,
  medicalRestrictions: 500,
  phoneNumber: 24,
} as const;

// ---------------------------------------------------------------------------
// user_fitness_profiles
// ---------------------------------------------------------------------------

export interface UserFitnessProfileRow {
  user_id: string;
  age: number | null;
  height_cm: number | null;
  weight_kg: number | null;
  gender: string | null;
  fitness_level: string | null;
  fitness_goal: string | null;
  activity_level: string | null;
  dietary_preference: string | null;
  weekly_goal?: number;
  medical_restrictions: string | null;
  phone_number: string | null;
}

/** Local UserProfile → whitelisted DB row (sanitized, capped, no server fields). */
function fitnessProfileToRow(profile: UserProfile): UserFitnessProfileRow {
  const restrictions =
    typeof profile.medicalRestrictions === "string"
      ? sanitizeText(profile.medicalRestrictions, LIMITS.medicalRestrictions)
      : null;
  return {
    user_id: "",
    age: clampInt(profile.age, 0, 120),
    height_cm: clampInt(profile.height, 0, 300),
    weight_kg: clampInt(profile.weight, 0, 500),
    gender: profile.gender ?? null,
    fitness_level: profile.fitnessLevel ?? null,
    fitness_goal: profile.fitnessGoal ?? null,
    activity_level: profile.activityLevel ?? null,
    dietary_preference: profile.dietaryPreference ?? null,
    // null = inchangé côté serveur, '' = effacement (voir le trigger de chiffrement).
    medical_restrictions: restrictions,
    phone_number: profile.phoneNumber
      ? sanitizeText(profile.phoneNumber, LIMITS.phoneNumber)
      : null,
  };
}

/** DB row → local UserProfile shape (missing fields stay undefined). */
export function rowToUserProfile(row: UserFitnessProfileRow): Partial<UserProfile> {
  const out: Partial<UserProfile> = {};
  if (typeof row.age === "number") out.age = row.age;
  if (typeof row.height_cm === "number") out.height = row.height_cm;
  if (typeof row.weight_kg === "number") out.weight = row.weight_kg;
  if (row.gender) out.gender = row.gender as Gender;
  if (row.fitness_level) out.fitnessLevel = row.fitness_level as FitnessLevel;
  if (row.fitness_goal) out.fitnessGoal = row.fitness_goal as FitnessGoal;
  if (row.activity_level) out.activityLevel = row.activity_level as UserProfile["activityLevel"];
  if (row.dietary_preference)
    out.dietaryPreference = row.dietary_preference as UserProfile["dietaryPreference"];
  if (row.medical_restrictions) out.medicalRestrictions = row.medical_restrictions;
  if (typeof row.weekly_goal === "number") out.weeklyGoal = clampWeeklyGoal(row.weekly_goal);
  if (row.phone_number) out.phoneNumber = row.phone_number;
  return out;
}

export async function pullFitnessProfile(
  userId: string
): Promise<{ data: UserFitnessProfileRow | null; error: SupabaseError | null }> {
  const { data, error } = await supabaseRequest<UserFitnessProfileRow[]>(
    "user_fitness_profiles",
    { query: `select=*&user_id=eq.${encodeURIComponent(userId)}&limit=1` }
  );
  const row = data?.[0] ?? null;
  if (error || !row) return { data: row, error };

  // medical_restrictions is stored encrypted: the server decrypts it for the connected user only.
  const { data: restrictions, error: decryptError } = await supabaseRequest<string | null>(
    "rpc/get_my_medical_restrictions",
    { method: "POST", body: {} }
  );
  if (decryptError) {
    logger.error("[Sync] get_my_medical_restrictions failed", {
      status: decryptError.status,
      code: decryptError.code,
    });
    return { data: null, error: decryptError };
  }
  return {
    data: { ...row, medical_restrictions: typeof restrictions === "string" ? restrictions : null },
    error: null,
  };
}

export async function pushFitnessProfile(
  userId: string,
  profile: UserProfile
): Promise<SupabaseError | null> {
  const row = fitnessProfileToRow(profile);
  row.user_id = userId; // MUST equal the connected user's id (RLS).
  // Colonne omise quand aucun objectif n'a été choisi : le serveur garde sa valeur.
  if (profile.weeklyGoal !== undefined) row.weekly_goal = clampWeeklyGoal(profile.weeklyGoal);
  const { error } = await supabaseRequest("user_fitness_profiles", {
    method: "POST",
    query: "on_conflict=user_id",
    prefer: "resolution=merge-duplicates,return=minimal",
    body: row,
  });
  if (error) {
    logger.error("[Sync] pushFitnessProfile failed", { status: error.status, code: error.code });
  }
  return error;
}

// ---------------------------------------------------------------------------
// daily_activity
// ---------------------------------------------------------------------------

export interface DailyActivityRow {
  user_id: string;
  activity_date: string;
  exercise_minutes: number;
  exercises_completed: number;
  calories_from_exercises: number;
}

export async function pullDailyActivity(
  userId: string,
  days = 35
): Promise<{ data: DailyActivityRow[] | null; error: SupabaseError | null }> {
  const since = new Date();
  since.setDate(since.getDate() - days);
  const sinceKey = since.toISOString().slice(0, 10);
  return supabaseRequest<DailyActivityRow[]>("daily_activity", {
    query:
      `select=*&user_id=eq.${encodeURIComponent(userId)}` +
      `&activity_date=gte.${sinceKey}&order=activity_date.desc&limit=${days}`,
  });
}

export async function pushDailyActivity(
  userId: string,
  day: ActivityDayStats
): Promise<SupabaseError | null> {
  const { error } = await supabaseRequest("daily_activity", {
    method: "POST",
    query: "on_conflict=user_id,activity_date",
    prefer: "resolution=merge-duplicates,return=minimal",
    body: {
      user_id: userId,
      activity_date: day.dateKey,
      exercise_minutes: clampInt(day.exerciseMinutes, 0, 1440),
      exercises_completed: clampInt(day.exercisesCompleted, 0, 500),
      calories_from_exercises: clampInt(day.caloriesFromExercises, 0, 20000),
    },
  });
  if (error) {
    logger.error("[Sync] pushDailyActivity failed", { status: error.status, code: error.code });
  }
  return error;
}

// ---------------------------------------------------------------------------
// user_xp — monotonic, rank is computed server-side
// ---------------------------------------------------------------------------

export interface UserXpRow {
  user_id: string;
  xp: number;
  rank: string | null;
}

export async function pullUserXp(
  userId: string
): Promise<{ data: UserXpRow | null; error: SupabaseError | null }> {
  const { data, error } = await supabaseRequest<UserXpRow[]>("user_xp", {
    query: `select=*&user_id=eq.${encodeURIComponent(userId)}&limit=1`,
  });
  return { data: data?.[0] ?? null, error };
}

/**
 * Push the local XP. The server (rpc sync_xp) is the only writer of user_xp: it never
 * lowers XP and grants at most 1000 XP per UTC day, whatever value is sent.
 */
export async function pushUserXp(xp: number): Promise<SupabaseError | null> {
  const { error } = await supabaseRequest("rpc/sync_xp", {
    method: "POST",
    body: { p_xp: clampInt(xp, 0, 1_000_000) },
  });
  if (error) {
    logger.error("[Sync] pushUserXp failed", { status: error.status, code: error.code });
  }
  return error;
}

// ---------------------------------------------------------------------------
// exercise_favorites — per user, keyed by the local exercise id (RLS: own rows)
// ---------------------------------------------------------------------------

/** Keys of the connected user's favorite exercises, oldest first. */
export async function pullFavoriteKeys(
  userId: string
): Promise<{ data: string[] | null; error: SupabaseError | null }> {
  const { data, error } = await supabaseRequest<{ exercise_key: string }[]>("exercise_favorites", {
    query:
      `select=exercise_key&user_id=eq.${encodeURIComponent(userId)}` +
      `&order=created_at.asc&limit=500`,
  });
  if (error) return { data: null, error };
  return { data: (data ?? []).map((row) => row.exercise_key), error: null };
}

/** Idempotent: adding an existing favorite is a no-op on the server. */
export async function addFavoriteKey(userId: string, exerciseKey: string): Promise<SupabaseError | null> {
  const { error } = await supabaseRequest("exercise_favorites", {
    method: "POST",
    query: "on_conflict=user_id,exercise_key",
    prefer: "resolution=ignore-duplicates,return=minimal",
    body: { user_id: userId, exercise_key: exerciseKey },
  });
  if (error) {
    logger.error("[Sync] addFavoriteKey failed", { status: error.status, code: error.code });
  }
  return error;
}

export async function removeFavoriteKey(userId: string, exerciseKey: string): Promise<SupabaseError | null> {
  const { error } = await supabaseRequest("exercise_favorites", {
    method: "DELETE",
    query:
      `user_id=eq.${encodeURIComponent(userId)}` +
      `&exercise_key=eq.${encodeURIComponent(exerciseKey)}`,
    prefer: "return=minimal",
  });
  if (error) {
    logger.error("[Sync] removeFavoriteKey failed", { status: error.status, code: error.code });
  }
  return error;
}

// ---------------------------------------------------------------------------
// get_my_streak — computed server-side (consecutive active days)
// ---------------------------------------------------------------------------

/**
 * Consecutive active days ending today (or yesterday when today is not active yet).
 * `dateKey` is the client's local calendar day (YYYY-MM-DD) so the streak matches the user's day.
 */
export async function pullStreak(
  dateKey: string
): Promise<{ data: number | null; error: SupabaseError | null }> {
  const { data, error } = await supabaseRequest<number | null>("rpc/get_my_streak", {
    method: "POST",
    body: { p_today: dateKey },
  });
  if (error) return { data: null, error };
  return { data: typeof data === "number" ? data : 0, error: null };
}

// ---------------------------------------------------------------------------
// exercise_sessions — historique des séances (lecture et ajout, RLS : ses lignes)
// ---------------------------------------------------------------------------

/** Dates des séances d'un exercice, de la plus récente à la plus ancienne. */
export async function pullExerciseHistory(
  userId: string,
  exerciseKey: string,
  limit: number
): Promise<{ data: string[] | null; error: SupabaseError | null }> {
  const { data, error } = await supabaseRequest<{ completed_at: string }[]>("exercise_sessions", {
    query:
      `select=completed_at&user_id=eq.${encodeURIComponent(userId)}` +
      `&exercise_key=eq.${encodeURIComponent(exerciseKey)}` +
      `&order=completed_at.desc&limit=${clampInt(limit, 1, 200)}`,
  });
  if (error) return { data: null, error };
  return { data: (data ?? []).map((row) => row.completed_at), error: null };
}

/** user_id et completed_at sont fixés par le serveur. */
export async function pushExerciseSession(
  exerciseKey: string,
  durationMinutes: number,
  calories: number
): Promise<SupabaseError | null> {
  const { error } = await supabaseRequest("exercise_sessions", {
    method: "POST",
    prefer: "return=minimal",
    body: {
      exercise_key: exerciseKey,
      duration_minutes: clampInt(durationMinutes, 1, 180),
      calories: clampInt(calories, 0, 2000),
    },
  });
  if (error) {
    logger.error("[Sync] pushExerciseSession failed", { status: error.status, code: error.code });
  }
  return error;
}
