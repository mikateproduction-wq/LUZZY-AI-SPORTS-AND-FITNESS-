import React, { useEffect, useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';

import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import {
  deleteAccount,
  matchesExpected,
  type AccountDeletionFailure,
} from '@/lib/accountDeletion';
import { clearSession } from '@/lib/authSession';
import { logger } from '@/utils/logger';

type Translate = ReturnType<typeof useLanguage>['t'];

export interface DeleteAccountExpected {
  firstName: string;
  lastName: string;
  /** Null si l'email n'est pas lisible sur l'appareil : la suppression reste bloquée côté interface. */
  email: string | null;
}

interface DeleteAccountModalProps {
  visible: boolean;
  expected: DeleteAccountExpected;
  onClose: () => void;
  /** Appelé quand l'utilisateur ferme le message de succès. La déconnexion complète se fait ici. */
  onFinished: () => void;
}

type Phase = 'form' | 'submitting' | 'success';

function failureMessage(t: Translate, reason: AccountDeletionFailure): string {
  switch (reason) {
    case 'network':
      return t('deleteAccount.errNetwork');
    case 'confirmation_mismatch':
      return t('deleteAccount.errMismatch');
    case 'unauthorized':
      return t('deleteAccount.errUnauthorized');
    case 'server':
      return t('deleteAccount.errServer');
  }
}

export function DeleteAccountModal({ visible, expected, onClose, onFinished }: DeleteAccountModalProps) {
  const { t } = useLanguage();
  const { theme } = useTheme();

  const [firstInput, setFirstInput] = useState('');
  const [lastInput, setLastInput] = useState('');
  const [emailInput, setEmailInput] = useState('');
  const [phase, setPhase] = useState<Phase>('form');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Réinitialise le formulaire à chaque ouverture : aucune saisie ne reste en mémoire après fermeture.
  useEffect(() => {
    if (visible) {
      setFirstInput('');
      setLastInput('');
      setEmailInput('');
      setPhase('form');
      setErrorMessage(null);
    }
  }, [visible]);

  const emailKnown = expected.email !== null && expected.email.length > 0;
  const matches =
    emailKnown &&
    matchesExpected(firstInput, expected.firstName) &&
    matchesExpected(lastInput, expected.lastName) &&
    matchesExpected(emailInput, expected.email ?? '');
  const busy = phase === 'submitting';
  const canConfirm = matches && !busy;

  const handleConfirm = async () => {
    if (!canConfirm) return;
    setErrorMessage(null);
    setPhase('submitting');
    const result = await deleteAccount({
      firstName: firstInput,
      lastName: lastInput,
      email: emailInput,
    });
    if (!result.ok) {
      setErrorMessage(failureMessage(t, result.reason));
      setPhase('form');
      return;
    }
    // Le serveur a supprimé le compte : le jeton local n'a plus de sens.
    try {
      await clearSession();
    } catch (err) {
      logger.error('[DeleteAccount] local session clear failed', err);
    }
    setPhase('success');
  };

  const handleFinished = () => {
    onFinished();
  };

  return (
    <Modal
      visible={visible}
      transparent
      animationType="fade"
      onRequestClose={busy ? undefined : onClose}
    >
      <View style={styles.overlay}>
        <Pressable style={StyleSheet.absoluteFill} onPress={busy ? undefined : onClose} accessible={false} />
        <View style={[styles.card, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}>
          {phase === 'success' ? (
            <>
              <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">{t('deleteAccount.successTitle')}</Text>
              <Text style={[styles.body, { color: theme.colors.textSecondary }]}>{t('deleteAccount.successBody')}</Text>
              <TouchableOpacity
                style={[styles.button, styles.confirmButton, { backgroundColor: theme.colors.accent }]}
                onPress={handleFinished}
                accessibilityRole="button"
                activeOpacity={0.7}
              >
                <Text style={[styles.confirmText, { color: theme.colors.onAccent }]}>{t('common.close')}</Text>
              </TouchableOpacity>
            </>
          ) : (
            <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
              <Text style={[styles.title, { color: theme.colors.error }]} accessibilityRole="header">{t('deleteAccount.title')}</Text>
              <Text style={[styles.body, { color: theme.colors.text }]}>{t('deleteAccount.warning')}</Text>
              <Text style={[styles.body, { color: theme.colors.textSecondary }]}>{t('deleteAccount.intro')}</Text>

              <Text style={[styles.label, { color: theme.colors.text }]}>{t('form.firstName')}</Text>
              <TextInput
                style={[styles.input, { backgroundColor: theme.colors.background, color: theme.colors.text, borderColor: theme.colors.border }]}
                value={firstInput}
                accessibilityLabel={t('form.firstName')}
                accessibilityHint={t('a11y.requiredField')}
                onChangeText={setFirstInput}
                editable={!busy}
                autoCorrect={false}
                autoCapitalize="words"
              />

              <Text style={[styles.label, { color: theme.colors.text }]}>{t('form.lastName')}</Text>
              <TextInput
                style={[styles.input, { backgroundColor: theme.colors.background, color: theme.colors.text, borderColor: theme.colors.border }]}
                value={lastInput}
                accessibilityLabel={t('form.lastName')}
                accessibilityHint={t('a11y.requiredField')}
                onChangeText={setLastInput}
                editable={!busy}
                autoCorrect={false}
                autoCapitalize="words"
              />

              <Text style={[styles.label, { color: theme.colors.text }]}>{t('deleteAccount.email')}</Text>
              <TextInput
                style={[styles.input, { backgroundColor: theme.colors.background, color: theme.colors.text, borderColor: theme.colors.border }]}
                value={emailInput}
                accessibilityLabel={t('deleteAccount.email')}
                accessibilityHint={t('a11y.requiredField')}
                onChangeText={setEmailInput}
                editable={!busy && emailKnown}
                autoCorrect={false}
                autoCapitalize="none"
                keyboardType="email-address"
                textContentType="emailAddress"
              />

              {!emailKnown ? (
                <Text style={[styles.body, { color: theme.colors.error }]}>{t('deleteAccount.emailUnavailable')}</Text>
              ) : null}

              {errorMessage ? (
                <Text style={[styles.body, { color: theme.colors.error, fontWeight: '600' }]}>{errorMessage}</Text>
              ) : null}

              <View style={styles.actions}>
                <TouchableOpacity
                  style={[styles.button, { borderColor: theme.colors.border, backgroundColor: theme.colors.background }]}
                  onPress={onClose}
                  accessibilityRole="button"
                  disabled={busy}
                  activeOpacity={0.7}
                >
                  <Text style={[styles.buttonText, { color: theme.colors.text }]}>{t('common.cancel')}</Text>
                </TouchableOpacity>

                <TouchableOpacity
                  style={[
                    styles.button,
                    styles.confirmButton,
                    { backgroundColor: canConfirm ? theme.colors.error : theme.colors.border },
                  ]}
                  onPress={handleConfirm}
                  accessibilityRole="button"
                  accessibilityState={{ disabled: !canConfirm, busy: busy }}
                  disabled={!canConfirm}
                  activeOpacity={0.7}
                >
                  <Text style={[styles.confirmText, { color: canConfirm ? theme.colors.onStatus : theme.colors.textSecondary }]}>{busy ? t('deleteAccount.submitting') : t('deleteAccount.confirm')}</Text>
                </TouchableOpacity>
              </View>
            </ScrollView>
          )}
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.55)',
    justifyContent: 'center',
    paddingHorizontal: 20,
  },
  card: {
    borderRadius: 20,
    borderWidth: 1,
    padding: 22,
    maxHeight: '85%',
  },
  title: {
    fontSize: 20,
    fontWeight: '700',
    marginBottom: 10,
  },
  body: {
    fontSize: 14,
    lineHeight: 21,
    marginBottom: 10,
  },
  label: {
    fontSize: 13,
    fontWeight: '600',
    marginTop: 6,
    marginBottom: 6,
  },
  input: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    fontSize: 16,
    borderWidth: 1,
  },
  actions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 16,
    marginBottom: 4,
  },
  button: {
    flex: 1,
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 1,
  },
  confirmButton: {
    borderColor: 'transparent',
    marginTop: 16,
  },
  buttonText: {
    fontSize: 15,
    fontWeight: '600',
  },
  confirmText: {
    fontSize: 15,
    fontWeight: '700',
  },
});
