import React from 'react';
import { StyleSheet, type StyleProp, type ViewStyle } from 'react-native';
import { Heart } from 'lucide-react-native';

import { BounceOnChange } from '@/components/BounceOnChange';
import { PressScale } from '@/components/PressScale';
import { useSnackbar } from '@/components/SnackbarProvider';
import { useFavorites } from '@/contexts/FavoritesContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { touchHitSlop } from '@/lib/a11y';

export interface FavoriteButtonProps {
  /** Identifiant de l'exercice dans le catalogue local (ex. 'b01'). */
  exerciseKey: string;
  size?: number;
  style?: StyleProp<ViewStyle>;
}

/** Cœur de favori : bascule le favori, rebondit au changement, signale un échec par snackbar. */
export function FavoriteButton({ exerciseKey, size = 20, style }: FavoriteButtonProps) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { isFavorite, toggleFavorite } = useFavorites();
  const { show: showSnackbar } = useSnackbar();
  const favorite = isFavorite(exerciseKey);

  const handlePress = async () => {
    const saved = await toggleFavorite(exerciseKey);
    if (!saved) showSnackbar(t('favorite.error'), 'error');
  };

  return (
    <PressScale
      style={[styles.button, style]}
      onPress={() => void handlePress()}
      accessibilityRole="button"
      accessibilityState={{ selected: favorite }}
      accessibilityLabel={favorite ? t('favorite.remove') : t('favorite.add')}
      hitSlop={touchHitSlop(16)}
      testID={`favorite.toggle.${exerciseKey}`}
    >
      <BounceOnChange trigger={favorite}>
        <Heart
          size={size}
          color={favorite ? theme.colors.error : theme.colors.textSecondary}
          fill={favorite ? theme.colors.error : 'transparent'}
        />
      </BounceOnChange>
    </PressScale>
  );
}

const styles = StyleSheet.create({
  button: {
    alignItems: 'center',
    justifyContent: 'center',
  },
});
