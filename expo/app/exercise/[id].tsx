import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Image,
  Animated,
  AppState,
  Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLocalSearchParams, router } from 'expo-router';
import {
  ArrowLeft,
  Clock,
  Flame,
  Target,
  Play,
  Pause,
  RotateCcw,
} from 'lucide-react-native';

import { getExerciseById } from '@/data/exercises';
import { useTheme } from '@/contexts/ThemeContext';
import { useActivity } from '@/contexts/ActivityContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { getExerciseTranslation } from '@/data/exerciseTranslations';
import { touchHitSlop } from '@/lib/a11y';
import Exercise3DAnimation from '@/components/Exercise3DAnimation';
import { AnimatedReveal } from '@/components/AnimatedReveal';
import { Confetti } from '@/components/Confetti';
import { ProgressRing } from '@/components/ProgressRing';
import { BounceOnChange } from '@/components/BounceOnChange';
import { FavoriteButton } from '@/components/FavoriteButton';
import { useSnackbar } from '@/components/SnackbarProvider';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { MOTION } from '@/lib/motion';
import { SessionSummaryCard, type SessionResult } from '@/components/SessionSummaryCard';
import { clampWeeklyGoal, weeklySessionCount } from '@/lib/plan';
import { compareWithHistory, computeSessionXp } from '@/lib/sessionSummary';
import { pullExerciseHistory } from '@/lib/supabaseSync';
import { getAuthUserId } from '@/lib/supabase';
import * as Haptics from 'expo-haptics';
import { logger } from '@/utils/logger';
import { useResponsive } from '@/hooks/useResponsive';
import type { Key as TranslationKey } from '@/constants/i18n';
import type { FitnessLevel } from '@/types/fitness';

const HISTORY_LIMIT = 50;
const HERO_ASPECT_RATIO = 0.65;
const HERO_MAX_HEIGHT = 480;

const DIFFICULTY_KEYS: Record<FitnessLevel, TranslationKey> = {
  beginner: 'profile.fitnessLevel.beginner',
  intermediate: 'profile.fitnessLevel.intermediate',
  expert: 'profile.fitnessLevel.expert',
};

type TimerState = 'idle' | 'running' | 'paused' | 'done';

