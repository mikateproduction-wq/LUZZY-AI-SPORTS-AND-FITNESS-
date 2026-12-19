import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { MOTION, SPRING } from '@/lib/motion';

export type SnackbarTone = 'info' | 'success' | 'error';

interface SnackbarContextValue {
  show: (message: string, tone?: SnackbarTone) => void;
}

const SnackbarContext = createContext<SnackbarContextValue | null>(null);

const VISIBLE_MS = 3200;
const HIDDEN_OFFSET = 140;

interface ActiveSnackbar {
  id: number;
  message: string;
  tone: SnackbarTone;
}

/**
 * Notification brève qui glisse depuis le bas de l'écran (sauvegarde, erreur réseau…).
 * Un nouveau message remplace le précédent. Sans glissement si les animations sont réduites.
 */
export function SnackbarProvider({ children }: { children: ReactNode }) {
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const reduceMotion = useReduceMotion();
  const [active, setActive] = useState<ActiveSnackbar | null>(null);
  const [translate] = useState(() => new Animated.Value(HIDDEN_OFFSET));
  const nextId = useRef(0);

  const show = useCallback((message: string, tone: SnackbarTone = 'info') => {
    nextId.current += 1;
    setActive({ id: nextId.current, message, tone });
  }, []);

  useEffect(() => {
    if (!active) return;

    if (reduceMotion) {
      translate.setValue(0);
    } else {
      translate.setValue(HIDDEN_OFFSET);
      Animated.spring(translate, {
        toValue: 0,
        tension: SPRING.tension,
        friction: SPRING.friction,
        useNativeDriver: true,
      }).start();
    }

    const timer = setTimeout(() => {
      if (reduceMotion) {
        setActive(null);
        return;
      }
      Animated.timing(translate, {
        toValue: HIDDEN_OFFSET,
        duration: MOTION.base,
        useNativeDriver: true,
      }).start(({ finished }) => {
        if (finished) setActive(null);
      });
    }, VISIBLE_MS);

    return () => {
      clearTimeout(timer);
    };
  }, [active, reduceMotion, translate]);

  const value = useMemo<SnackbarContextValue>(() => ({ show }), [show]);

  const toneColor = active
    ? active.tone === 'success'
      ? theme.colors.success
      : active.tone === 'error'
        ? theme.colors.error
        : theme.colors.primary
    : theme.colors.primary;

  return (
    <SnackbarContext.Provider value={value}>
      {children}
      {active && (
        <Animated.View
          pointerEvents="none"
          accessibilityLiveRegion="polite"
          style={[styles.wrap, { bottom: insets.bottom + 84, transform: [{ translateY: translate }] }]}
        >
          <View style={[styles.pill, { backgroundColor: theme.colors.surface, borderColor: toneColor }]}>
            <View style={[styles.dot, { backgroundColor: toneColor }]} />
            <Text style={[styles.text, { color: theme.colors.text }]}>{active.message}</Text>
          </View>
        </Animated.View>
      )}
    </SnackbarContext.Provider>
  );
}

/** Affiche une notification brève. Doit être utilisé sous `SnackbarProvider`. */
export function useSnackbar(): SnackbarContextValue {
  const context = useContext(SnackbarContext);
  if (!context) {
    throw new Error('useSnackbar doit être utilisé sous SnackbarProvider');
  }
  return context;
}

const styles = StyleSheet.create({
  wrap: {
    position: 'absolute',
    left: 16,
    right: 16,
    alignItems: 'center',
  },
  pill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    borderWidth: 1,
    borderRadius: 14,
    paddingHorizontal: 16,
    paddingVertical: 12,
    maxWidth: 520,
    shadowColor: '#000',
    shadowOpacity: 0.2,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 4 },
    elevation: 4,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  text: {
    fontSize: 14,
    fontWeight: '600',
    flexShrink: 1,
  },
});
