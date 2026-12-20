import React, { useEffect, useState } from 'react';
import { Animated, type DimensionValue, type StyleProp, type ViewStyle } from 'react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';

const HALF_CYCLE_MS = 600;
const MIN_OPACITY = 0.45;

export interface SkeletonBlockProps {
  height: number;
  width?: DimensionValue;
  radius?: number;
  style?: StyleProp<ViewStyle>;
}

/**
 * Bloc de chargement générique : pulsation d'opacité en boucle. Figé en pleine opacité
 * si la réduction des mouvements est active.
 */
export function SkeletonBlock({ height, width = '100%', radius = 12, style }: SkeletonBlockProps) {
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

  const opacity = pulse.interpolate({ inputRange: [0, 1], outputRange: [MIN_OPACITY, 1] });

  return (
    <Animated.View
      accessible={false}
      style={[
        { height, width, borderRadius: radius, backgroundColor: theme.colors.border, opacity },
        style,
      ]}
    />
  );
}
