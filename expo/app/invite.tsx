import React, { useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Redirect, router, useLocalSearchParams } from 'expo-router';

import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { parseInviteToken, redeemFriendInvite } from '@/lib/social';

/**
 * Ouverture d'un lien d'ami. L'ajout exige toujours une confirmation : une page web ou une autre
 * application peut ouvrir ce lien sans l'accord de l'utilisateur.
 */
export default function InviteScreen() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { user, isLoading } = useAuth();
  const params = useLocalSearchParams<{ token?: string }>();
  const [token] = useState(() => (typeof params.token === 'string' ? parseInviteToken(params.token) : null));
  const [busy, setBusy] = useState<boolean>(false);
  const [message, setMessage] = useState<string | null>(null);

  if (!isLoading && !user) return <Redirect href="/auth" />;

  const close = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/(tabs)');
  };

  const accept = async () => {
    if (!token || busy) return;
    setBusy(true);
    const { data, error } = await redeemFriendInvite(token);
    setBusy(false);
    if (error || !data) {
      setMessage(
        error === 'profile_required'
          ? t('invite.profileRequired')
          : error === 'too_many_attempts'
            ? t('invite.tooManyAttempts')
            : error === 'network'
              ? t('invite.network')
              : t('leaderboard.error')
      );
      return;
    }
    const messages = {
      pending: t('invite.pending'),
      already_friends: t('invite.already'),
      self: t('invite.self'),
      invalid: t('invite.invalid'),
      friend_limit: t('invite.limit'),
    };
    setMessage(messages[data.status] ?? t('invite.invalid'));
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: theme.colors.background }]}>
      <View style={styles.content}>
        <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">
          {t('invite.accept')}
        </Text>
        <Text style={[styles.body, { color: theme.colors.textSecondary }]} accessibilityLiveRegion="polite">
          {message ?? (token ? t('invite.acceptBody') : t('invite.invalid'))}
        </Text>
        {busy && <ActivityIndicator color={theme.colors.primary} />}
        {token && !message && (
          <Pressable
            onPress={() => void accept()}
            disabled={busy}
            accessibilityRole="button"
            style={[styles.button, { backgroundColor: theme.colors.accent, opacity: busy ? 0.5 : 1 }]}
          >
            <Text style={[styles.buttonText, { color: theme.colors.onAccent }]}>{t('invite.accept')}</Text>
          </Pressable>
        )}
        <Pressable onPress={close} accessibilityRole="button" style={styles.close}>
          <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>
            {t(message ? 'common.close' : 'common.cancel')}
          </Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  content: { flex: 1, justifyContent: 'center', padding: 32, gap: 16 },
  title: { fontSize: 24, fontWeight: '800', textAlign: 'center' },
  body: { fontSize: 15, textAlign: 'center', lineHeight: 22 },
  button: { borderRadius: 14, paddingVertical: 16, alignItems: 'center' },
  buttonText: { fontSize: 16, fontWeight: '700' },
  close: { alignItems: 'center', paddingVertical: 8 },
});
