import React, { useEffect, useRef, useState, type ReactNode } from 'react';
import { Animated } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';

const REVEAL_DURATION_MS = 350;
const REVEAL_OFFSET_PX = 12;
const REVEAL_SIDE_OFFSET_PX = 16;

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
  /** Direction d'arrivée : depuis le bas (par défaut), depuis la gauche ou depuis la droite. */
  from?: 'up' | 'left' | 'right';
  children: ReactNode;
}

/**
 * Fait apparaître son contenu : opacité de 0 à 1 et translation de 12 px (16 px sur l'axe
 * horizontal) vers la position finale, en 350 ms. L'animation ne se joue qu'une seule fois.
 * Si la réduction des animations est active, le contenu s'affiche immédiatement.
 */
export function AnimatedReveal({ delay = 0, play = true, instant = false, from = 'up', children }: AnimatedRevealProps) {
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

  const offset = from === 'up' ? REVEAL_OFFSET_PX : REVEAL_SIDE_OFFSET_PX;
  const start = from === 'left' ? -offset : offset;
  const translation = progress.interpolate({
    inputRange: [0, 1],
    outputRange: [from === 'up' ? offset : start, 0],
  });

  const transform =
    from === 'up' ? [{ translateY: translation }] : [{ translateX: translation }];

  return (
    <Animated.View style={{ opacity: progress, transform }}>
      {children}
    </Animated.View>
  );
}
