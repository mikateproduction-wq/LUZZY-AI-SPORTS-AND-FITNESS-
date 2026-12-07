import React, { useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';

const PULSE_HALF_CYCLE_MS = 450;
const PULSE_MIN_OPACITY = 0.45;

/**
 * Ligne de squelette pour la liste d'exercices : même gabarit que la ligne réelle,
 * avec une pulsation d'opacité (900 ms par cycle). Si la réduction des animations
 * est active, la ligne reste figée à sa pleine opacité, sans boucle.
 */
export function SkeletonRow() {
  const { theme } = useTheme();
  const reduceMotion = useReduceMotion();
  const [pulse] = useState(() => new Animated.Value(1));

  useEffect(() => {
    if (reduceMotion) {
      pulse.setValue(1);
      return;
    }

    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pulse, { toValue: 0, duration: PULSE_HALF_CYCLE_MS, useNativeDriver: true }),
        Animated.timing(pulse, { toValue: 1, duration: PULSE_HALF_CYCLE_MS, useNativeDriver: true }),
      ]),
    );
    loop.start();

    return () => {
      loop.stop();
    };
  }, [pulse, reduceMotion]);

  const opacity = pulse.interpolate({
    inputRange: [0, 1],
    outputRange: [PULSE_MIN_OPACITY, 1],
  });

  return (
    <View style={[styles.row, { borderBottomColor: theme.colors.border }]} accessible={false}>
      <Animated.View style={[styles.thumb, { backgroundColor: theme.colors.border, opacity }]} />
      <View style={styles.content}>
        <Animated.View style={[styles.lineName, { backgroundColor: theme.colors.border, opacity }]} />
        <Animated.View style={[styles.lineMeta, { backgroundColor: theme.colors.border, opacity }]} />
        <Animated.View style={[styles.lineLevel, { backgroundColor: theme.colors.border, opacity }]} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    paddingVertical: 12,
    borderBottomWidth: 1,
  },
  thumb: {
    width: 68,
    height: 68,
    borderRadius: 16,
  },
  content: {
    flex: 1,
    gap: 8,
  },
  lineName: {
    width: '70%',
    height: 14,
    borderRadius: 6,
  },
  lineMeta: {
    width: '45%',
    height: 11,
    borderRadius: 6,
  },
  lineLevel: {
    width: 56,
    height: 10,
    borderRadius: 5,
  },
});
