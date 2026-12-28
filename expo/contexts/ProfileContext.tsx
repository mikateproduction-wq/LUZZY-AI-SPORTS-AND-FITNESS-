import createContextHook from '@nkzw/create-context-hook';
import * as Crypto from 'expo-crypto';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AppState } from 'react-native';

import { UserProfile, Rank, RankInfo } from '@/types/fitness';
import { clearStoredSteps } from '@/lib/stepService';
import { logger } from '@/utils/logger';
import { secureStorage } from '@/utils/secureStorage';
import { useAuth } from '@/contexts/AuthContext';
import { getAuthUserId } from '@/lib/supabase';
import { rankIncreased } from '@/lib/motion';
import { displayedXp, parsePending, secondsSince, type PendingSession } from '@/lib/pendingSessions';
import { completeExercise, pullUserXp, pullFitnessProfile, pushFitnessProfile, rowToUserProfile } from '@/lib/supabaseSync';

const PROFILE_STORAGE_KEY = '@fitness_profile';
const XP_STORAGE_KEY = '@fitness_xp';
const PENDING_STORAGE_KEY = '@fitness_pending_sessions';
/** Même plafond que la contrainte de user_xp. */
const MAX_STORED_XP = 1_000_000;
const MAX_XP_GAIN_PER_SESSION = 250;

const RANK_THRESHOLDS: { rank: Rank; minXp: number }[] = [
  { rank: 'bronze', minXp: 0 },
  { rank: 'silver', minXp: 1000 },
  { rank: 'gold', minXp: 2000 },
  { rank: 'diamond', minXp: 3000 },
];

const RANK_ORDER: readonly Rank[] = RANK_THRESHOLDS.map((entry) => entry.rank);

function sanitizeXp(value: unknown): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) return 0;
  return Math.min(Math.max(0, Math.round(value)), MAX_STORED_XP);
}

function getRankInfo(xp: number): RankInfo {
  let currentRankIndex = 0;
  for (let i = RANK_THRESHOLDS.length - 1; i >= 0; i--) {
    if (xp >= RANK_THRESHOLDS[i].minXp) {
      currentRankIndex = i;
      break;
    }
  }

  const current = RANK_THRESHOLDS[currentRankIndex];
  const next = RANK_THRESHOLDS[currentRankIndex + 1];

  if (!next) {
    return {
      rank: current.rank,
      minXp: current.minXp,
      maxXp: current.minXp,
      progress: 1,
      xpToNext: 0,
    };
  }

  const rangeXp = next.minXp - current.minXp;
  const progressXp = xp - current.minXp;

  return {
    rank: current.rank,
    minXp: current.minXp,
    maxXp: next.minXp,
    progress: Math.min(progressXp / rangeXp, 1),
    xpToNext: next.minXp - xp,
  };
}

