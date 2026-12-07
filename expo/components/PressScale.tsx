import React, { useState } from 'react';
import { Animated, Pressable, type PressableProps, type StyleProp, type ViewStyle } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';

const PRESSED_SCALE = 0.97;
const SPRING_TENSION = 150;
const SPRING_FRICTION = 12;

const AnimatedPressable = Animated.createAnimatedComponent(Pressable);

export interface PressScaleProps extends PressableProps {
  style?: StyleProp<ViewStyle>;
}

/**
 * Pressable qui réduit légèrement sa taille à l'appui (0,97) et revient à 1 au relâchement,
 * avec un ressort à tension modérée. Réservé aux cartes et aux boutons d'action principaux :
 * les petits boutons et les icônes gardent leur comportement d'origine.
 * Si la réduction des animations est active, la taille ne change pas.
 */
export function PressScale({ style, onPressIn, onPressOut, children, ...rest }: PressScaleProps) {
  const reduceMotion = useReduceMotion();
  const [scale] = useState(() => new Animated.Value(1));

  const springTo = (toValue: number) => {
    if (reduceMotion) {
      scale.setValue(1);
      return;
    }
    Animated.spring(scale, {
      toValue,
      tension: SPRING_TENSION,
      friction: SPRING_FRICTION,
      useNativeDriver: true,
    }).start();
  };

  return (
    <AnimatedPressable
      {...rest}
      onPressIn={(event) => {
        springTo(PRESSED_SCALE);
        onPressIn?.(event);
      }}
      onPressOut={(event) => {
        springTo(1);
        onPressOut?.(event);
      }}
      style={[style, { transform: [{ scale }] }]}
    >
      {children}
    </AnimatedPressable>
  );
}
