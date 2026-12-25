import React, { useEffect } from 'react';
import { View, ActivityIndicator, Platform, Text } from 'react-native';
import { useRouter } from 'expo-router';

import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { storeSessionFromUrl } from '@/lib/authSession';
import { notifyAccountBanned } from '@/lib/authErrors';
import { logger } from '@/utils/logger';

/**
 * Retour de la connexion Google.
 * - Web : Supabase renvoie les jetons dans le fragment de l'URL courante ; on les enregistre ici.
 * - Natif : la session est déjà enregistrée par la connexion ; cette route redirige seulement.
 */
export default function AuthCallbackScreen() {
  const router = useRouter();
  const { t } = useLanguage();
  const { refreshProfile } = useAuth();
  const { theme } = useTheme();

  useEffect(() => {
    let cancelled = false;
    (async () => {
      let destination: '/(tabs)' | '/onboarding' | '/auth' = '/auth';
      try {
        if (Platform.OS === 'web' && typeof window !== 'undefined' && (window.location.hash || window.location.search)) {
          const result = await storeSessionFromUrl(window.location.href);
          if (!result.ok) {
            logger.error('[Auth] web callback rejected', { reason: result.reason });
          }
          // Nettoie les jetons de l'historique du navigateur.
          window.history.replaceState(null, '', window.location.pathname);
          if (!result.ok && result.reason === 'banned') {
            notifyAccountBanned();
            return;
          }
        }
        const { ok, profile } = await refreshProfile();
        // Sans profil en base (ou chargement impossible) : onboarding, jamais l'Accueil directement.
        destination = ok && profile ? '/(tabs)' : '/onboarding';
      } catch (err) {
        logger.error('[Auth] callback failed', err);
      } finally {
        if (!cancelled) router.replace(destination);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [refreshProfile, router]);

  return (
    <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: theme.colors.background }}>
      <ActivityIndicator size="large" color={theme.colors.primary} />
      <Text style={{ marginTop: 14, color: theme.colors.textSecondary, fontSize: 14 }}>{t('common.loading')}</Text>
    </View>
  );
}
