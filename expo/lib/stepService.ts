import AsyncStorage from '@react-native-async-storage/async-storage';
import { AppState, Platform, type AppStateStatus, type NativeEventSubscription } from 'react-native';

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
import {
  currentWeek,
  dayOfWeekStart,
  emptyWeek,
  parseStoredWeek,
  recordDay,
  weekdayIndex,
  type StepWeek,
} from '@/lib/stepWeek';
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
const WEEK_STORAGE_KEY = '@luzzy/steps_week';
const PERSIST_THROTTLE_MS = 5000;
/** Relecture de l'historique du système tant que les pas sont affichés. */
const REFRESH_INTERVAL_MS = 10_000;

export type StepsStatus = 'idle' | 'loading' | 'ready' | 'unavailable' | 'denied';

export interface StepsSnapshot {
  status: StepsStatus;
  tally: StepTally;
  week: StepWeek;
}

type Listener = () => void;
type Subscription = { remove: () => void };

const listeners = new Set<Listener>();
let snapshot: StepsSnapshot = {
  status: 'idle',
  tally: emptyTally(localDateKey(new Date())),
  week: emptyWeek(new Date()),
};
let retainCount = 0;
let subscription: Subscription | null = null;
let startToken = 0;
let hydrated = false;
let persistTimer: ReturnType<typeof setTimeout> | null = null;
let pendingPersist = false;
let refreshTimer: ReturnType<typeof setInterval> | null = null;
let appStateSubscription: NativeEventSubscription | null = null;
/** Jour pour lequel les jours précédents de la semaine ont déjà été relus. */
let pastDaysReadOn: string | null = null;

function publish(next: Partial<StepsSnapshot>): void {
  const merged = { ...snapshot, ...next };
  // Le total du jour alimente aussi le diagramme de la semaine.
  const week = recordDay(merged.week, merged.tally.date, merged.tally.steps, new Date());
  snapshot = { ...merged, week };
  listeners.forEach((listener) => listener());
}

function todayKey(): string {
  return localDateKey(new Date());
}

async function writeSnapshot({ tally, week }: StepsSnapshot): Promise<void> {
  try {
    await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(tally));
    await AsyncStorage.setItem(WEEK_STORAGE_KEY, JSON.stringify(week));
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
    void writeSnapshot(snapshot);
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
    const rawWeek = await AsyncStorage.getItem(WEEK_STORAGE_KEY);
    const week = rawWeek ? parseStoredWeek(JSON.parse(rawWeek)) : null;
    if (week) publish({ week });
  } catch (error) {
    logger.warn('[Steps] week hydrate failed', error);
  }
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

/** Pas enregistrés par le système entre deux instants, ou null s'ils ne sont pas lisibles. */
async function readRecorded(startTime: Date, endTime: Date): Promise<number | null> {
  try {
    if (Platform.OS === 'android') {
      const recording = await import('react-native-recording-api');
      const buckets = await recording.readSteps({ startTime, endTime });
      return buckets.reduce((total, bucket) => total + bucket.steps, 0);
    }
    const { Pedometer } = await import('expo-sensors');
    const result = await Pedometer.getStepCountAsync(startTime, endTime);
    return result ? result.steps : null;
  } catch (error) {
    logger.warn('[Steps] recorded total unavailable', error);
    return null;
  }
}

/** Relit, à chaque retour dans l'app, les jours précédents de la semaine, y compris ceux où l'app n'a pas été ouverte. */
async function refreshPastDays(token: number, now: Date): Promise<void> {
  const today = localDateKey(now);
  if (pastDaysReadOn === today) return;
  pastDaysReadOn = today;

  for (let index = 0; index < weekdayIndex(now); index++) {
    const start = dayOfWeekStart(now, index);
    const total = await readRecorded(start, dayOfWeekStart(now, index + 1));
    if (token !== startToken) {
      pastDaysReadOn = null;
      return;
    }
    if (total === null) continue;
    publish({ week: recordDay(snapshot.week, localDateKey(start), total, now) });
    schedulePersist();
  }
}

async function refreshRecorded(token: number): Promise<void> {
  const now = new Date();
  const total = await readRecorded(dayOfWeekStart(now, weekdayIndex(now)), now);
  if (token !== startToken) return;
  if (total !== null) {
    const tally = applyRecordedTotal(snapshot.tally, total, localDateKey(now));
    if (tally !== snapshot.tally) {
      publish({ tally });
      schedulePersist();
    }
  }
  await refreshPastDays(token, now);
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
  pastDaysReadOn = null;
  if (refreshTimer) {
    clearInterval(refreshTimer);
    refreshTimer = null;
  }
  flushPersist();
}

async function startForeground(token: number): Promise<void> {
  // Redemandé à chaque retour : sans effet si l'enregistrement est actif, et le rétablit s'il a été perdu.
  await subscribeBackgroundRecording();
  if (token !== startToken) return;
  await refreshRecorded(token);
  if (token !== startToken) return;
  await watchLive(token);
  if (token !== startToken) return;
  if (!refreshTimer) {
    refreshTimer = setInterval(() => void refreshRecorded(token), REFRESH_INTERVAL_MS);
  }
}

/** Autorisation accordée entre-temps dans les réglages du téléphone : le compteur redémarre sans relancer l'app. */
async function restartIfAllowed(): Promise<void> {
  const token = startToken;
  const { Pedometer } = await import('expo-sensors');
  const permission = await Pedometer.getPermissionsAsync();
  if (token === startToken && permission.granted) await start();
}

function handleAppState(state: AppStateStatus): void {
  if (state === 'background') {
    stopForeground();
    return;
  }
  if (state !== 'active') return;
  if (snapshot.status === 'ready') {
    startForeground(startToken).catch((error) => logger.warn('[Steps] resume failed', error));
  } else if (snapshot.status === 'denied' || snapshot.status === 'unavailable') {
    restartIfAllowed().catch((error) => logger.warn('[Steps] restart failed', error));
  }
}

async function start(): Promise<void> {
  const token = ++startToken;

  if (Platform.OS === 'web') {
    publish({ status: 'unavailable' });
    return;
  }

  if (!appStateSubscription) {
    appStateSubscription = AppState.addEventListener('change', handleAppState);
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

    await startForeground(token);
    if (token !== startToken) return;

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

/** Semaine en cours, vide si les données concernent une semaine passée. */
export function getStepsWeek(current: StepsSnapshot): StepWeek {
  return currentWeek(current.week, new Date());
}

/** Efface les pas gardés par l'app (déconnexion ou suppression du compte). */
export async function clearStoredSteps(): Promise<void> {
  if (persistTimer) {
    clearTimeout(persistTimer);
    persistTimer = null;
  }
  pendingPersist = false;
  snapshot = { ...snapshot, tally: { ...emptyTally(todayKey()), lastRaw: snapshot.tally.lastRaw }, week: emptyWeek(new Date()) };
  listeners.forEach((listener) => listener());
  await AsyncStorage.removeItem(STORAGE_KEY);
  await AsyncStorage.removeItem(WEEK_STORAGE_KEY);
}
