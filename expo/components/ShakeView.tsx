import React, { useEffect, useRef, useState, type ReactNode } from 'react';
import { Animated } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';

export interface ShakeViewProps {
  /** Incrémenter cette valeur (ou la changer) déclenche la secousse. */
  trigger: number;
  children: ReactNode;
}

/**
 * Secoue horizontalement son contenu pour signaler une erreur de saisie (≈ 400 ms).
 * Aucune secousse au premier rendu, ni si la réduction des mouvements est active.
 */
export function ShakeView({ trigger, children }: ShakeViewProps) {
  const reduceMotion = useReduceMotion();
  const [offset] = useState(() => new Animated.Value(0));
  const previous = useRef(trigger);

  useEffect(() => {
    if (previous.current === trigger) return;
    previous.current = trigger;
    if (reduceMotion) return;

    offset.setValue(0);
    Animated.sequence([
      Animated.timing(offset, { toValue: -8, duration: 60, useNativeDriver: true }),
      Animated.timing(offset, { toValue: 8, duration: 80, useNativeDriver: true }),
      Animated.timing(offset, { toValue: -6, duration: 80, useNativeDriver: true }),
      Animated.timing(offset, { toValue: 6, duration: 80, useNativeDriver: true }),
      Animated.timing(offset, { toValue: 0, duration: 60, useNativeDriver: true }),
    ]).start();
  }, [offset, reduceMotion, trigger]);

  return <Animated.View style={{ transform: [{ translateX: offset }] }}>{children}</Animated.View>;
}
