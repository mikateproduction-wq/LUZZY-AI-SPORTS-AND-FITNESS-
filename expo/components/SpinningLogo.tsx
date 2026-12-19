import React, { useEffect, useState } from 'react';
import { Animated, Easing, Image, StyleSheet } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';

const ROTATION_MS = 900;

export interface SpinningLogoProps {
  /** Vrai : le logo tourne en boucle (rafraîchissement en cours). */
  spinning: boolean;
  size?: number;
}

/**
 * Logo de l'application qui tourne pendant un rafraîchissement.
 * Reste immobile si la réduction des mouvements est active.
 */
export function SpinningLogo({ spinning, size = 28 }: SpinningLogoProps) {
  const reduceMotion = useReduceMotion();
  const [rotation] = useState(() => new Animated.Value(0));

  useEffect(() => {
    if (!spinning || reduceMotion) {
      rotation.stopAnimation();
      rotation.setValue(0);
      return;
    }
    const loop = Animated.loop(
      Animated.timing(rotation, {
        toValue: 1,
        duration: ROTATION_MS,
        easing: Easing.linear,
        useNativeDriver: true,
      }),
    );
    loop.start();
    return () => {
      loop.stop();
    };
  }, [reduceMotion, rotation, spinning]);

  const spin = rotation.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] });

  return (
    <Animated.View style={[styles.wrap, { width: size, height: size, transform: [{ rotate: spin }] }]}>
      <Image
        source={require('@/assets/images/icon.png')}
        style={{ width: size, height: size }}
        accessible={false}
      />
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    alignItems: 'center',
    justifyContent: 'center',
  },
});
