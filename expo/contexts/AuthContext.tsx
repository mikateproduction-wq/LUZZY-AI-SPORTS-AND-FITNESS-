import createContextHook from '@nkzw/create-context-hook';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState } from 'react-native';

import { getAccessToken, getAuthUserId, fetchIsBanned, fetchOwnProfile, type ProfileRow } from '@/lib/supabase';
import { onAccountBanned } from '@/lib/authErrors';
import { checkSessionUser, clearSession, signInWithGoogle, signOutSupabase } from '@/lib/authSession';
import { useLanguage } from '@/contexts/LanguageContext';
import { logger } from '@/utils/logger';

export type AuthUser = {
  id: string;
  email: string | null;
  name: string | null;
};

export const [AuthProvider, useAuth] = createContextHook(() => {
  const { t } = useLanguage();
  // Référence stable : les messages suivent la langue sans relancer la restauration de session.
  const translateRef = useRef(t);
  useEffect(() => {
    translateRef.current = t;
  }, [t]);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [profile, setProfile] = useState<ProfileRow | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSigningIn, setIsSigningIn] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const [isBanned, setIsBanned] = useState<boolean>(false);

  const clearError = useCallback(() => setError(null), []);

  /** Ferme la session d'un compte banni ; le message reste affiché sur l'écran de connexion. */
  const handleBanned = useCallback(() => {
    setIsBanned(true);
    setUser(null);
    setProfile(null);
    setError(null);
    void clearSession().catch((err) => logger.error('[Auth] banned session clear failed', err));
  }, []);

  useEffect(() => onAccountBanned(handleBanned), [handleBanned]);

  // Un bannissement décidé pendant que l'app est en arrière-plan est détecté au retour.
  useEffect(() => {
    if (!user) return;
    const subscription = AppState.addEventListener('change', (state) => {
      if (state !== 'active') return;
      void fetchIsBanned().then((banned) => {
        if (banned) handleBanned();
      });
    });
    return () => subscription.remove();
  }, [user, handleBanned]);

  /** Charge l'identité et le profil depuis la session stockée. */
  const restoreSession = useCallback(async () => {
    const token = await getAccessToken();
    const userId = token ? await getAuthUserId() : null;
    if (!userId) {
      setUser(null);
      setProfile(null);
      return;
    }
    // Avant la vérification du compte : Supabase Auth refuse aussi le jeton d'un banni, sans dire pourquoi.
    if (await fetchIsBanned()) {
      handleBanned();
      return;
    }
    // Session locale encore présente mais compte supprimé côté serveur : on efface la session.
    if (token && (await checkSessionUser(token)) === 'invalid') {
      logger.error('[Auth] session user no longer exists, clearing local session');
      await clearSession();
      setUser(null);
      setProfile(null);
      return;
    }
    setUser({ id: userId, email: null, name: null });
    const { data, error: profileError } = await fetchOwnProfile(userId);
    if (profileError) {
      logger.error('[Auth] profile load failed', { status: profileError.status, code: profileError.code });
      setError(translateRef.current('auth.profileLoadFailed'));
      setProfile(null);
      return;
    }
    setProfile(data);
  }, [handleBanned]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await restoreSession();
      } catch (err) {
        logger.error('[Auth] session restore failed', err);
        setUser(null);
        setProfile(null);
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [restoreSession]);

  const signIn = useCallback(
    async (_provider: 'google') => {
      setIsSigningIn(true);
      setError(null);
      setIsBanned(false);
      try {
        const result = await signInWithGoogle();
        if (!result.ok) {
          if (result.reason === 'banned') {
            handleBanned();
            return;
          }
          if (result.reason !== 'cancelled') setError(translateRef.current('auth.signInFailed'));
          return;
        }
        await restoreSession();
      } catch (err) {
        logger.error('[Auth] sign-in failed', err);
        setError(translateRef.current('auth.signInFailed'));
      } finally {
        setIsSigningIn(false);
      }
    },
    [restoreSession, handleBanned]
  );

  const signOut = useCallback(async () => {
    await signOutSupabase();
    setUser(null);
    setProfile(null);
    setError(null);
  }, []);

  /** Rechargé après l'onboarding pour passer dans l'application. */
  const refreshProfile = useCallback(async (): Promise<{ ok: boolean; profile: ProfileRow | null }> => {
    if (!user) return { ok: false, profile: null };
    const { data, error: profileError } = await fetchOwnProfile(user.id);
    if (profileError) {
      setError(translateRef.current('auth.profileLoadFailed'));
      return { ok: false, profile: null };
    }
    setProfile(data);
    return { ok: true, profile: data };
  }, [user]);

  return {
    user,
    profile,
    /** Connecté mais sans profil : l'onboarding doit être terminé avant l'accès à l'app. */
    needsOnboarding: user !== null && profile === null && !isLoading,
    isLoading,
    isSigningIn,
    error,
    isBanned,
    signIn,
    signOut,
    clearError,
    refreshProfile,
  };
});
