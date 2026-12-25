import AsyncStorage from '@react-native-async-storage/async-storage';
import { AppState, Platform, type NativeEventSubscription } from 'react-native';

import {
  applyRawReading,
  applyRecordedTotal,
  beginSession,
  emptyTally,
  localDateKey,
  parseStoredTally,
  stepsForDate,
  type StepTally,
} from '@/lib/stepTally';
import { logger } from '@/utils/logger';

/**
 * Service unique du podomètre. Un seul abonnement au capteur est actif,
 * quel que soit le nombre d'écrans qui affichent les pas (accueil, activité).
 * Le total du jour est persisté, pour survivre au redémarrage de l'app.
 *
 * Deux sources :
 *   - l'historique du système, qui compte même application fermée
 *     (iOS : CoreMotion ; Android : « Recording API » des services Google Play) ;
 *   - le capteur en direct, uniquement au premier plan, pour un affichage immédiat.
 */

const STORAGE_KEY = '@luzzy/steps_today';
const PERSIST_THROTTLE_MS = 5000;
/** Relecture de l'historique du système tant que les pas sont affichés. */
const REFRESH_INTERVAL_MS = 10_000;

export type StepsStatus = 'idle' | 'loading' | 'ready' | 'unavailable' | 'denied';

export interface StepsSnapshot {
  status: StepsStatus;
  tally: StepTally;
}

type Listener = () => void;
type Subscription = { remove: () => void };

const listeners = new Set<Listener>();
let snapshot: StepsSnapshot = {
  status: 'idle',
  tally: emptyTally(localDateKey(new Date())),
};
let retainCount = 0;
let subscription: Subscription | null = null;
let startToken = 0;
let hydrated = false;
let persistTimer: ReturnType<typeof setTimeout> | null = null;
let pendingPersist = false;
let refreshTimer: ReturnType<typeof setInterval> | null = null;
let appStateSubscription: NativeEventSubscription | null = null;

function publish(next: Partial<StepsSnapshot>): void {
  snapshot = { ...snapshot, ...next };
  listeners.forEach((listener) => listener());
}

function todayKey(): string {
  return localDateKey(new Date());
}

async function writeTally(tally: StepTally): Promise<void> {
  try {
    await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(tally));
  } catch (error) {
    logger.warn('[Steps] persist failed', error);
  }
}

function flushPersist(): void {
  if (persistTimer) {
    clearTimeout(persistTimer);
    persistTimer = null;
  }
  if (pendingPersist) {
    pendingPersist = false;
    void writeTally(snapshot.tally);
  }
}

/** Écriture limitée : au plus une fois toutes les PERSIST_THROTTLE_MS pendant la marche. */
function schedulePersist(): void {
  pendingPersist = true;
  if (persistTimer) return;
  persistTimer = setTimeout(() => {
    persistTimer = null;
    flushPersist();
  }, PERSIST_THROTTLE_MS);
}

async function hydrate(): Promise<void> {
  if (hydrated) return;
  hydrated = true;
  try {
    const raw = await AsyncStorage.getItem(STORAGE_KEY);
    const parsed = raw ? parseStoredTally(JSON.parse(raw)) : null;
    if (parsed && parsed.date === todayKey()) {
      publish({ tally: { ...parsed, lastRaw: 0 } });
    }
  } catch (error) {
    logger.warn('[Steps] hydrate failed', error);
  }
}

function startOfToday(): Date {
  const start = new Date();
  start.setHours(0, 0, 0, 0);
  return start;
}

/**
 * Android : demande aux services Google Play d'enregistrer les pas en arrière-plan.
 * Faux si c'est impossible (services absents ou anciens, ancienne version de l'app) :
 * seul le comptage au premier plan reste alors disponible.
 */
async function subscribeBackgroundRecording(): Promise<boolean> {
  if (Platform.OS !== 'android') return true;
  try {
    const recording = await import('react-native-recording-api');
    const result = await recording.subscribe();
    if (result !== 'ready') logger.warn('[Steps] background recording unavailable', { result });
    return result === 'ready';
  } catch (error) {
    logger.warn('[Steps] background recording failed', error);
    return false;
  }
}

