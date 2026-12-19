import React, { useEffect, useState } from 'react';
import { Animated, Easing } from 'react-native';
import Svg, { Circle } from 'react-native-svg';

import { useReduceMotion } from '@/hooks/useReduceMotion';
import { clampProgress } from '@/lib/motion';

const AnimatedCircle = Animated.createAnimatedComponent(Circle);

export interface ProgressRingProps {
  /** Progression entre 0 et 1. */
  progress: number;
  size?: number;
  strokeWidth?: number;
  color: string;
  trackColor: string;
}

/**
 * Anneau de progression qui se remplit en 800 ms à chaque changement de valeur.
 * Si la réduction des mouvements est active, l'anneau est directement à sa position finale.
 */
export function ProgressRing({ progress, size = 64, strokeWidth = 7, color, trackColor }: ProgressRingProps) {
  const reduceMotion = useReduceMotion();
  const target = clampProgress(progress);
  const [fill] = useState(() => new Animated.Value(target));

  useEffect(() => {
    if (reduceMotion) {
      fill.setValue(target);
      return;
    }
    const animation = Animated.timing(fill, {
      toValue: target,
      duration: 800,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: false,
    });
    animation.start();
    return () => {
      animation.stop();
    };
  }, [fill, reduceMotion, target]);

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = fill.interpolate({
    inputRange: [0, 1],
    outputRange: [circumference, 0],
  });

  return (
    <Svg width={size} height={size} accessible={false}>
      <Circle
        cx={size / 2}
        cy={size / 2}
        r={radius}
        stroke={trackColor}
        strokeWidth={strokeWidth}
        fill="none"
      />
      <AnimatedCircle
        cx={size / 2}
        cy={size / 2}
        r={radius}
        stroke={color}
        strokeWidth={strokeWidth}
        fill="none"
        strokeLinecap="round"
        strokeDasharray={`${circumference} ${circumference}`}
        strokeDashoffset={strokeDashoffset}
        transform={`rotate(-90 ${size / 2} ${size / 2})`}
      />
    </Svg>
  );
}

