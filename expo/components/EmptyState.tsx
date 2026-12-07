import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { useResponsive } from '@/hooks/useResponsive';
import { touchHitSlop } from '@/lib/a11y';

type IconComponent = React.ComponentType<{ size: number; color: string }>;

export interface EmptyStateProps {
  /** Icône lucide (composant) ou élément React déjà rendu. */
  icon: IconComponent | React.ReactElement;
  /** Titre court, déjà traduit par l'appelant avec t(). */
  title: string;
  /** Explication et prochaine étape, déjà traduites par l'appelant avec t(). */
  message: string;
  /** Libellé de l'action proposée, déjà traduit. Optionnel. */
  actionLabel?: string;
  /** Action déclenchée par le bouton. Affichée seulement si actionLabel et onAction sont fournis. */
  onAction?: () => void;
}

export function EmptyState({ icon, title, message, actionLabel, onAction }: EmptyStateProps) {
  const { theme } = useTheme();
  const { breakpoint } = useResponsive();
  const verticalPadding = breakpoint === 'compact' ? 28 : 40;
  const showAction = Boolean(actionLabel && onAction);

  const renderIcon = () => {
    if (React.isValidElement(icon)) return icon;
    const Icon = icon as IconComponent;
    return <Icon size={28} color={theme.colors.primary} />;
  };

  return (
    <View
      style={[styles.container, { paddingVertical: verticalPadding }]}
      accessibilityRole="text"
      testID="emptyState"
    >
      <View style={[styles.iconWrap, { backgroundColor: theme.colors.primary + '15' }]}>{renderIcon()}</View>
      <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">
        {title}
      </Text>
      <Text style={[styles.message, { color: theme.colors.textSecondary }]}>{message}</Text>
      {showAction ? (
        <TouchableOpacity
          onPress={onAction}
          accessibilityRole="button"
          activeOpacity={0.8}
          hitSlop={touchHitSlop(20)}
          style={[styles.action, { borderColor: theme.colors.primary }]}
        >
          <Text style={[styles.actionText, { color: theme.colors.primary }]}>{actionLabel}</Text>
        </TouchableOpacity>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    paddingHorizontal: 24,
    gap: 10,
  },
  iconWrap: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 4,
  },
  title: {
    fontSize: 17,
    fontWeight: '700',
    textAlign: 'center',
  },
  message: {
    fontSize: 14,
    lineHeight: 20,
    textAlign: 'center',
    maxWidth: 360,
  },
  action: {
    marginTop: 6,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 14,
    paddingHorizontal: 18,
    paddingVertical: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  actionText: {
    fontSize: 14,
    fontWeight: '700',
  },
});
