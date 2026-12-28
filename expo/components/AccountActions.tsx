import React, { useState } from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { useRouter } from 'expo-router';
import { LogOut, Trash2 } from 'lucide-react-native';

import { ConfirmSignOutModal } from '@/components/ConfirmSignOutModal';
import { DeleteAccountModal } from '@/components/DeleteAccountModal';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useTheme } from '@/contexts/ThemeContext';
import { getSessionEmail } from '@/lib/accountDeletion';
import { logger } from '@/utils/logger';

/** Déconnexion et suppression du compte, regroupées dans les Paramètres. */
export function AccountActions() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const router = useRouter();
  const { signOut, profile: authProfile } = useAuth();
  const { clearAllLocalData } = useProfile();

  const [signOutOpen, setSignOutOpen] = useState(false);
  const [signOutBusy, setSignOutBusy] = useState(false);
  const [signOutError, setSignOutError] = useState<string | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [sessionEmail, setSessionEmail] = useState<string | null>(null);

  const openSignOut = () => {
    setSignOutError(null);
    setSignOutOpen(true);
  };

  const cancelSignOut = () => {
    if (signOutBusy) return;
    setSignOutError(null);
    setSignOutOpen(false);
  };

  const confirmSignOut = async () => {
    setSignOutBusy(true);
    setSignOutError(null);
    try {
      await signOut();
      await clearAllLocalData();
      setSignOutOpen(false);
      router.replace('/auth');
    } catch (err) {
      logger.error('[Settings] sign-out failed', err);
      setSignOutError(t('profile.signOutFailed'));
    } finally {
      setSignOutBusy(false);
    }
  };

  const openDelete = async () => {
    setSessionEmail(await getSessionEmail());
    setDeleteOpen(true);
  };

  const finishAfterDeletion = async () => {
    setDeleteOpen(false);
    try {
      await signOut();
      await clearAllLocalData();
    } catch (err) {
      logger.error('[Settings] cleanup after account deletion failed', err);
    }
    router.replace('/auth');
  };

  const deleteExpected = {
    firstName: authProfile?.first_name ?? '',
    lastName: authProfile?.last_name ?? '',
    email: sessionEmail,
  };

  return (
    <View style={styles.container}>
      <View style={[styles.card, { backgroundColor: theme.colors.background, borderColor: theme.colors.border }]}>
        <TouchableOpacity
          style={[styles.signOutButton, { borderColor: theme.colors.border, backgroundColor: theme.colors.surface }]}
          onPress={openSignOut}
          accessibilityRole="button"
          activeOpacity={0.7}
        >
          <LogOut color={theme.colors.text} size={18} />
          <Text style={[styles.signOutButtonText, { color: theme.colors.text }]}>{t('auth.signOut')}</Text>
        </TouchableOpacity>
      </View>

      <View style={[styles.dangerCard, { borderColor: theme.colors.error, backgroundColor: theme.colors.surface }]}>
        <Text style={[styles.dangerTitle, { color: theme.colors.error }]}>{t('profile.dangerTitle')}</Text>
        <Text style={[styles.dangerHint, { color: theme.colors.textSecondary }]}>{t('profile.dangerHint')}</Text>
        <TouchableOpacity
          style={[styles.deleteButton, { backgroundColor: theme.colors.error }]}
          onPress={() => void openDelete()}
          accessibilityRole="button"
          activeOpacity={0.8}
        >
          <Trash2 color={theme.colors.onStatus} size={18} />
          <Text style={[styles.deleteButtonText, { color: theme.colors.onStatus }]}>{t('deleteAccount.title')}</Text>
        </TouchableOpacity>
      </View>

      <ConfirmSignOutModal
        visible={signOutOpen}
        busy={signOutBusy}
        errorMessage={signOutError}
        onCancel={cancelSignOut}
        onConfirm={() => void confirmSignOut()}
      />

      <DeleteAccountModal
        visible={deleteOpen}
        expected={deleteExpected}
        onClose={() => setDeleteOpen(false)}
        onFinished={() => void finishAfterDeletion()}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 12,
    marginTop: 12,
  },
  card: {
    borderRadius: 16,
    borderWidth: StyleSheet.hairlineWidth,
    padding: 14,
  },
  signOutButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    borderRadius: 12,
    borderWidth: 1,
    gap: 10,
  },
  signOutButtonText: {
    fontSize: 15,
    fontWeight: '600',
  },
  dangerCard: {
    borderRadius: 16,
    borderWidth: 1,
    padding: 16,
    gap: 10,
  },
  dangerTitle: {
    fontSize: 14,
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: 1,
  },
  dangerHint: {
    fontSize: 13,
    lineHeight: 19,
  },
  deleteButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    borderRadius: 12,
    gap: 10,
    marginTop: 4,
  },
  deleteButtonText: {
    fontSize: 15,
    fontWeight: '700',
  },
});
