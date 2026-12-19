import React, { useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';
import { clampProgress, MOTION } from '@/lib/motion';

export interface AnimatedBarProps {
  /** Progression entre 0 et 1. */
  progress: number;
  color: string;
  trackColor: string;
  height?: number;
}

/**
 * Barre de progression horizontale qui s'allonge en douceur à chaque changement.
 * Position finale immédiate si la réduction des mouvements est active.
 */
export function AnimatedBar({ progress, color, trackColor, height = 6 }: AnimatedBarProps) {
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
      duration: MOTION.slow,
      useNativeDriver: false,
    });
    animation.start();
    return () => {
      animation.stop();
    };
  }, [fill, reduceMotion, target]);

  const width = fill.interpolate({ inputRange: [0, 1], outputRange: ['0%', '100%'] });

  return (
    <View style={[styles.track, { height, backgroundColor: trackColor }]} accessible={false}>
      <Animated.View style={[styles.fill, { width, backgroundColor: color }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  track: {
    borderRadius: 3,
    overflow: 'hidden',
    width: '100%',
  },
  fill: {
    height: '100%',
    borderRadius: 3,
  },
});
