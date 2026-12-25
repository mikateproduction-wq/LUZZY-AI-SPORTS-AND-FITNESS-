import { DarkTheme, DefaultTheme, ThemeProvider } from 'expo-router';
import * as SystemUI from 'expo-system-ui';
import React, { useEffect, useMemo } from 'react';

import { useTheme } from '@/contexts/ThemeContext';
import { isDarkColor } from '@/lib/navigationTheme';
import { logger } from '@/utils/logger';

/** Applique le thème de l'application à la navigation et à la fenêtre native. */
export function NavigationTheme({ children }: { children: React.ReactNode }) {
  const { theme } = useTheme();
  const { background, surface, text, border, primary } = theme.colors;

  const navigationTheme = useMemo(() => {
    const base = isDarkColor(background) ? DarkTheme : DefaultTheme;
    return {
      ...base,
      colors: { ...base.colors, primary, background, card: surface, text, border },
    };
  }, [background, surface, text, border, primary]);

  useEffect(() => {
    SystemUI.setBackgroundColorAsync(background).catch((error) =>
      logger.warn('[Theme] fond natif non appliqué', error)
    );
  }, [background]);

  return <ThemeProvider value={navigationTheme}>{children}</ThemeProvider>;
}
