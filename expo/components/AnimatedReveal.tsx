import React, { useEffect, useRef, useState, type ReactNode } from 'react';
import { Animated } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';

const REVEAL_DURATION_MS = 350;
const REVEAL_OFFSET_PX = 12;

export interface AnimatedRevealProps {
  /** Délai avant le début de l'animation, en millisecondes. */
  delay?: number;
  /**
   * Faux : le contenu reste masqué jusqu'à ce que la valeur devienne vraie.
   * Vrai par défaut : l'animation démarre au premier affichage.
   */
  play?: boolean;
  /** Vrai : le contenu s'affiche directement à sa position finale, sans animation. */
  instant?: boolean;
  children: ReactNode;
}

/**
 * Fait apparaître son contenu : opacité de 0 à 1 et translation verticale de 12 px vers 0,
 * en 350 ms. L'animation ne se joue qu'une seule fois : elle ne reprend jamais après
 * le premier affichage. Si la réduction des animations est active, le contenu s'affiche
 * immédiatement à sa position finale.
 */
export function AnimatedReveal({ delay = 0, play = true, instant = false, children }: AnimatedRevealProps) {
  const reduceMotion = useReduceMotion();
  const [progress] = useState(() => new Animated.Value(instant ? 1 : 0));
  const completed = useRef(false);

  useEffect(() => {
    if (completed.current) return;

    if (instant || reduceMotion) {
      progress.setValue(1);
      completed.current = true;
      return;
    }

    if (!play) return;

    const animation = Animated.timing(progress, {
      toValue: 1,
      duration: REVEAL_DURATION_MS,
      delay,
      useNativeDriver: true,
    });
    animation.start(({ finished }) => {
      if (finished) completed.current = true;
    });

    return () => {
      animation.stop();
    };
  }, [delay, instant, play, progress, reduceMotion]);

  const translateY = progress.interpolate({
    inputRange: [0, 1],
    outputRange: [REVEAL_OFFSET_PX, 0],
  });

  return (
    <Animated.View style={{ opacity: progress, transform: [{ translateY }] }}>
      {children}
    </Animated.View>
  );
}
