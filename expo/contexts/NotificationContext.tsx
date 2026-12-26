import AsyncStorage from '@react-native-async-storage/async-storage';
import createContextHook from '@nkzw/create-context-hook';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Alert, AppState, Platform } from 'react-native';
import * as Notifications from 'expo-notifications';

import { reminderText } from '@/constants/notificationCopy';
import type { LanguageCode } from '@/constants/i18n';
import { useActivity } from '@/contexts/ActivityContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { lateReminderId, planReminders, reminderId } from '@/lib/reminderPlanner';
import { logger } from '@/utils/logger';

const NOTIF_STORAGE_KEY = '@luzzy_notifications_v2';
/** Canal Android des rappels : l'utilisateur peut le régler ou le couper dans les réglages du téléphone. */
const CHANNEL_ID = 'reminders';

export interface NotifPreferences {
  enabled: boolean;
  hour: number;
  minute: number;
}

const DEFAULT_PREFS: NotifPreferences = { enabled: false, hour: 9, minute: 0 };

/** Relit des préférences stockées (anciens formats inclus) sans faire confiance à leur contenu. */
function parsePrefs(raw: string): NotifPreferences {
  const parsed = JSON.parse(raw) as Partial<NotifPreferences> | null;
  const bounded = (value: unknown, max: number, fallback: number): number =>
    typeof value === 'number' && Number.isInteger(value) && value >= 0 && value <= max ? value : fallback;
  return {
    enabled: parsed?.enabled === true,
    hour: bounded(parsed?.hour, 23, DEFAULT_PREFS.hour),
    minute: bounded(parsed?.minute, 59, DEFAULT_PREFS.minute),
  };
}

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
    shouldShowBanner: true,
    shouldShowList: true,
  }),
});

interface SchedulePlan {
  prefs: NotifPreferences;
  language: LanguageCode;
  trainedToday: boolean;
  streakDays: number;
}

/** Replanifie les rappels et renvoie la date du prochain, ou null s'ils sont désactivés. */
async function applySchedule({ prefs, language, trainedToday, streakDays }: SchedulePlan): Promise<Date | null> {
  if (!prefs.enabled) {
    await Notifications.cancelAllScheduledNotificationsAsync();
    return null;
  }

  // Un rappel dont l'heure vient de passer peut encore être livré : seuls les autres sont remplacés.
  const lateId = lateReminderId({ now: new Date(), hour: prefs.hour, minute: prefs.minute, trainedToday });
  const scheduled = await Notifications.getAllScheduledNotificationsAsync();
  for (const { identifier } of scheduled) {
    if (identifier !== lateId) await Notifications.cancelScheduledNotificationAsync(identifier);
  }

  const reminders = planReminders({
    now: new Date(),
    hour: prefs.hour,
    minute: prefs.minute,
    trainedToday,
    streakDays,
  });
  for (const reminder of reminders) {
    const { title, body } = reminderText(language, reminder.kind, reminder.days);
    await Notifications.scheduleNotificationAsync({
      identifier: reminderId(reminder.date),
      content: { title, body, sound: true },
      trigger: {
        type: Notifications.SchedulableTriggerInputTypes.DATE,
        date: reminder.date,
        channelId: CHANNEL_ID,
      },
    });
  }
  logger.log('[Notifications] reminders scheduled', { count: reminders.length });
  return reminders[0]?.date ?? null;
}

