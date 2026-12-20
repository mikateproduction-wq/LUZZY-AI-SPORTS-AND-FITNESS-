import createContextHook from '@nkzw/create-context-hook';
import { useCallback, useEffect, useMemo, useState } from 'react';

import { useAuth } from '@/contexts/AuthContext';
import { addFavoriteKey, pullFavoriteKeys, removeFavoriteKey } from '@/lib/supabaseSync';
import { logger } from '@/utils/logger';

interface FavoritesSnapshot {
  userId: string;
  keys: ReadonlySet<string>;
}

const EMPTY_KEYS: ReadonlySet<string> = new Set<string>();

/**
 * Favoris d'exercices synchronisés dans Supabase (table exercise_favorites, RLS par utilisateur).
 * Le bouton réagit immédiatement ; si l'écriture échoue, l'état précédent est restauré.
 */
export const [FavoritesProvider, useFavorites] = createContextHook(() => {
  const { user } = useAuth();
  const userId = user?.id ?? null;
  const [snapshot, setSnapshot] = useState<FavoritesSnapshot | null>(null);

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;
    void (async () => {
      const { data, error } = await pullFavoriteKeys(userId);
      if (cancelled) return;
      if (error) {
        logger.error('[Favorites] chargement impossible', { status: error.status, code: error.code });
        return;
      }
      setSnapshot({ userId, keys: new Set(data ?? []) });
    })();
    return () => {
      cancelled = true;
    };
  }, [userId]);

  // Les favoris ne sont valables que pour le compte qui les a chargés.
  const keys = useMemo<ReadonlySet<string>>(
    () => (userId && snapshot?.userId === userId ? snapshot.keys : EMPTY_KEYS),
    [snapshot, userId]
  );

  const isFavorite = useCallback((exerciseKey: string) => keys.has(exerciseKey), [keys]);

  const toggleFavorite = useCallback(
    async (exerciseKey: string): Promise<boolean> => {
      if (!userId) return false;
      const previous = keys;
      const wasFavorite = previous.has(exerciseKey);
      const optimistic = new Set(previous);
      if (wasFavorite) {
        optimistic.delete(exerciseKey);
      } else {
        optimistic.add(exerciseKey);
      }
      setSnapshot({ userId, keys: optimistic });

      const error = wasFavorite
        ? await removeFavoriteKey(userId, exerciseKey)
        : await addFavoriteKey(userId, exerciseKey);
      if (error) {
        setSnapshot({ userId, keys: previous });
        return false;
      }
      return true;
    },
    [keys, userId]
  );

  return useMemo(() => ({ isFavorite, toggleFavorite }), [isFavorite, toggleFavorite]);
});
