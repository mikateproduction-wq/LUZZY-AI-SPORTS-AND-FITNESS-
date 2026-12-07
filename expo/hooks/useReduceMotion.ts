import { useEffect, useState } from 'react';
import { AccessibilityInfo } from 'react-native';

import { logger } from '@/utils/logger';

/**
 * Dernière valeur connue du réglage système. Un composant monté après la première
 * lecture démarre directement avec la bonne valeur, sans animation parasite.
 */
let cachedReduceMotion: boolean | null = null;

/**
 * Vrai quand l'utilisateur a demandé de réduire les animations (réglage système).
 * Le réglage est relu à l'ouverture et suivi en direct pendant que l'écran est monté.
 */
export function useReduceMotion(): boolean {
  const [reduceMotion, setReduceMotion] = useState<boolean>(() => cachedReduceMotion ?? false);

  useEffect(() => {
    let active = true;

    AccessibilityInfo.isReduceMotionEnabled()
      .then((enabled) => {
        cachedReduceMotion = enabled;
        if (active) setReduceMotion(enabled);
      })
      .catch((error: unknown) => {
        logger.error('[useReduceMotion] lecture du réglage impossible', error);
      });

    const subscription = AccessibilityInfo.addEventListener('reduceMotionChanged', (enabled) => {
      cachedReduceMotion = enabled;
      setReduceMotion(enabled);
    });

    return () => {
      active = false;
      subscription.remove();
    };
  }, []);

  return reduceMotion;
}
