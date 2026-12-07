import { Footprints } from 'lucide-react-native';
import React, { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Animated, Platform, StyleSheet, Text, View } from 'react-native';

import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { useTodaySteps } from '@/hooks/useTodaySteps';
import { DAILY_STEP_GOAL } from '@/lib/stepTally';

const STEP_COLOR = '#4ECDC4';
const COUNT_DURATION_MS = 600;

/** Pas du jour et progression vers l'objectif, affichés sur l'accueil. */
export function StepsCard() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { steps, status } = useTodaySteps();
  const reduceMotion = useReduceMotion();

  const progress = Math.min(steps / DAILY_STEP_GOAL, 1);
  const goalReached = progress >= 1;

  const showsSteps = Platform.OS !== 'web' && status === 'ready';
  const [count] = useState(() => new Animated.Value(steps));
  // null tant que le compteur n'a rien affiché : le premier affichage utilise directement le total.
  const [displayedSteps, setDisplayedSteps] = useState<number | null>(null);
  const hasShownSteps = useRef(false);

  useEffect(() => {
    const id = count.addListener(({ value }) => setDisplayedSteps(Math.round(value)));
    return () => {
      count.removeListener(id);
    };
  }, [count]);

  useEffect(() => {
    if (!showsSteps) return;

    if (!hasShownSteps.current || reduceMotion) {
      hasShownSteps.current = true;
      count.setValue(steps);
      return;
    }

    const animation = Animated.timing(count, {
      toValue: steps,
      duration: COUNT_DURATION_MS,
      useNativeDriver: false,
    });
    animation.start();

    return () => {
      animation.stop();
    };
  }, [count, reduceMotion, showsSteps, steps]);

  const renderBody = () => {
    if (Platform.OS === 'web') {
      return (
        <Text style={[styles.message, { color: theme.colors.textSecondary }]}>
          {t('home.pedometerWeb')}
        </Text>
      );
    }
    if (status === 'idle' || status === 'loading') {
      return (
        <View style={styles.loadingRow}>
          <ActivityIndicator size="small" color={theme.colors.primary} />
          <Text style={[styles.loadingText, { color: theme.colors.textSecondary }]}>{t('common.loading')}</Text>
        </View>
      );
    }
    if (status === 'unavailable' || status === 'denied') {
      return (
        <Text style={[styles.message, { color: theme.colors.textSecondary }]}>
          {t('home.pedometerUnavailable')}
        </Text>
      );
    }
    return (
      <>
        <View style={styles.valueRow}>
          <Text style={[styles.value, { color: theme.colors.text }]}>
            {(displayedSteps ?? steps).toLocaleString()}
          </Text>
          <Text style={[styles.unit, { color: theme.colors.textSecondary }]}>
            {t('activity.steps').toLowerCase()}
          </Text>
        </View>
        <View style={[styles.track, { backgroundColor: theme.colors.border }]}>
          <View
            style={[
              styles.fill,
              {
                width: `${Math.round(progress * 100)}%`,
                backgroundColor: goalReached ? theme.colors.success : STEP_COLOR,
              },
            ]}
          />
        </View>
        <Text style={[styles.goal, { color: theme.colors.textSecondary }]}>
          {t('home.dailyGoal', { goal: DAILY_STEP_GOAL.toLocaleString() })}
        </Text>
      </>
    );
  };

  return (
    <View style={[styles.card, { backgroundColor: theme.colors.surface }]} accessibilityRole="summary">
      <View style={styles.header}>
        <View style={[styles.iconWrap, { backgroundColor: STEP_COLOR + '20' }]}>
          <Footprints color={STEP_COLOR} size={20} />
        </View>
        <Text style={[styles.title, { color: theme.colors.text }]}>{t('home.pedometer')}</Text>
      </View>
      {renderBody()}
    </View>
  );
}

const styles = StyleSheet.create({
  loadingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  loadingText: {
    fontSize: 13,
  },
  card: {
    borderRadius: 16,
    padding: 16,
    gap: 10,
    marginBottom: 16,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  iconWrap: {
    width: 36,
    height: 36,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: 15,
    fontWeight: '600',
  },
  valueRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 6,
  },
  value: {
    fontSize: 28,
    fontWeight: '700',
  },
  unit: {
    fontSize: 14,
  },
  track: {
    height: 8,
    borderRadius: 4,
    overflow: 'hidden',
  },
  fill: {
    height: '100%',
    borderRadius: 4,
  },
  goal: {
    fontSize: 12,
  },
  message: {
    fontSize: 13,
    lineHeight: 18,
  },
});