export const [NotificationProvider, useNotifications] = createContextHook(() => {
  const { language, t } = useLanguage();
  const { today, streak, isLoading: isActivityLoading } = useActivity();
  const [prefs, setPrefs] = useState<NotifPreferences>(DEFAULT_PREFS);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [permissionGranted, setPermissionGranted] = useState<boolean>(false);
  const [permissionChecked, setPermissionChecked] = useState<boolean>(false);
  const [channelBlocked, setChannelBlocked] = useState<boolean>(false);
  const [nextReminder, setNextReminder] = useState<Date | null>(null);
  const [foregroundTick, setForegroundTick] = useState<number>(0);
  // File d'attente : deux replanifications simultanées créeraient des rappels en double.
  const queueRef = useRef<Promise<void>>(Promise.resolve());

  const checkPermission = useCallback(async () => {
    if (Platform.OS === 'web') return;
    try {
      const { status } = await Notifications.getPermissionsAsync();
      setPermissionGranted(status === 'granted');
      if (Platform.OS === 'android') {
        const channel = await Notifications.getNotificationChannelAsync(CHANNEL_ID);
        setChannelBlocked(channel?.importance === Notifications.AndroidImportance.NONE);
      }
    } catch (error) {
      logger.error('[Notifications] permission check error', error);
    } finally {
      setPermissionChecked(true);
    }
  }, []);

  const requestPermission = useCallback(async (): Promise<boolean> => {
    if (Platform.OS === 'web') return false;
    try {
      const { status } = await Notifications.requestPermissionsAsync();
      const granted = status === 'granted';
      setPermissionGranted(granted);
      return granted;
    } catch (error) {
      logger.error('[Notifications] permission request error', error);
      return false;
    }
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const saved = await AsyncStorage.getItem(NOTIF_STORAGE_KEY);
        if (saved) setPrefs(parsePrefs(saved));
      } catch (error) {
        logger.error('[Notifications] preferences loading error', error);
      } finally {
        setIsLoading(false);
      }
    })();
    void checkPermission();

    const subscription = AppState.addEventListener('change', (state) => {
      if (state !== 'active') return;
      void checkPermission();
      setForegroundTick((value) => value + 1);
    });
    return () => subscription.remove();
  }, [checkPermission]);

  // Le canal est créé avant toute planification ; le recréer ne fait que mettre à jour son nom.
  const channelName = t('settings.notifications');
  useEffect(() => {
    if (Platform.OS !== 'android') return;
    queueRef.current = queueRef.current
      .then(async () => {
        await Notifications.setNotificationChannelAsync(CHANNEL_ID, {
          name: channelName,
          importance: Notifications.AndroidImportance.HIGH,
        });
      })
      .catch((error) => logger.error('[Notifications] channel error', error));
  }, [channelName]);

  const trainedToday = today.exercisesCompleted > 0;

  // Replanifie quand l'heure, la langue, la série ou l'activité du jour changent.
  useEffect(() => {
    if (Platform.OS === 'web' || isLoading || isActivityLoading) return;
    if (prefs.enabled && !permissionGranted) return;
    const plan: SchedulePlan = { prefs, language, trainedToday, streakDays: streak };
    queueRef.current = queueRef.current
      .then(async () => setNextReminder(await applySchedule(plan)))
      .catch((error) => logger.error('[Notifications] scheduling error', error));
  }, [prefs, language, trainedToday, streak, isLoading, isActivityLoading, permissionGranted, foregroundTick]);

  const savePreferences = useCallback(async (next: NotifPreferences) => {
    setPrefs(next);
    try {
      await AsyncStorage.setItem(NOTIF_STORAGE_KEY, JSON.stringify(next));
    } catch (error) {
      logger.error('[Notifications] preferences saving error', error);
    }
  }, []);

  /** Active les rappels à l'heure donnée en demandant la permission ; false si elle est refusée. */
  const enableReminders = useCallback(
    async (hour: number, minute: number): Promise<boolean> => {
      if (!permissionGranted && !(await requestPermission())) {
        Alert.alert(t('notifications.permissionTitle'), t('notifications.permissionBody'), [
          { text: t('common.ok') },
        ]);
        return false;
      }
      await savePreferences({ enabled: true, hour, minute });
      return true;
    },
    [permissionGranted, requestPermission, savePreferences, t]
  );

  const toggleEnabled = useCallback(
    async (enabled: boolean): Promise<boolean> => {
      if (enabled) return enableReminders(prefs.hour, prefs.minute);
      await savePreferences({ ...prefs, enabled: false });
      return true;
    },
    [prefs, enableReminders, savePreferences]
  );

  const updateTime = useCallback(
    async (hour: number, minute: number) => {
      await savePreferences({ ...prefs, hour, minute });
    },
    [prefs, savePreferences]
  );

  /** Affiche tout de suite une notification, par le même canal que les rappels ; false si elle est impossible. */
  const sendTest = useCallback(async (): Promise<boolean> => {
    if (Platform.OS === 'web') return false;
    if (!permissionGranted && !(await requestPermission())) return false;
    try {
      const { title, body } = reminderText(language, 'start', 0);
      await queueRef.current;
      await Notifications.scheduleNotificationAsync({
        content: { title, body, sound: true },
        trigger: Platform.OS === 'android' ? { channelId: CHANNEL_ID } : null,
      });
      return true;
    } catch (error) {
      logger.error('[Notifications] test error', error);
      return false;
    }
  }, [language, permissionGranted, requestPermission]);

  /** Rappels activés dans l'app mais bloqués dans les réglages du téléphone. */
  const isBlocked = prefs.enabled && permissionChecked && (!permissionGranted || channelBlocked);

  return useMemo(
    () => ({ prefs, isLoading, permissionGranted, enableReminders, toggleEnabled, updateTime, requestPermission, sendTest, isBlocked, nextReminder }),
    [prefs, isLoading, permissionGranted, enableReminders, toggleEnabled, updateTime, requestPermission, sendTest, isBlocked, nextReminder]
  );
});
