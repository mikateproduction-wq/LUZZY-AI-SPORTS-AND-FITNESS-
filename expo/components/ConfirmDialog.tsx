import React from 'react';
import { Modal, Pressable, StyleSheet, Text, TouchableOpacity, View } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { touchHitSlop } from '@/lib/a11y';

export interface ConfirmDialogProps {
  visible: boolean;
  title: string;
  message?: string;
  /** Libellé du bouton principal, déjà traduit. */
  confirmLabel: string;
  /** Libellé du bouton secondaire. Absent : dialogue d'information à un seul bouton. */
  cancelLabel?: string;
  /** Variante destructive : le bouton principal prend la couleur d'erreur. */
  destructive?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({
  visible,
  title,
  message,
  confirmLabel,
  cancelLabel,
  destructive = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const { theme } = useTheme();
  const confirmColor = destructive ? theme.colors.error : theme.colors.accent;

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onCancel}>
      <Pressable style={styles.overlay} onPress={cancelLabel ? onCancel : undefined} accessible={false}>
        <Pressable
          style={[styles.card, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}
          onPress={() => undefined}
          accessibilityRole="alert"
          accessibilityViewIsModal
        >
          <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">
            {title}
          </Text>
          {message ? <Text style={[styles.message, { color: theme.colors.textSecondary }]}>{message}</Text> : null}
          <View style={styles.actions}>
            {cancelLabel ? (
              <TouchableOpacity
                onPress={onCancel}
                accessibilityRole="button"
                hitSlop={touchHitSlop(20)}
                style={[styles.button, { borderColor: theme.colors.border, backgroundColor: theme.colors.background }]}
              >
                <Text style={[styles.buttonText, { color: theme.colors.text }]}>{cancelLabel}</Text>
              </TouchableOpacity>
            ) : null}
            <TouchableOpacity
              onPress={onConfirm}
              accessibilityRole="button"
              hitSlop={touchHitSlop(20)}
              style={[styles.button, styles.confirmButton, { backgroundColor: confirmColor }]}
            >
              <Text style={[styles.confirmText, { color: destructive ? theme.colors.onStatus : theme.colors.onAccent }]}>{confirmLabel}</Text>
            </TouchableOpacity>
          </View>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  card: {
    width: '100%',
    maxWidth: 420,
    borderRadius: 18,
    borderWidth: StyleSheet.hairlineWidth,
    padding: 20,
    gap: 10,
  },
  title: {
    fontSize: 18,
    fontWeight: '700',
  },
  message: {
    fontSize: 14,
    lineHeight: 20,
  },
  actions: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    flexWrap: 'wrap',
    gap: 10,
    marginTop: 8,
  },
  button: {
    minHeight: 44,
    minWidth: 96,
    borderWidth: 1,
    borderRadius: 14,
    paddingHorizontal: 16,
    paddingVertical: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buttonText: {
    fontSize: 15,
    fontWeight: '600',
  },
  confirmButton: {
    borderWidth: 0,
  },
  confirmText: {
    fontSize: 15,
    fontWeight: '700',
  },
});