/** Total du jour connu du système, ou null s'il n'est pas lisible. */
async function readRecordedToday(): Promise<number | null> {
  try {
    if (Platform.OS === 'android') {
      const recording = await import('react-native-recording-api');
      const buckets = await recording.readSteps({ startTime: startOfToday() });
      return buckets.reduce((total, bucket) => total + bucket.steps, 0);
    }
    const { Pedometer } = await import('expo-sensors');
    const result = await Pedometer.getStepCountAsync(startOfToday(), new Date());
    return result ? result.steps : null;
  } catch (error) {
    logger.warn('[Steps] recorded total unavailable', error);
    return null;
  }
}

async function refreshRecorded(token: number): Promise<void> {
  const total = await readRecordedToday();
  if (token !== startToken || total === null) return;
  const tally = applyRecordedTotal(snapshot.tally, total, todayKey());
  if (tally !== snapshot.tally) {
    publish({ tally });
    schedulePersist();
  }
}

function removeLiveSubscription(): void {
  if (subscription) {
    subscription.remove();
    subscription = null;
  }
}

/**
 * Nouvel abonnement au capteur. Il est recréé à chaque retour au premier plan, pour que les pas
 * marchés entre-temps viennent uniquement de l'historique et ne soient pas comptés deux fois.
 */
async function watchLive(token: number): Promise<void> {
  const { Pedometer } = await import('expo-sensors');
  if (token !== startToken) return;
  removeLiveSubscription();
  publish({ tally: beginSession(snapshot.tally, todayKey(), null) });
  subscription = Pedometer.watchStepCount((result) => {
    publish({ tally: applyRawReading(snapshot.tally, result.steps, todayKey()) });
    schedulePersist();
  });
}

function stopForeground(): void {
  removeLiveSubscription();
  if (refreshTimer) {
    clearInterval(refreshTimer);
    refreshTimer = null;
  }
  flushPersist();
}

async function startForeground(token: number): Promise<void> {
  await refreshRecorded(token);
  if (token !== startToken) return;
  await watchLive(token);
  if (token !== startToken) return;
  if (!refreshTimer) {
    refreshTimer = setInterval(() => void refreshRecorded(token), REFRESH_INTERVAL_MS);
  }
}

async function start(): Promise<void> {
  const token = ++startToken;

  if (Platform.OS === 'web') {
    publish({ status: 'unavailable' });
    return;
  }

  publish({ status: 'loading' });
  await hydrate();

  try {
    const { Pedometer } = await import('expo-sensors');
    const available = await Pedometer.isAvailableAsync();
    if (token !== startToken) return;
    if (!available) {
      publish({ status: 'unavailable' });
      return;
    }

    const permission = await Pedometer.requestPermissionsAsync();
    if (token !== startToken) return;
    if (!permission.granted) {
      publish({ status: 'denied' });
      return;
    }

    await subscribeBackgroundRecording();
    if (token !== startToken) return;

    await startForeground(token);
    if (token !== startToken) return;

    appStateSubscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') {
        void startForeground(token).catch((error) => logger.warn('[Steps] resume failed', error));
      } else if (state === 'background') {
        stopForeground();
      }
    });

    publish({ status: 'ready' });
    logger.log('[Steps] Live subscription started');
  } catch (error) {
    logger.warn('[Steps] start failed', error);
    if (token === startToken) {
      publish({ status: 'unavailable' });
    }
  }
}

function stop(): void {
  startToken++;
  appStateSubscription?.remove();
  appStateSubscription = null;
  stopForeground();
}

/** Un écran qui affiche les pas s'abonne. Le capteur démarre au premier abonné. */
export function retainSteps(): void {
  retainCount++;
  if (retainCount === 1) {
    void start();
  }
}

/** Un écran se désabonne. Le capteur s'arrête quand plus aucun écran ne l'utilise. */
export function releaseSteps(): void {
  retainCount = Math.max(0, retainCount - 1);
  if (retainCount === 0) {
    stop();
  }
}

export function subscribeSteps(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function getStepsSnapshot(): StepsSnapshot {
  return snapshot;
}

/** Total du jour en cours, zéro si le cumul concerne un autre jour. */
export function getTodaySteps(current: StepsSnapshot): number {
  return stepsForDate(current.tally, todayKey());
}
