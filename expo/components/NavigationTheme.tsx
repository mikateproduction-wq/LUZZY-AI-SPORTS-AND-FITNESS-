import { DarkTheme, DefaultTheme, ThemeProvider } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import * as SystemUI from 'expo-system-ui';
import React, { useEffect, useMemo } from 'react';
import { Appearance, Platform } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { logger } from '@/utils/logger';

/** Applique le thème de l'application à la navigation et à la fenêtre native. */
export function NavigationTheme({ children }: { children: React.ReactNode }) {
  const { theme } = useTheme();
  const { isDark } = theme;
  const { background, surface, text, border, primary } = theme.colors;

  const navigationTheme = useMemo(() => {
    const base = isDark ? DarkTheme : DefaultTheme;
    return {
      ...base,
      colors: { ...base.colors, primary, background, card: surface, text, border },
    };
  }, [isDark, background, surface, text, border, primary]);

  useEffect(() => {
    SystemUI.setBackgroundColorAsync(background).catch((error) =>
      logger.warn('[Theme] fond natif non appliqué', error)
    );
  }, [background]);

  // Clavier et boîtes de dialogue natives suivent le thème de l'app, pas celui du téléphone.
  useEffect(() => {
    if (Platform.OS !== 'web') Appearance.setColorScheme(isDark ? 'dark' : 'light');
  }, [isDark]);

  return (
    <ThemeProvider value={navigationTheme}>
      <StatusBar style={isDark ? 'light' : 'dark'} />
      {children}
    </ThemeProvider>
  );
}
