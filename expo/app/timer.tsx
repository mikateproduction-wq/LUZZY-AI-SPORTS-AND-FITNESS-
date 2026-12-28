import React, { useCallback, useMemo, useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Animated,
  type StyleProp,
  type TextStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { ArrowLeft, Play, Pause, RotateCcw, Timer as TimerIcon, Clock } from 'lucide-react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useActivity } from '@/contexts/ActivityContext';
import { logger } from '@/utils/logger';
import { formatClock, minutesToFlush, remainingMs } from '@/lib/timer';
import { useResponsive } from '@/hooks/useResponsive';
import { clamp } from '@/lib/responsive';
import { touchHitSlop } from '@/lib/a11y';
import { useReduceMotion } from '@/hooks/useReduceMotion';

type Mode = 'stopwatch' | 'timer';

const TICK_MS = 50;

const TIMER_DISPLAY_HORIZONTAL_PADDING = 20;
const TIMER_CIRCLE_BASE_SIZE = 280;

const PRESETS = [
  { seconds: 30, label: '30s' },
  { seconds: 60, label: '1m' },
  { seconds: 180, label: '3m' },
  { seconds: 300, label: '5m' },
  { seconds: 600, label: '10m' },
  { seconds: 900, label: '15m' },
] as const;

interface TimerPresetProps {
  seconds: number;
  label: string;
  selected: boolean;
  onSelect: (seconds: number) => void;
}

function TimerPreset({ seconds, label, selected, onSelect }: TimerPresetProps) {
  const { theme } = useTheme();
  return (
    <TouchableOpacity
      style={[
        styles.presetButton,
        {
          backgroundColor: theme.colors.surface,
          borderColor: selected ? theme.colors.primary : 'transparent',
        },
      ]}
      onPress={() => onSelect(seconds)}
      accessibilityRole="button"
      accessibilityState={{ selected }}
      hitSlop={touchHitSlop(40)}
    >
      <Text style={[styles.presetLabel, { color: selected ? theme.colors.primary : theme.colors.text }]}>
        {label}
      </Text>
    </TouchableOpacity>
  );
}

interface ClockTextProps {
  mode: Mode;
  /** Instant de départ, ou null à l'arrêt. */
  startedAt: number | null;
  /** Temps déjà écoulé avant ce départ. */
  baseMs: number;
  durationMs: number;
  style: StyleProp<TextStyle>;
}

/** Affichage du temps. Seul ce texte est redessiné à chaque battement, pas l'écran. */
function ClockText({ mode, startedAt, baseMs, durationMs, style }: ClockTextProps) {
  const [now, setNow] = useState<number>(() => Date.now());

  useEffect(() => {
    if (startedAt === null) return;
    const id = setInterval(() => setNow(Date.now()), TICK_MS);
    return () => clearInterval(id);
  }, [startedAt]);

  const elapsed = startedAt === null ? baseMs : baseMs + Math.max(0, now - startedAt);
  return <Text style={style}>{formatClock(mode === 'stopwatch' ? elapsed : remainingMs(durationMs, elapsed))}</Text>;
}

export default function TimerScreen() {
  const { theme } = useTheme();
  const layout = useResponsive();
  const circleMax = layout.breakpoint === 'compact' ? TIMER_CIRCLE_BASE_SIZE : 360;
  const circleSize = Math.round(
    Math.max(
      180,
      Math.min(
        circleMax,
        layout.width - TIMER_DISPLAY_HORIZONTAL_PADDING * 2,
        layout.height * 0.45,
      ),
    ),
  );
  const timerFontSize = Math.round(48 * clamp(circleSize / TIMER_CIRCLE_BASE_SIZE, 0.65, 1.25) * 2) / 2;
  const { t } = useLanguage();
  const router = useRouter();
  const { addExerciseMinutes } = useActivity();
  const [mode, setMode] = useState<Mode>('stopwatch');
  const [timerDuration, setTimerDuration] = useState<number>(60);
  const [baseMs, setBaseMs] = useState<number>(0);
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const isRunning = startedAt !== null;
  const reduceMotion = useReduceMotion();
  const loggedMsRef = useRef<number>(0);
  const [pulseAnim] = useState(() => new Animated.Value(1));
  const pulseLoopRef = useRef<Animated.CompositeAnimation | null>(null);

  const durationMs = useMemo(() => timerDuration * 1000, [timerDuration]);

  const elapsedAt = useCallback(
    (atMs: number): number => (startedAt === null ? baseMs : baseMs + (atMs - startedAt)),
    [baseMs, startedAt]
  );

  const flushToActivity = useCallback(
    (elapsedMs: number) => {
      const { minutes, nextLoggedMs } = minutesToFlush(loggedMsRef.current, elapsedMs);
      if (minutes <= 0) return;
      loggedMsRef.current = nextLoggedMs;
      logger.log('[Timer] logging exercise minutes', { minutes, mode });
      addExerciseMinutes(minutes);
    },
    [addExerciseMinutes, mode]
  );

  const stopPulse = useCallback(() => {
    pulseLoopRef.current?.stop();
    pulseLoopRef.current = null;
    pulseAnim.setValue(1);
  }, [pulseAnim]);

  const startPulse = useCallback(() => {
    if (reduceMotion) return;
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pulseAnim, { toValue: 1.05, duration: 1000, useNativeDriver: true }),
        Animated.timing(pulseAnim, { toValue: 1, duration: 1000, useNativeDriver: true }),
      ])
    );
    pulseLoopRef.current = loop;
    loop.start();
  }, [pulseAnim, reduceMotion]);

  const pauseAt = useCallback(
    (atMs: number) => {
      const elapsed = elapsedAt(atMs);
      setStartedAt(null);
      setBaseMs(elapsed);
      stopPulse();
      return elapsed;
    },
    [elapsedAt, stopPulse]
  );

  // Fin du compte à rebours : une seule échéance, au lieu d'un contrôle à chaque battement.
  useEffect(() => {
    if (startedAt === null || mode !== 'timer') return;
    const id = setTimeout(() => {
      const elapsed = pauseAt(Date.now());
      setBaseMs(durationMs);
      flushToActivity(Math.min(elapsed, durationMs));
    }, Math.max(0, durationMs - elapsedAt(Date.now())));
    return () => clearTimeout(id);
  }, [startedAt, mode, durationMs, elapsedAt, pauseAt, flushToActivity]);

  // Quitter l'écran pendant une session conserve les minutes déjà faites.
  const flushOnLeaveRef = useRef<() => void>(() => undefined);
  useEffect(() => {
    flushOnLeaveRef.current = () => {
      if (!isRunning) return;
      const elapsed = elapsedAt(Date.now());
      flushToActivity(mode === 'timer' ? Math.min(elapsed, durationMs) : elapsed);
    };
  }, [durationMs, elapsedAt, flushToActivity, isRunning, mode]);
  useEffect(() => () => flushOnLeaveRef.current(), []);

  useEffect(() => {
    return () => {
      pulseLoopRef.current?.stop();
    };
  }, []);

  const handleStart = () => {
    if (mode === 'timer' && baseMs >= durationMs) {
      loggedMsRef.current = 0;
      setBaseMs(0);
    }
    setStartedAt(Date.now());
    startPulse();
  };

  const handlePause = () => {
    const elapsed = pauseAt(Date.now());
    flushToActivity(elapsed);
  };

  const resetTo = (nextMode: Mode) => {
    const elapsed = isRunning ? pauseAt(Date.now()) : baseMs;
    flushToActivity(elapsed);
    setStartedAt(null);
    loggedMsRef.current = 0;
    stopPulse();
    setBaseMs(0);
    setMode(nextMode);
  };

  const handleReset = () => {
    resetTo(mode);
  };

  const handleModeChange = (newMode: Mode) => {
    resetTo(newMode);
  };

  const handlePreset = (seconds: number) => {
    if (isRunning) return;
    setTimerDuration(seconds);
    setBaseMs(0);
    loggedMsRef.current = 0;
  };

  const handleBack = () => {
    if (router.canGoBack()) {
      router.back();
    } else {
      router.navigate('/(tabs)');
    }
  };

  return (
    <View style={{ flex: 1 }}>
      <SafeAreaView style={[styles.container, { backgroundColor: theme.colors.background }]} edges={['top']}>
      <View style={styles.backRow}>
        <TouchableOpacity
          style={[styles.backButton, { backgroundColor: theme.colors.surface }]}
          onPress={handleBack}
          activeOpacity={0.7}
          accessibilityRole="button"
          accessibilityLabel={t('common.back')}
        >
          <ArrowLeft color={theme.colors.text} size={22} />
        </TouchableOpacity>
      </View>
      <View style={styles.header}>
        <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">{t('timer.title')}</Text>
      </View>

      <View style={styles.modeSelector}>
        <TouchableOpacity
          style={[
            styles.modeButton,
            {
              backgroundColor: mode === 'stopwatch' ? theme.colors.accent : theme.colors.surface,
            },
          ]}
          onPress={() => handleModeChange('stopwatch')}
          accessibilityRole="button"
          accessibilityState={{ selected: mode === 'stopwatch' }}
        >
          <Clock
            color={mode === 'stopwatch' ? theme.colors.onAccent : theme.colors.text}
            size={20}
          />
          <Text
            style={[
              styles.modeText,
              {
                color: mode === 'stopwatch' ? theme.colors.onAccent : theme.colors.text,
              },
            ]}
          >
            {t('timer.stopwatch')}
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[
            styles.modeButton,
            {
              backgroundColor: mode === 'timer' ? theme.colors.accent : theme.colors.surface,
            },
          ]}
          onPress={() => handleModeChange('timer')}
          accessibilityRole="button"
          accessibilityState={{ selected: mode === 'timer' }}
        >
          <TimerIcon
            color={mode === 'timer' ? theme.colors.onAccent : theme.colors.text}
            size={20}
          />
          <Text
            style={[
              styles.modeText,
              {
                color: mode === 'timer' ? theme.colors.onAccent : theme.colors.text,
              },
            ]}
          >
            {t('timer.countdown')}
          </Text>
        </TouchableOpacity>
      </View>

      {mode === 'timer' && !isRunning && (
        <View style={styles.presetsContainer}>
          <Text style={[styles.presetsTitle, { color: theme.colors.textSecondary }]}>
            {t('timer.presets')}
          </Text>
          <View style={styles.presetsGrid}>
            {PRESETS.map(({ seconds, label }) => (
              <TimerPreset
                key={seconds}
                seconds={seconds}
                label={label}
                selected={timerDuration === seconds}
                onSelect={handlePreset}
              />
            ))}
          </View>
        </View>
      )}

      <View style={styles.timerDisplay}>
        <Animated.View
          style={[
            styles.timerCircle,
            {
              width: circleSize,
              height: circleSize,
              borderRadius: circleSize / 2,
              backgroundColor: theme.colors.surface,
              transform: [{ scale: pulseAnim }],
            },
          ]}
        >
          <ClockText
            mode={mode}
            startedAt={startedAt}
            baseMs={baseMs}
            durationMs={durationMs}
            style={[styles.timerText, { fontSize: timerFontSize, color: theme.colors.text }]}
          />
          <Text style={[styles.timerLabel, { color: theme.colors.textSecondary }]}>
            {mode === 'stopwatch' ? t('timer.elapsed') : t('timer.remaining')}
          </Text>
        </Animated.View>
      </View>

      <View style={styles.controls}>
        <TouchableOpacity
          style={[styles.controlButton, { backgroundColor: theme.colors.surface }]}
          onPress={handleReset}
          accessibilityRole="button"
          accessibilityLabel={t('a11y.resetTimer')}
        >
          <RotateCcw color={theme.colors.text} size={24} />
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.mainButton, { backgroundColor: theme.colors.accent }]}
          onPress={isRunning ? handlePause : handleStart}
          accessibilityRole="button"
          accessibilityLabel={isRunning ? t('a11y.pauseTimer') : t('a11y.startTimer')}
        >
          {isRunning ? (
            <Pause color={theme.colors.onAccent} size={32} />
          ) : (
            <Play color={theme.colors.onAccent} size={32} />
          )}
        </TouchableOpacity>
      </View>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  backRow: {
    paddingHorizontal: 20,
    paddingTop: 8,
  },
  backButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
  },
  header: {
    paddingHorizontal: 20,
    paddingTop: 16,
    paddingBottom: 24,
  },
  title: {
    fontSize: 32,
    fontWeight: '700' as const,
  },
  modeSelector: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    marginBottom: 32,
    gap: 12,
  },
  modeButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    borderRadius: 16,
    gap: 8,
  },
  modeText: {
    fontSize: 16,
    fontWeight: '600' as const,
  },
  presetsContainer: {
    paddingHorizontal: 20,
    marginBottom: 32,
  },
  presetsTitle: {
    fontSize: 14,
    marginBottom: 12,
    fontWeight: '500' as const,
  },
  presetsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  presetButton: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 12,
    borderWidth: 2,
  },
  presetLabel: {
    fontSize: 14,
    fontWeight: '600' as const,
  },
  timerDisplay: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 20,
  },
  timerCircle: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  timerText: {
    fontSize: 48,
    fontWeight: '700' as const,
    marginBottom: 8,
  },
  timerLabel: {
    fontSize: 14,
  },
  controls: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingBottom: 40,
    gap: 24,
  },
  controlButton: {
    width: 64,
    height: 64,
    borderRadius: 32,
    justifyContent: 'center',
    alignItems: 'center',
  },
  mainButton: {
    width: 80,
    height: 80,
    borderRadius: 40,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
