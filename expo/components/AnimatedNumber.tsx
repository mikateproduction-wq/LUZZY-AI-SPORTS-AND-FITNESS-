import React, { useEffect, useRef, useState } from 'react';
import { Animated, Text, type StyleProp, type TextStyle } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';
import { MOTION } from '@/lib/motion';

export interface AnimatedNumberProps {
  value: number;
  style?: StyleProp<TextStyle>;
  /** Formatage de l'affichage (par défaut : séparateurs de milliers de la locale). */
  format?: (value: number) => string;
  duration?: number;
}

/**
 * Entier qui défile jusqu'à `value` à chaque changement. Sans animation si la réduction
 * des mouvements est active : la valeur finale s'affiche directement.
 */
export function AnimatedNumber({ value, style, format, duration = MOTION.count }: AnimatedNumberProps) {
  const reduceMotion = useReduceMotion();
  const [count] = useState(() => new Animated.Value(value));
  const [display, setDisplay] = useState<number>(value);
  const previous = useRef<number | null>(null);

  useEffect(() => {
    const id = count.addListener(({ value: current }) => setDisplay(Math.round(current)));
    return () => {
      count.removeListener(id);
    };
  }, [count]);

  useEffect(() => {
    const before = previous.current;
    previous.current = value;
    if (before === value) return;

    if (before === null || reduceMotion) {
      count.setValue(value);
      return;
    }

    const animation = Animated.timing(count, {
      toValue: value,
      duration,
      useNativeDriver: false,
    });
    animation.start();
    return () => {
      animation.stop();
    };
  }, [count, duration, reduceMotion, value]);

  return <Text style={style}>{format ? format(display) : display.toLocaleString()}</Text>;
}
