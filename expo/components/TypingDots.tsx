import React, { useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';

const DOT_COUNT = 3;
const CYCLE_MS = 1200;
const STAGGER_MS = 150;
const HALF_MS = 300;

export interface TypingDotsProps {
  color: string;
  size?: number;
}

/**
 * Trois points qui pulsent en décalé, pour signaler qu'une réponse est en cours.
 * Figés à mi-intensité si la réduction des mouvements est active.
 */
export function TypingDots({ color, size = 7 }: TypingDotsProps) {
  const reduceMotion = useReduceMotion();
  const [dots] = useState(() => Array.from({ length: DOT_COUNT }, () => new Animated.Value(0)));

  useEffect(() => {
    if (reduceMotion) {
      dots.forEach((dot) => dot.setValue(0.5));
      return;
    }

    const loops = dots.map((dot, index) =>
      Animated.loop(
        Animated.sequence([
          Animated.delay(index * STAGGER_MS),
          Animated.timing(dot, { toValue: 1, duration: HALF_MS, useNativeDriver: true }),
          Animated.timing(dot, { toValue: 0, duration: HALF_MS, useNativeDriver: true }),
          Animated.delay(CYCLE_MS - HALF_MS * 2 - index * STAGGER_MS),
        ]),
      ),
    );
    loops.forEach((loop) => loop.start());

    return () => {
      loops.forEach((loop) => loop.stop());
    };
  }, [dots, reduceMotion]);

  return (
    <View style={styles.row} accessible={false}>
      {dots.map((dot, index) => (
        <Animated.View
          key={index}
          style={[
            styles.dot,
            {
              width: size,
              height: size,
              borderRadius: size / 2,
              backgroundColor: color,
              opacity: dot.interpolate({ inputRange: [0, 1], outputRange: [0.3, 1] }),
              transform: [
                { translateY: dot.interpolate({ inputRange: [0, 1], outputRange: [0, -3] }) },
              ],
            },
          ]}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  dot: {},
});
