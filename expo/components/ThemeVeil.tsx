import React from 'react';
import { Animated, StyleSheet } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';

/** Fondu plein écran entre deux thèmes, piloté par ThemeContext. */
export function ThemeVeil() {
  const { veilColor, veilOpacity } = useTheme();
  if (!veilColor) return null;

  return (
    <Animated.View
      pointerEvents="none"
      style={[StyleSheet.absoluteFill, { backgroundColor: veilColor, opacity: veilOpacity }]}
    />
  );
}