export default function ExerciseDetailScreen() {
  const { theme } = useTheme();
  const layout = useResponsive();
  const frameWidth = layout.contentMaxWidth ? Math.min(layout.width, layout.contentMaxWidth) : layout.width;
  const heroHeight = Math.min(frameWidth * HERO_ASPECT_RATIO, HERO_MAX_HEIGHT);
  const { addExerciseSession, today, month } = useActivity();
  const { completeSession, syncSessions, profile } = useProfile();
  const { language, t } = useLanguage();
  const { id } = useLocalSearchParams();
  const exercise = getExerciseById(id as string);
  const [result, setResult] = useState<SessionResult | null>(null);

  const translation = exercise ? getExerciseTranslation(exercise.id, language) : null;
  const displayName = translation?.name ?? exercise?.name ?? '';
  const displayDescription = translation?.description ?? exercise?.description ?? '';
  const displayInstructions = translation?.instructions ?? exercise?.instructions ?? [];
  const displayMuscles = translation?.targetMuscles ?? exercise?.targetMuscles ?? [];

  const totalSeconds = (exercise?.duration ?? 0) * 60;
  const [timerState, setTimerState] = useState<TimerState>('idle');
  const [secondsLeft, setSecondsLeft] = useState(totalSeconds);
  // Heure de fin réelle : le décompte reste juste écran verrouillé ou app en arrière-plan.
  const endsAtRef = useRef<number>(0);
  const { show: showSnackbar } = useSnackbar();
  const [pulseAnim] = useState(() => new Animated.Value(1));

  useEffect(() => {
    if (exercise) setSecondsLeft(exercise.duration * 60);
  }, [exercise]);

  useEffect(() => {
    if (timerState !== 'running') return;
    const tick = () => {
      const left = Math.max(0, Math.ceil((endsAtRef.current - Date.now()) / 1000));
      setSecondsLeft(left);
      if (left === 0) setTimerState('done');
    };
    const interval = setInterval(tick, 250);
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') tick();
    });
    return () => {
      clearInterval(interval);
      subscription.remove();
    };
  }, [timerState]);

  const reduceMotion = useReduceMotion();

  useEffect(() => {
    if (timerState !== 'running' || reduceMotion) return;
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pulseAnim, { toValue: 1.05, duration: 500, useNativeDriver: true }),
        Animated.timing(pulseAnim, { toValue: 1, duration: 500, useNativeDriver: true }),
      ])
    );
    loop.start();
    return () => {
      loop.stop();
      pulseAnim.setValue(1);
    };
  }, [timerState, pulseAnim, reduceMotion]);

  const [flashOpacity] = useState(() => new Animated.Value(0));
  const [confettiTick, setConfettiTick] = useState<number>(0);

  /** Lit l'historique avant d'envoyer la séance, pour comparer avec la précédente. */
  const recordSession = async (exerciseKey: string, xpGained: number) => {
    const sessionId = await completeSession(exerciseKey, xpGained, endsAtRef.current);
    let comparison: SessionResult['comparison'] = null;
    try {
      const userId = await getAuthUserId();
      if (userId) {
        const history = await pullExerciseHistory(userId, exerciseKey, HISTORY_LIMIT);
        if (history.data) comparison = compareWithHistory(history.data, new Date(), HISTORY_LIMIT);
      }
    } catch (error) {
      logger.error('[ExerciseDetail] historique indisponible', error);
    }
    const gains = await syncSessions();
    const credited = sessionId ? gains?.get(sessionId) : undefined;
    setResult((current) => (current ? { ...current, xp: credited ?? current.xp, comparison } : current));
  };

  const handleComplete = () => {
    if (!exercise) return;
    logger.log('[ExerciseDetail] complete');
    addExerciseSession(exercise.duration, exercise.caloriesBurn);
    const xpGained = computeSessionXp(exercise.duration, exercise.caloriesBurn);
    const weekGoal = clampWeeklyGoal(profile?.weeklyGoal);
    const weekDone = weeklySessionCount(month, today.dateKey) + 1;
    setResult({
      xp: xpGained,
      duration: exercise.duration,
      calories: exercise.caloriesBurn,
      weekDone,
      weekGoal,
      comparison: undefined,
    });
    if (Platform.OS !== 'web') {
      void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    }
    if (!reduceMotion) {
      flashOpacity.setValue(0.2);
      Animated.timing(flashOpacity, { toValue: 0, duration: MOTION.slow + 50, useNativeDriver: true }).start();
    }
    // Célébration plein écran réservée à un vrai jalon : l'objectif de la semaine tout juste atteint.
    if (weekDone === weekGoal) setConfettiTick((value) => value + 1);
    void recordSession(exercise.id, xpGained);
    showSnackbar(t('exercise.completedTitle'), 'success');
  };

  useEffect(() => {
    if (timerState === 'done') { handleComplete(); }
  }, [timerState]); // eslint-disable-line react-hooks/exhaustive-deps

  const startTimer = () => {
    endsAtRef.current = Date.now() + secondsLeft * 1000;
    setTimerState('running');
  };

  const pauseTimer = () => {
    setTimerState('paused');
  };

  const resetTimer = () => {
    setTimerState('idle');
    setSecondsLeft(totalSeconds);
    setResult(null);
  };

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = s % 60;
    return `${m.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`;
  };

  const getTimerColor = () => {
    if (timerState === 'done') return theme.colors.success;
    const ratio = totalSeconds > 0 ? secondsLeft / totalSeconds : 1;
    if (ratio > 0.5) return theme.colors.primary;
    if (ratio > 0.2) return theme.colors.warning;
    return theme.colors.error;
  };

  if (!exercise) {
    return (
      <View style={{ flex: 1 }}>
        <SafeAreaView style={[styles.container, { backgroundColor: theme.colors.background }]}>
          <Text style={[styles.errorText, { color: theme.colors.text }]}>
            {t('exercise.notFound')}
          </Text>
        </SafeAreaView>
      </View>
    );
  }

  return (
    <View style={{ flex: 1 }}>
      <SafeAreaView
        style={[styles.container, { backgroundColor: theme.colors.background }]}
        edges={['top']}
      >
        <View style={styles.header}>
          <TouchableOpacity
            style={[styles.backButton, { backgroundColor: theme.colors.surface }]}
            onPress={() => router.back()}
            hitSlop={touchHitSlop(40)}
            accessibilityRole="button"
            accessibilityLabel={t('common.back')}
          >
            <ArrowLeft color={theme.colors.text} size={24} />
          </TouchableOpacity>
          <Text style={[styles.headerTitle, { color: theme.colors.text }]} accessibilityRole="header">
            {t('exercise.details')}
          </Text>
          <View style={styles.headerSpacer}>
            <FavoriteButton exerciseKey={exercise.id} size={22} />
          </View>
        </View>

        <ScrollView
          style={styles.scrollView}
          contentContainerStyle={styles.content}
          showsVerticalScrollIndicator={false}
        >
          <AnimatedReveal>
          <View style={[styles.imageContainer, { width: frameWidth, height: heroHeight }]}>
            <Image
              source={{ uri: exercise.imageUrl }}
              accessibilityLabel={t('a11y.exerciseImage', { name: displayName })}
              style={styles.exerciseImage}
              resizeMode="cover"
            />
            <View style={[styles.imageOverlay, { backgroundColor: 'rgba(0,0,0,0.35)' }]}>
              <View style={[styles.durationBadge, { backgroundColor: theme.colors.accent }]}>
                <Clock color={theme.colors.onAccent} size={14} />
                <Text style={[styles.durationBadgeText, { color: theme.colors.onAccent }]}>{exercise.duration} min</Text>
              </View>
            </View>
          </View>
          </AnimatedReveal>

          <View style={styles.infoSection}>
            <View style={styles.titleRow}>
              <Text style={[styles.exerciseName, { color: theme.colors.text }]}>
                {displayName}
              </Text>
              <View
                style={[
                  styles.difficultyBadge,
                  {
                    backgroundColor:
                      exercise.difficulty === 'beginner'
                        ? theme.colors.success + '20'
                        : exercise.difficulty === 'intermediate'
                        ? theme.colors.warning + '20'
                        : theme.colors.error + '20',
                  },
                ]}
              >
                <Text
                  style={[
                    styles.difficultyText,
                    {
                      color:
                        exercise.difficulty === 'beginner'
                          ? theme.colors.success
                          : exercise.difficulty === 'intermediate'
                          ? theme.colors.warning
                          : theme.colors.error,
                    },
                  ]}
                >
                  {t(DIFFICULTY_KEYS[exercise.difficulty])}
                </Text>
              </View>
            </View>

            <Text style={[styles.categoryText, { color: theme.colors.textSecondary }]}>
              {exercise.category.toUpperCase()}
            </Text>

            <Text style={[styles.description, { color: theme.colors.textSecondary }]}>
              {displayDescription}
            </Text>

            <View style={styles.statsContainer}>
              <View style={[styles.statCard, { backgroundColor: theme.colors.surface }]}>
                <Clock color={theme.colors.primary} size={24} />
                <Text style={[styles.statValue, { color: theme.colors.text }]}>
                  {exercise.duration}m
                </Text>
                <Text style={[styles.statLabel, { color: theme.colors.textSecondary }]}>
                  {t('exercise.duration')}
                </Text>
              </View>

              <View style={[styles.statCard, { backgroundColor: theme.colors.surface }]}>
                <Flame color={theme.colors.error} size={24} />
                <Text style={[styles.statValue, { color: theme.colors.text }]}>
                  {exercise.caloriesBurn}
                </Text>
                <Text style={[styles.statLabel, { color: theme.colors.textSecondary }]}>
                  {t('activity.calories')}
                </Text>
              </View>

              <View style={[styles.statCard, { backgroundColor: theme.colors.surface }]}>
                <Target color={theme.colors.success} size={24} />
                <Text style={[styles.statValue, { color: theme.colors.text }]}>
                  {displayMuscles.length}
                </Text>
                <Text style={[styles.statLabel, { color: theme.colors.textSecondary }]}>
                  {t('exercise.muscles')}
                </Text>
              </View>
            </View>

            {/* ── TIMER SECTION ── */}
            <View style={[styles.timerCard, { backgroundColor: theme.colors.surface }]}>
              <Text style={[styles.timerLabel, { color: theme.colors.textSecondary }]}>
                {t('exercise.timer')}
              </Text>

              <View style={styles.timerRing}>
                <ProgressRing
                  progress={totalSeconds > 0 ? secondsLeft / totalSeconds : 0}
                  size={200}
                  strokeWidth={8}
                  color={getTimerColor()}
                  trackColor={theme.colors.border}
                />
                <View style={styles.timerCenter}>
                  <BounceOnChange
                    trigger={timerState === 'running' && secondsLeft <= 5 ? secondsLeft : 0}
                    scale={1.05}
                  >
                    <Animated.Text
                      style={[
                        styles.timerDisplay,
                        timerState === 'done' && styles.timerDisplayDone,
                        { color: getTimerColor(), transform: [{ scale: pulseAnim }] },
                      ]}
                    >
                      {timerState === 'done' ? `✓ ${t('exercise.done')}` : formatTime(secondsLeft)}
                    </Animated.Text>
                  </BounceOnChange>
                </View>
              </View>

              <View style={styles.timerButtons}>
                {timerState === 'idle' || timerState === 'done' ? (
                  <TouchableOpacity
                    style={[styles.timerBtn, { backgroundColor: theme.colors.accent }]}
                    onPress={timerState === 'done' ? resetTimer : startTimer}
                    accessibilityRole="button"
                  >
                    <AnimatedReveal key={`icon-${timerState}`} from="left">
                      {timerState === 'done' ? (
                        <RotateCcw color={theme.colors.onAccent} size={20} />
                      ) : (
                        <Play color={theme.colors.onAccent} size={20} fill={theme.colors.onAccent} />
                      )}
                    </AnimatedReveal>
                    <AnimatedReveal key={timerState} from="left">
                      <Text style={[styles.timerBtnText, { color: theme.colors.onAccent }]}>
                        {timerState === 'done' ? t('exercise.restart') : t('exercise.start')}
                      </Text>
                    </AnimatedReveal>
                  </TouchableOpacity>
                ) : (
                  <>
                    <TouchableOpacity
                      style={[styles.timerBtn, { backgroundColor: theme.colors.warning, flex: 1 }]}
                      onPress={pauseTimer}
                      accessibilityRole="button"
                    >
                      <Pause color={theme.colors.onStatus} size={20} fill={theme.colors.onStatus} />
                      <Text style={[styles.timerBtnText, { color: theme.colors.onStatus }]}>{t('exercise.pause')}</Text>
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={[styles.timerBtnSmall, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}
                      onPress={resetTimer}
                      accessibilityRole="button"
                      accessibilityLabel={t('a11y.resetTimer')}
                    >
                      <RotateCcw color={theme.colors.text} size={18} />
                    </TouchableOpacity>
                  </>
                )}
                {timerState === 'paused' && (
                  <TouchableOpacity
                    style={[styles.timerBtn, { backgroundColor: theme.colors.accent, flex: 1 }]}
                    onPress={startTimer}
                    accessibilityRole="button"
                  >
                    <Play color={theme.colors.onAccent} size={20} fill={theme.colors.onAccent} />
                    <Text style={[styles.timerBtnText, { color: theme.colors.onAccent }]}>{t('exercise.resume')}</Text>
                  </TouchableOpacity>
                )}
              </View>
            </View>

            {result && <SessionSummaryCard result={result} />}

            <View style={[styles.diagramSection, { backgroundColor: theme.colors.surface }]}>
              <Text style={[styles.sectionTitle, { color: theme.colors.text }]}>
                {t('exercise.demo')}
              </Text>
              <View style={styles.diagramContainer}>
                <Exercise3DAnimation exerciseId={exercise.id} />
              </View>
            </View>

            <View style={styles.section}>
              <Text style={[styles.sectionTitle, { color: theme.colors.text }]}>
                {t('exercise.targetMuscles')}
              </Text>
              <View style={styles.musclesContainer}>
                {displayMuscles.map((muscle, index) => (
                  <View
                    key={index}
                    style={[styles.muscleTag, { backgroundColor: theme.colors.primary + '20' }]}
                  >
                    <Text style={[styles.muscleText, { color: theme.colors.primary }]}>
                      {muscle}
                    </Text>
                  </View>
                ))}
              </View>
            </View>

            <View style={styles.section}>
              <Text style={[styles.sectionTitle, { color: theme.colors.text }]}>
                {t('exercise.instructions')}
              </Text>
              <View style={styles.instructionsContainer}>
                {displayInstructions.map((instruction, index) => (
                  <View key={index} style={styles.instructionItem}>
                    <View
                      style={[
                        styles.instructionNumber,
                        { backgroundColor: theme.colors.primary + '20' },
                      ]}
                    >
                      <Text style={[styles.instructionNumberText, { color: theme.colors.primary }]}>
                        {index + 1}
                      </Text>
                    </View>
                    <Text style={[styles.instructionText, { color: theme.colors.text }]}>
                      {instruction}
                    </Text>
                  </View>
                ))}
              </View>
            </View>
          </View>
        </ScrollView>
        <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: theme.colors.success, opacity: flashOpacity }]} />
        <Confetti trigger={confettiTick} />
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingVertical: 12,
  },
  backButton: {
    width: 40, height: 40, borderRadius: 20,
    justifyContent: 'center', alignItems: 'center',
    shadowColor: '#000', shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1, shadowRadius: 4, elevation: 3,
  },
  headerTitle: { fontSize: 18, fontWeight: '600' as const },
  headerSpacer: { width: 40, alignItems: 'center', justifyContent: 'center' },
  scrollView: { flex: 1 },
  content: { paddingBottom: 40 },
  imageContainer: {
    position: 'relative',
  },
  exerciseImage: { width: '100%', height: '100%' },
  imageOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    justifyContent: 'flex-end',
    padding: 16,
  },
  durationBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
  },
  durationBadgeText: { fontSize: 13, fontWeight: '700' as const },
  infoSection: { paddingHorizontal: 20, paddingTop: 24 },
  titleRow: {
    flexDirection: 'row', justifyContent: 'space-between',
    alignItems: 'flex-start', marginBottom: 8,
  },
  exerciseName: { fontSize: 26, fontWeight: '800' as const, flex: 1, marginRight: 12 },
  difficultyBadge: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 16 },
  difficultyText: { fontSize: 12, fontWeight: '700' as const, textTransform: 'capitalize' as const },
  categoryText: { fontSize: 11, fontWeight: '700' as const, letterSpacing: 1.2, marginBottom: 12 },
  description: { fontSize: 15, lineHeight: 22, marginBottom: 24 },
  statsContainer: { flexDirection: 'row', gap: 12, marginBottom: 24 },
  statCard: {
    flex: 1, paddingVertical: 16, borderRadius: 20,
    alignItems: 'center', gap: 6,
    shadowColor: '#000', shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1, shadowRadius: 8, elevation: 5,
  },
  statValue: { fontSize: 18, fontWeight: '800' as const },
  statLabel: { fontSize: 11 },

  timerCard: {
    borderRadius: 24, padding: 20, marginBottom: 28,
    shadowColor: '#000', shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1, shadowRadius: 8, elevation: 5,
    gap: 14,
  },
  timerLabel: { fontSize: 13, fontWeight: '600' as const, textAlign: 'center' },
  timerRing: {
    width: 200,
    height: 200,
    alignSelf: 'center' as const,
    alignItems: 'center' as const,
    justifyContent: 'center' as const,
  },
  timerCenter: {
    position: 'absolute' as const,
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    alignItems: 'center' as const,
    justifyContent: 'center' as const,
  },
  timerDisplayDone: {
    fontSize: 22,
  },
  timerDisplay: {
    fontSize: 52, fontWeight: '800' as const, textAlign: 'center', letterSpacing: -1,
  },
  timerButtons: { flexDirection: 'row', gap: 10 },
  timerBtn: {
    flex: 1, flexDirection: 'row', alignItems: 'center',
    justifyContent: 'center', gap: 8,
    paddingVertical: 14, borderRadius: 16,
  },
  timerBtnSmall: {
    width: 50, borderRadius: 16, alignItems: 'center',
    justifyContent: 'center', borderWidth: 1.5,
  },
  timerBtnText: { fontSize: 15, fontWeight: '700' as const },

  diagramSection: {
    marginBottom: 28, padding: 20, borderRadius: 24,
    shadowColor: '#000', shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.08, shadowRadius: 8, elevation: 4,
  },
  diagramContainer: { alignItems: 'center', justifyContent: 'center', marginTop: 8 },
  section: { marginBottom: 28 },
  sectionTitle: { fontSize: 19, fontWeight: '700' as const, marginBottom: 14 },
  musclesContainer: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  muscleTag: { paddingHorizontal: 14, paddingVertical: 7, borderRadius: 20 },
  muscleText: { fontSize: 13, fontWeight: '600' as const },
  instructionsContainer: { gap: 14 },
  instructionItem: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  instructionNumber: {
    width: 28, height: 28, borderRadius: 14,
    justifyContent: 'center', alignItems: 'center',
  },
  instructionNumberText: { fontSize: 13, fontWeight: '700' as const },
  instructionText: { flex: 1, fontSize: 15, lineHeight: 22 },

  errorText: { fontSize: 16, textAlign: 'center' as const, marginTop: 32 },
});
