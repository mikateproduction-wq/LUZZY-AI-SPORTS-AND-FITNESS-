import React, { useEffect, useRef, useState, type ReactNode } from 'react';
import { Animated } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';
import { SPRING } from '@/lib/motion';

export interface BounceOnChangeProps {
  /** Quand cette valeur change, le contenu rebondit une fois. */
  trigger: number | string | boolean;
  /** Échelle maximale atteinte pendant le rebond. */
  scale?: number;
  children: ReactNode;
}

/**
 * Rebondit une fois (ressort) à chaque changement de `trigger`, sans rebond au premier rendu.
 * Sans effet si la réduction des mouvements est active.
 */
export function BounceOnChange({ trigger, scale = 1.15, children }: BounceOnChangeProps) {
  const reduceMotion = useReduceMotion();
  const [size] = useState(() => new Animated.Value(1));
  const previous = useRef(trigger);

  useEffect(() => {
    if (previous.current === trigger) return;
    previous.current = trigger;
    if (reduceMotion) return;

    size.setValue(1);
    Animated.sequence([
      Animated.spring(size, { toValue: scale, tension: 220, friction: 6, useNativeDriver: true }),
      Animated.spring(size, { toValue: 1, tension: SPRING.tension, friction: SPRING.friction, useNativeDriver: true }),
    ]).start();
  }, [reduceMotion, scale, size, trigger]);

  return <Animated.View style={{ transform: [{ scale: size }] }}>{children}</Animated.View>;
}
