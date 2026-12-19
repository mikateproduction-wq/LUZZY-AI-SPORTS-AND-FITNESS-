import React, { useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';

const HALF_CYCLE_MS = 600;

/**
 * Bulle fantôme affichée pendant l'attente d'une réponse du coach : même gabarit qu'un
 * message de l'assistant, avec une pulsation d'opacité. Figée si les animations sont réduites.
 */
export function SkeletonBubble() {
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
        Animated.timing(pulse, { toValue: 0, duration: HALF_CYCLE_MS, useNativeDriver: true }),
        Animated.timing(pulse, { toValue: 1, duration: HALF_CYCLE_MS, useNativeDriver: true }),
      ]),
    );
    loop.start();
    return () => {
      loop.stop();
    };
  }, [pulse, reduceMotion]);

  const opacity = pulse.interpolate({ inputRange: [0, 1], outputRange: [0.4, 1] });

  return (
    <View style={[styles.bubble, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]} accessible={false}>
      <Animated.View style={[styles.lineLong, { backgroundColor: theme.colors.border, opacity }]} />
      <Animated.View style={[styles.lineShort, { backgroundColor: theme.colors.border, opacity }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  bubble: {
    alignSelf: 'flex-start',
    borderRadius: 18,
    borderWidth: StyleSheet.hairlineWidth,
    paddingHorizontal: 16,
    paddingVertical: 14,
    gap: 8,
    width: 200,
  },
  lineLong: {
    height: 10,
    borderRadius: 5,
    width: '100%',
  },
  lineShort: {
    height: 10,
    borderRadius: 5,
    width: '60%',
  },
});
