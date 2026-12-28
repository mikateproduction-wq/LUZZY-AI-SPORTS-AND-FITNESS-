import React from 'react';
import { Modal, Pressable, StyleSheet, Text, TouchableOpacity, View } from 'react-native';

import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';

interface ConfirmSignOutModalProps {
  visible: boolean;
  busy: boolean;
  errorMessage: string | null;
  onCancel: () => void;
  onConfirm: () => void;
}

export function ConfirmSignOutModal({
  visible,
  busy,
  errorMessage,
  onCancel,
  onConfirm,
}: ConfirmSignOutModalProps) {
  const { t } = useLanguage();
  const { theme } = useTheme();

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onCancel}>
      <View style={styles.overlay}>
        <Pressable style={StyleSheet.absoluteFill} onPress={busy ? undefined : onCancel} accessible={false} />
        <View style={[styles.card, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}>
          <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">{t('signOutConfirm.title')}</Text>
          <Text style={[styles.message, { color: theme.colors.textSecondary }]}>{t('signOutConfirm.message')}</Text>

          {errorMessage ? (
            <Text style={[styles.error, { color: theme.colors.error }]}>{errorMessage}</Text>
          ) : null}

          <View style={styles.actions}>
            <TouchableOpacity
              style={[styles.button, { borderColor: theme.colors.border, backgroundColor: theme.colors.background }]}
              onPress={onCancel}
              accessibilityRole="button"
              accessibilityState={{ disabled: busy }}
              disabled={busy}
              activeOpacity={0.7}
            >
              <Text style={[styles.buttonText, { color: theme.colors.text }]}>{t('common.cancel')}</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.button, styles.confirmButton, { backgroundColor: theme.colors.accent }]}
              onPress={onConfirm}
              accessibilityRole="button"
              accessibilityState={{ disabled: busy, busy: busy }}
              disabled={busy}
              activeOpacity={0.7}
            >
              <Text style={[styles.confirmText, { color: theme.colors.onAccent }]}>{busy ? t('signOutConfirm.busy') : t('auth.signOut')}</Text>
            </TouchableOpacity>
          </View>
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
    paddingHorizontal: 24,
  },
  card: {
    borderRadius: 20,
    borderWidth: 1,
    padding: 22,
    gap: 12,
  },
  title: {
    fontSize: 20,
    fontWeight: '700',
  },
  message: {
    fontSize: 15,
    lineHeight: 22,
  },
  error: {
    fontSize: 14,
    fontWeight: '600',
  },
  actions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 8,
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
