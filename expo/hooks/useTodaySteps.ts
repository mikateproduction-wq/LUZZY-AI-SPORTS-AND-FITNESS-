import { useEffect, useSyncExternalStore } from 'react';

import {
  getStepsSnapshot,
  getStepsWeek,
  getTodaySteps,
  releaseSteps,
  retainSteps,
  subscribeSteps,
  type StepsStatus,
} from '@/lib/stepService';
import type { StepWeek } from '@/lib/stepWeek';

export interface TodaySteps {
  steps: number;
  /** Pas de chaque jour de la semaine en cours, du lundi au dimanche. */
  week: StepWeek;
  status: StepsStatus;
}

/**
 * Pas du jour, mis à jour en direct. Tous les écrans partagent le même abonnement :
 * le capteur ne tourne qu'une fois, et s'arrête quand l'écran est démonté.
 */
export function useTodaySteps(): TodaySteps {
  useEffect(() => {
    retainSteps();
    return () => {
      releaseSteps();
    };
  }, []);

  const snapshot = useSyncExternalStore(subscribeSteps, getStepsSnapshot, getStepsSnapshot);

  return {
    steps: getTodaySteps(snapshot),
    week: getStepsWeek(snapshot),
    status: snapshot.status,
  };
}