export const [ProfileProvider, useProfile] = createContextHook(() => {
  const { user } = useAuth();
  const userId = user?.id ?? null;
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [xp, setXp] = useState<number>(0);
  // Miroir synchrone de l'XP : permet de comparer l'ancien rang sans effet de bord dans un setState.
  const xpRef = useRef<number>(0);
  // Rang nouvellement atteint après une séance terminée (null = aucune annonce en cours).
  const [rankUp, setRankUp] = useState<Rank | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const localReady = useRef<Promise<void>>(Promise.resolve());
  // Une seule synchronisation à la fois : la file n'est jamais lue et réécrite en parallèle.
  const syncQueue = useRef<Promise<unknown>>(Promise.resolve());

  useEffect(() => {
    // secureStorage.getItem migre automatiquement les anciens formats en clair vers le stockage sécurisé
    // puis détruit les copies plain-text.
    localReady.current = (async () => {
      await loadProfile();
      await loadXp();
    })();
  }, []);

  // Relancé à chaque connexion : l'XP et le profil d'un compte arrivent sans redémarrer l'app.
  useEffect(() => {
    if (!userId) return;
    void localReady.current.then(syncFromCloud).then(syncSessions);
    // Les séances faites hors connexion partent au retour dans l'app.
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') void syncSessions();
    });
    return () => subscription.remove();
  }, [userId]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadProfile = async () => {
    try {
      const savedProfile = await secureStorage.getItem(PROFILE_STORAGE_KEY);
      if (savedProfile) {
        const parsed = JSON.parse(savedProfile);
        setProfile(parsed);
      }
    } catch (error) {
      logger.error('[Profile] loading error', error);
    } finally {
      setIsLoading(false);
    }
  };

  const applyXp = useCallback((next: number) => {
    xpRef.current = next;
    setXp(next);
  }, []);

  const persistXp = useCallback(async (newXp: number) => {
    try {
      await secureStorage.setItem(XP_STORAGE_KEY, JSON.stringify(sanitizeXp(newXp)));
    } catch (error) {
      logger.error('[Profile] XP save error', error);
    }
  }, []);

  const loadXp = async () => {
    try {
      const savedXp = await secureStorage.getItem(XP_STORAGE_KEY);
      if (savedXp) {
        const parsed = JSON.parse(savedXp) as unknown;
        const sanitized = sanitizeXp(parsed);
        if (sanitized > 0 || parsed === 0) {
          applyXp(sanitized);
          if (sanitized !== parsed) {
            void persistXp(sanitized);
          }
        } else if (parsed !== 0) {
          await secureStorage.removeItem(XP_STORAGE_KEY);
        }
      }
    } catch (error) {
      logger.error('[Profile] XP loading error', error);
    }
  };

  /**
   * Appelée uniquement à la fin d'une séance : si le gain fait monter le rang, l'annonce est déclenchée
   * depuis n'importe quel écran. Une synchronisation cloud ne déclenche jamais d'annonce.
   */
  const addXp = useCallback((amount: number) => {
    if (amount <= 0 || !Number.isFinite(amount)) return;
    const safeAmount = Math.min(Math.round(amount), MAX_XP_GAIN_PER_SESSION);
    const previous = xpRef.current;
    const next = sanitizeXp(previous + safeAmount);
    if (next === previous) return;

    applyXp(next);
    void persistXp(next);

    const nextRank = getRankInfo(next).rank;
    if (rankIncreased(getRankInfo(previous).rank, nextRank, RANK_ORDER)) {
      setRankUp(nextRank);
    }
  }, [applyXp, persistXp]);

  const readPending = async (): Promise<PendingSession[]> =>
    parsePending(await secureStorage.getItem(PENDING_STORAGE_KEY), Date.now());

  const enqueueSync = <T,>(task: () => Promise<T>): Promise<T | null> => {
    const run = syncQueue.current.then(task).catch((error: unknown) => {
      logger.error('[Profile] session sync error', error);
      return null;
    });
    syncQueue.current = run;
    return run;
  };

  /**
   * Envoie les séances en attente, puis affiche l'XP du serveur. Une séance reste dans la file tant que
   * le serveur n'a pas répondu ; son identifiant évite de la compter deux fois.
   */
  const syncSessions = (): Promise<Map<string, number> | null> =>
    enqueueSync(async () => {
      const gains = new Map<string, number>();
      const currentUserId = await getAuthUserId();
      if (!currentUserId) return gains;

      let pending = await readPending();
      let serverXp: number | null = null;
      for (const session of pending.filter((s) => s.userId === currentUserId)) {
        const { data, error } = await completeExercise(
          session.id,
          session.exerciseKey,
          secondsSince(session.completedAt, Date.now())
        );
        if (error || !data) break;
        if (data.status !== 'ok') logger.warn('[Profile] session not credited', { status: data.status });
        serverXp = data.xp;
        gains.set(session.id, data.gained);
        pending = pending.filter((s) => s.id !== session.id);
        await secureStorage.setItem(PENDING_STORAGE_KEY, JSON.stringify(pending));
      }

      if (serverXp === null) {
        const { data, error } = await pullUserXp(currentUserId);
        if (error) return gains;
        serverXp = data?.xp ?? 0;
      }
      const next = sanitizeXp(displayedXp(serverXp, pending, currentUserId));
      if (next !== xpRef.current) {
        applyXp(next);
        await persistXp(next);
      }
      return gains;
    });

  /** Fin de séance : XP affichée tout de suite, séance gardée sur l'appareil jusqu'à son envoi. */
  const completeSession = async (exerciseKey: string, expectedXp: number, completedAt: number): Promise<string | null> => {
    addXp(expectedXp);
    if (!userId) return null;
    const id = Crypto.randomUUID();
    await enqueueSync(async () => {
      const pending = await readPending();
      pending.push({ id, userId, exerciseKey, xp: expectedXp, completedAt });
      await secureStorage.setItem(PENDING_STORAGE_KEY, JSON.stringify(pending));
    });
    return id;
  };

  const dismissRankUp = useCallback(() => {
    setRankUp(null);
  }, []);

  const rankInfo = useMemo(() => getRankInfo(xp), [xp]);

  /**
   * Profil fitness, cloud → local : le serveur ne remplit que ce qui manque, un profil modifié
   * sur l'appareil l'emporte toujours et est renvoyé.
   */
  const syncFromCloud = async () => {
    try {
      const userId = await getAuthUserId();
      if (!userId) return;

      const remoteProfile = await pullFitnessProfile(userId);
      if (remoteProfile.data) {
        const savedProfile = await secureStorage.getItem(PROFILE_STORAGE_KEY);
        const mapped = rowToUserProfile(remoteProfile.data);
        if (!savedProfile) {
          setProfile(mapped as UserProfile);
        } else if (mapped.weeklyGoal !== undefined) {
          // Objectif choisi sur un autre appareil : repris seulement s'il manque en local.
          const local = JSON.parse(savedProfile) as UserProfile;
          if (local.weeklyGoal === undefined) {
            const merged = { ...local, weeklyGoal: mapped.weeklyGoal };
            setProfile(merged);
            await secureStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(merged));
          }
        }
      }
    } catch (error) {
      logger.error('[Profile] cloud sync error', error);
    }
  };

  const updateProfile = async (newProfile: UserProfile) => {
    try {
      setProfile(newProfile);
      await secureStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(newProfile));
      // Local wins → mirror up to Supabase (fire-and-forget, offline-safe).
      const userId = await getAuthUserId();
      if (userId) void pushFitnessProfile(userId, newProfile);
    } catch (error) {
      logger.error('[Profile] save error', error);
    }
  };

  const clearProfile = async () => {
    try {
      setProfile(null);
      await secureStorage.removeItem(PROFILE_STORAGE_KEY);
    } catch (error) {
      logger.error('[Profile] clear error', error);
    }
  };

  const clearAllLocalData = async () => {
    try {
      setProfile(null);
      applyXp(0);
      setRankUp(null);
      await secureStorage.removeItem(PROFILE_STORAGE_KEY);
      await secureStorage.removeItem(XP_STORAGE_KEY);
      await secureStorage.removeItem(PENDING_STORAGE_KEY);
      await clearStoredSteps();
    } catch (error) {
      logger.error('[Profile] clear all error', error);
    }
  };

  return {
    profile,
    updateProfile,
    clearProfile,
    clearAllLocalData,
    isLoading,
    hasProfile: profile !== null,
    xp,
    completeSession,
    syncSessions,
    rankInfo,
    rankUp,
    dismissRankUp,
  };
});
