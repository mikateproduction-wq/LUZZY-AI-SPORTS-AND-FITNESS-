import React, { useEffect, useState } from 'react';
import { Animated, Easing } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { useReduceMotion } from '@/hooks/useReduceMotion';
import { MOTION } from '@/lib/motion';

const AnimatedPath = Animated.createAnimatedComponent(Path);
const CHECK_LENGTH = 24;

export interface AnimatedCheckProps {
  /** Vrai : la coche se dessine. Faux : elle disparaît. */
  visible: boolean;
  color: string;
  size?: number;
}

/**
 * Coche dont le trait se dessine (250 ms) quand `visible` devient vrai.
 * Affichée directement dans son état final si la réduction des mouvements est active.
 */
export function AnimatedCheck({ visible, color, size = 20 }: AnimatedCheckProps) {
  const reduceMotion = useReduceMotion();
  const [draw] = useState(() => new Animated.Value(visible ? 1 : 0));

  useEffect(() => {
    const target = visible ? 1 : 0;
    if (reduceMotion) {
      draw.setValue(target);
      return;
    }
    const animation = Animated.timing(draw, {
      toValue: target,
      duration: MOTION.base,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: false,
    });
    animation.start();
    return () => {
      animation.stop();
    };
  }, [draw, reduceMotion, visible]);

  const strokeDashoffset = draw.interpolate({
    inputRange: [0, 1],
    outputRange: [CHECK_LENGTH, 0],
  });

  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" accessible={false}>
      <AnimatedPath
        d="M5 12.5 L10 17.5 L19 7.5"
        fill="none"
        stroke={color}
        strokeWidth={2.6}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={`${CHECK_LENGTH} ${CHECK_LENGTH}`}
        strokeDashoffset={strokeDashoffset}
      />
    </Svg>
  );
}
