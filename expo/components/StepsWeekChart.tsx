import React, { useEffect, useState } from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';

import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { MOTION } from '@/lib/motion';
import { DAILY_STEP_GOAL } from '@/lib/stepTally';
import { compactSteps, weekdayIndex, weekTotal, type StepWeek } from '@/lib/stepWeek';

const STEP_COLOR = '#4ECDC4';
const CHART_HEIGHT = 140;
/** Un jour avec peu de pas reste visible. */
const MIN_BAR_HEIGHT = 4;

const WEEKDAY_KEYS = [
  'activity.weekday.mon',
  'activity.weekday.tue',
  'activity.weekday.wed',
  'activity.weekday.thu',
  'activity.weekday.fri',
  'activity.weekday.sat',
  'activity.weekday.sun',
] as const;

interface DayBarProps {
  height: number;
  color: string;
}

function DayBar({ height, color }: DayBarProps) {
  const reduceMotion = useReduceMotion();
  const [animated] = useState(() => new Animated.Value(0));

  useEffect(() => {
    if (reduceMotion) {
      animated.setValue(height);
      return;
    }
    const animation = Animated.timing(animated, { toValue: height, duration: MOTION.slow, useNativeDriver: false });
    animation.start();
    return () => animation.stop();
  }, [animated, height, reduceMotion]);

  return <Animated.View style={[styles.bar, { height: animated, backgroundColor: color }]} />;
}

/** Pas de chaque jour de la semaine en cours, du lundi au dimanche, avec la ligne de l'objectif quotidien. */
export function StepsWeekChart({ week }: { week: StepWeek }) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const todayIndex = weekdayIndex(new Date());
  const scaleMax = Math.max(DAILY_STEP_GOAL, ...week.days);
  const heightFor = (steps: number): number =>
    steps === 0 ? 0 : Math.max(MIN_BAR_HEIGHT, (steps / scaleMax) * CHART_HEIGHT);

  return (
    <View style={[styles.card, { backgroundColor: theme.colors.surface }]} testID="activity.stepsWeek">
      <Text style={[styles.title, { color: theme.colors.text }]}>{t('activity.stepsWeekTitle')}</Text>
      <Text style={[styles.total, { color: theme.colors.text }]}>
        {weekTotal(week).toLocaleString()}{' '}
        <Text style={[styles.unit, { color: theme.colors.textSecondary }]}>{t('activity.steps').toLowerCase()}</Text>
      </Text>

      <View style={styles.chart}>
        <View
          pointerEvents="none"
          style={[styles.goalLine, { bottom: heightFor(DAILY_STEP_GOAL), borderColor: theme.colors.textSecondary }]}
        />
        {week.days.map((steps, index) => (
          <View key={WEEKDAY_KEYS[index]} style={styles.column}>
            <DayBar height={heightFor(steps)} color={steps >= DAILY_STEP_GOAL ? theme.colors.success : STEP_COLOR} />
          </View>
        ))}
      </View>

      <View style={styles.labels}>
        {week.days.map((steps, index) => {
          const isToday = index === todayIndex;
          return (
            <View
              key={WEEKDAY_KEYS[index]}
              style={styles.label}
              accessible
              accessibilityLabel={`${t(WEEKDAY_KEYS[index])} : ${steps.toLocaleString()} ${t('activity.steps').toLowerCase()}`}
            >
              <Text
                numberOfLines={1}
                style={[styles.day, { color: isToday ? theme.colors.text : theme.colors.textSecondary }, isToday && styles.today]}
              >
                {t(WEEKDAY_KEYS[index])}
              </Text>
              <Text numberOfLines={1} style={[styles.value, { color: theme.colors.text }, isToday && styles.today]}>
                {index > todayIndex ? '–' : compactSteps(steps)}
              </Text>
            </View>
          );
        })}
      </View>

      <Text style={[styles.hint, { color: theme.colors.textSecondary }]}>
        {t('activity.stepsWeekHint', { goal: DAILY_STEP_GOAL.toLocaleString() })}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
  },
  title: {
    fontSize: 16,
    fontWeight: '700',
  },
  total: {
    fontSize: 24,
    fontWeight: '800',
    marginTop: 4,
  },
  unit: {
    fontSize: 14,
    fontWeight: '500',
  },
  chart: {
    height: CHART_HEIGHT,
    marginTop: 18,
    flexDirection: 'row',
    alignItems: 'flex-end',
  },
  goalLine: {
    position: 'absolute',
    left: 0,
    right: 0,
    borderTopWidth: 1,
    borderStyle: 'dashed',
    opacity: 0.6,
  },
  column: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
  bar: {
    width: '56%',
    maxWidth: 32,
    borderTopLeftRadius: 6,
    borderTopRightRadius: 6,
  },
  labels: {
    flexDirection: 'row',
    marginTop: 8,
  },
  label: {
    flex: 1,
    alignItems: 'center',
    gap: 2,
  },
  day: {
    fontSize: 12,
  },
  value: {
    fontSize: 12,
    fontVariant: ['tabular-nums'],
  },
  today: {
    fontWeight: '700',
  },
  hint: {
    fontSize: 12,
    lineHeight: 17,
    marginTop: 12,
  },
});
