import AsyncStorage from '@react-native-async-storage/async-storage';
import createContextHook from '@nkzw/create-context-hook';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Animated, Easing } from 'react-native';

import { DEFAULT_THEME, resolveTheme, THEMES } from '@/constants/themes';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { Theme } from '@/types/fitness';
import { logger } from '@/utils/logger';

const THEME_STORAGE_KEY = '@fitness_theme';
const VEIL_IN_MS = 160;
/** Laisse aux écrans le temps d'appliquer les nouvelles couleurs sous le voile. */
const VEIL_HOLD_MS = 60;
const VEIL_OUT_MS = 260;

export const [ThemeProvider, useTheme] = createContextHook(() => {
  const [theme, setTheme] = useState<Theme>(DEFAULT_THEME);
  const [isLoading, setIsLoading] = useState(true);
  const reduceMotion = useReduceMotion();
  // Voile de la couleur du prochain thème : il couvre l'écran, le thème change dessous, puis il s'efface.
  const [veilOpacity] = useState(() => new Animated.Value(0));
  const [veilColor, setVeilColor] = useState<string | null>(null);
  const transitionId = useRef(0);

  useEffect(() => {
    void loadTheme();
  }, []);

  const loadTheme = async () => {
    try {
      const savedThemeId = await AsyncStorage.getItem(THEME_STORAGE_KEY);
      if (savedThemeId) {
        const saved = resolveTheme(savedThemeId);
        setTheme(saved);
        if (saved.id !== savedThemeId) await AsyncStorage.setItem(THEME_STORAGE_KEY, saved.id);
      }
    } catch (error) {
      logger.error('[Theme] loading error', error);
    } finally {
      setIsLoading(false);
    }
  };

  const changeTheme = useCallback(async (themeId: Theme['id']) => {
    const next = THEMES[themeId];

    const id = ++transitionId.current;
    if (reduceMotion) {
      setTheme(next);
    } else {
      setVeilColor(next.colors.background);
      Animated.timing(veilOpacity, {
        toValue: 1,
        duration: VEIL_IN_MS,
        easing: Easing.out(Easing.quad),
        useNativeDriver: true,
      }).start(() => {
        if (id !== transitionId.current) return;
        setTheme(next);
        Animated.timing(veilOpacity, {
          toValue: 0,
          duration: VEIL_OUT_MS,
          delay: VEIL_HOLD_MS,
          easing: Easing.inOut(Easing.quad),
          useNativeDriver: true,
        }).start(() => {
          if (id === transitionId.current) setVeilColor(null);
        });
      });
    }

    try {
      await AsyncStorage.setItem(THEME_STORAGE_KEY, themeId);
    } catch (error) {
      logger.error('[Theme] saving error', error);
    }
  }, [reduceMotion, veilOpacity]);

  return useMemo(() => ({
    theme,
    changeTheme,
    isLoading,
    availableThemes: Object.values(THEMES),
    veilColor,
    veilOpacity,
  }), [changeTheme, isLoading, theme, veilColor, veilOpacity]);
});
