import React, { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { CalendarCheck, ChevronRight, Minus, Plus, RotateCcw } from 'lucide-react-native';

import { ProgressRing } from '@/components/ProgressRing';
import { useActivity } from '@/contexts/ActivityContext';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useTheme } from '@/contexts/ThemeContext';
import { EXERCISES } from '@/data/exercises';
import { getExerciseTranslation } from '@/data/exerciseTranslations';
import { touchHitSlop } from '@/lib/a11y';
import {
  buildQuickSession,
  buildWeekPlan,
  clampWeeklyGoal,
  daysSinceLastSession,
  planDayNumber,
  weeklySessionCount,
  MAX_WEEKLY_GOAL,
  MIN_WEEKLY_GOAL,
  PLAN_LENGTH_DAYS,
  QUICK_SESSION_MINUTES,
  RETURN_AFTER_DAYS,
} from '@/lib/plan';

/** Objectif hebdomadaire, puis reprise (prioritaire) ou parcours des 7 premiers jours. */
export function HomeGoals() {
  const { theme } = useTheme();
  const { t, language } = useLanguage();
  const { profile, updateProfile } = useProfile();
  const { user, profile: account } = useAuth();
  const { today, month } = useActivity();

  const todayKey = today.dateKey;
  const goal = clampWeeklyGoal(profile?.weeklyGoal);
  const done = weeklySessionCount(month, todayKey);
  const level = profile?.fitnessLevel ?? 'beginner';
  const seed = user?.id ?? '';

  const gap = daysSinceLastSession(month, todayKey);
  const returning = gap !== null && gap >= RETURN_AFTER_DAYS;
  const startKey = account?.created_at?.slice(0, 10);
  const day = planDayNumber(startKey, todayKey);
  const plan = useMemo(() => buildWeekPlan(level, EXERCISES, seed), [level, seed]);

  const suggestion = returning
    ? buildQuickSession(level, EXERCISES, `${seed}${todayKey}`)
    : day !== null
      ? plan[day - 1]?.exercise ?? null
      : null;

  const changeGoal = (delta: number) => {
    if (profile) void updateProfile({ ...profile, weeklyGoal: clampWeeklyGoal(goal + delta) });
  };

  const stepper = (delta: number, disabled: boolean) => {
    const Icon = delta < 0 ? Minus : Plus;
    return (
      <Pressable
        onPress={() => changeGoal(delta)}
        disabled={disabled}
        accessibilityRole="button"
        accessibilityLabel={t(delta < 0 ? 'home.weeklyLess' : 'home.weeklyMore')}
        accessibilityState={{ disabled }}
        hitSlop={touchHitSlop(32)}
        style={[styles.stepper, { borderColor: theme.colors.border, opacity: disabled ? 0.35 : 1 }]}
      >
        <Icon size={16} color={theme.colors.text} />
      </Pressable>
    );
  };

  return (
    <View>
      <View style={[styles.card, { backgroundColor: theme.colors.surface }]}>
        <View style={styles.ring}>
          <ProgressRing
            progress={Math.min(done / goal, 1)}
            size={60}
            strokeWidth={7}
            color={done >= goal ? theme.colors.success : theme.colors.primary}
            trackColor={theme.colors.border}
          />
        </View>
        <View style={styles.content}>
          <Text style={[styles.title, { color: theme.colors.text }]}>{t('home.weeklyTitle')}</Text>
          <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
            {t('home.weeklyProgress', { done: String(done), goal: String(goal) })}
          </Text>
          {done >= goal && (
            <Text style={[styles.subtitle, { color: theme.colors.success }]}>{t('home.weeklyReached')}</Text>
          )}
          {!profile && (
            <Pressable onPress={() => router.push('/(tabs)/profile')} accessibilityRole="button">
              <Text style={[styles.subtitle, { color: theme.colors.primary }]}>{t('home.weeklySetup')}</Text>
            </Pressable>
          )}
        </View>
        {profile && (
          <View style={styles.steppers}>
            {stepper(-1, goal <= MIN_WEEKLY_GOAL)}
            {stepper(1, goal >= MAX_WEEKLY_GOAL)}
          </View>
        )}
      </View>

      {suggestion && (
        <Pressable
          style={[styles.card, { backgroundColor: theme.colors.surface }]}
          onPress={() => router.push({ pathname: '/exercise/[id]', params: { id: suggestion.id } })}
          accessibilityRole="button"
        >
          <View style={[styles.icon, { backgroundColor: theme.colors.primary + '15' }]}>
            {returning ? (
              <RotateCcw size={22} color={theme.colors.primary} />
            ) : (
              <CalendarCheck size={22} color={theme.colors.primary} />
            )}
          </View>
          <View style={styles.content}>
            <Text style={[styles.title, { color: theme.colors.text }]}>
              {returning
                ? t('return.title')
                : `${t('plan.title')} · ${t('plan.day', { day: String(day), total: String(PLAN_LENGTH_DAYS) })}`}
            </Text>
            {returning && (
              <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
                {t('return.body', { minutes: String(QUICK_SESSION_MINUTES) })}
              </Text>
            )}
            <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
              {getExerciseTranslation(suggestion.id, language)?.name ?? suggestion.name} · {suggestion.duration} min
            </Text>
            {!returning && today.exercisesCompleted > 0 && (
              <Text style={[styles.subtitle, { color: theme.colors.success }]}>{t('plan.done')}</Text>
            )}
          </View>
          <ChevronRight size={20} color={theme.colors.textSecondary} />
        </Pressable>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { flexDirection: 'row', alignItems: 'center', padding: 16, borderRadius: 16, marginBottom: 12, gap: 14 },
  ring: { width: 60, height: 60 },
  icon: { width: 48, height: 48, borderRadius: 14, alignItems: 'center', justifyContent: 'center' },
  content: { flex: 1, gap: 2 },
  title: { fontSize: 15, fontWeight: '700' },
  subtitle: { fontSize: 12 },
  steppers: { flexDirection: 'row', gap: 8 },
  stepper: { width: 32, height: 32, borderRadius: 16, borderWidth: 1, alignItems: 'center', justifyContent: 'center' },
});
