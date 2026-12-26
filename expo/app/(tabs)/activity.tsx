import React, { useCallback, useMemo, useState, useEffect } from 'react';
import { LineChart, BarChart, PieChart as RNPieChart } from 'react-native-chart-kit';
import { AnimatedReveal } from '@/components/AnimatedReveal';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Animated, Easing, Platform, TextInput, ActivityIndicator, RefreshControl, Share } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Activity, Flame, BarChart3, TrendingUp, PieChart, Footprints, ArrowRightLeft, Share2 } from 'lucide-react-native';
import { useRouter } from 'expo-router';

import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useActivity } from '@/contexts/ActivityContext';
import { ActivityDayStats } from '@/types/fitness';
import { logger } from '@/utils/logger';
import { useResponsive } from '@/hooks/useResponsive';
import { useTodaySteps } from '@/hooks/useTodaySteps';
import { StepsWeekChart } from '@/components/StepsWeekChart';
import { DAILY_STEP_GOAL } from '@/lib/stepTally';
import { touchHitSlop } from '@/lib/a11y';
import { PressScale } from '@/components/PressScale';
import { EmptyState } from '@/components/EmptyState';
import { AnimatedNumber } from '@/components/AnimatedNumber';
import { SkeletonBlock } from '@/components/SkeletonBlock';
import { useReduceMotion } from '@/hooks/useReduceMotion';

type Range = 'today' | 'week' | 'month';

const STEP_LENGTH_M = 0.762;

function stepsToMeters(steps: number): number {
  return Math.round(steps * STEP_LENGTH_M);
}

function stepsToKm(steps: number): number {
  return parseFloat((steps * STEP_LENGTH_M / 1000).toFixed(2));
}

function sumStats(items: ActivityDayStats[]) {
  return items.reduce(
    (acc, d) => {
      acc.exerciseMinutes += d.exerciseMinutes;
      acc.exercisesCompleted += d.exercisesCompleted;
      acc.totalCalories += d.totalCalories;
      return acc;
    },
    { exerciseMinutes: 0, exercisesCompleted: 0, totalCalories: 0 }
  );
}

const CHART_SIDE_MARGIN = 60;

const CHART_TYPES = ['bar', 'line', 'pie'] as const;
type ChartType = (typeof CHART_TYPES)[number];
const CHART_BUTTON_SIZE = 48;
const CHART_BUTTON_GAP = 10;
const CHART_STEP = CHART_BUTTON_SIZE + CHART_BUTTON_GAP;
const CHART_SWITCH_MS = 220;

interface SegButtonProps {
  id: Range;
  label: string;
  selected: boolean;
  onSelect: (id: Range) => void;
}

function SegButton({ id, label, selected, onSelect }: SegButtonProps) {
  const { theme } = useTheme();
  return (
    <TouchableOpacity
      style={[styles.segButton, { backgroundColor: selected ? theme.colors.primary : theme.colors.surface }]}
      onPress={() => onSelect(id)}
      accessibilityState={{ selected }}
      hitSlop={touchHitSlop(40)}
      testID={`activity.range.${id}`}
      accessibilityRole="button"
    >
      <Text style={[styles.segText, { color: selected ? '#FFFFFF' : theme.colors.text }]}>{label}</Text>
    </TouchableOpacity>
  );
}

interface StatCardProps {
  title: string;
  value: number;
  subtitle: string;
  icon: React.ComponentType<{ color: string; size: number }>;
  accent: string;
  testID: string;
}

function StatCard({ title, value, subtitle, icon: Icon, accent, testID }: StatCardProps) {
  const { theme } = useTheme();
  return (
    <View style={[styles.statCard, { backgroundColor: theme.colors.surface }]} testID={testID}>
      <View style={styles.statTop}>
        <View style={[styles.statIconWrap, { backgroundColor: accent + '20' }]}>
          <Icon color={accent} size={20} />
        </View>
        <Text style={[styles.statTitle, { color: theme.colors.textSecondary }]}>{title}</Text>
      </View>
      <AnimatedNumber value={value} style={[styles.statValue, { color: theme.colors.text }]} />
      <Text style={[styles.statSubtitle, { color: theme.colors.textSecondary }]}>{subtitle}</Text>
    </View>
  );
}

export default function ActivityScreen() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { today, week, month, isLoading, resetToday, refresh } = useActivity();
  const router = useRouter();

  const [range, setRange] = useState<Range>('today');
  const [chartType, setChartType] = useState<ChartType>('bar');
  const reduceMotion = useReduceMotion();
  const [chartIndex] = useState(() => new Animated.Value(0));
  const [refreshing, setRefreshing] = useState<boolean>(false);

  const [converterInput, setConverterInput] = useState<string>('');
  const [convertedKm, setConvertedKm] = useState<number | null>(null);
  const [convertedMeters, setConvertedMeters] = useState<number | null>(null);

  const [stepProgressAnim] = useState(() => new Animated.Value(0));

  const layout = useResponsive();
  const chartWidth = Math.min(layout.width, layout.contentMaxWidth ?? layout.width) - CHART_SIDE_MARGIN;

  const { steps: totalSteps, week: stepsWeek, status: pedometerStatus } = useTodaySteps();
  const stepProgress = Math.min(totalSteps / DAILY_STEP_GOAL, 1);

  useEffect(() => {
    if (reduceMotion) {
      stepProgressAnim.setValue(stepProgress);
      return;
    }
    const animation = Animated.timing(stepProgressAnim, {
      toValue: stepProgress,
      duration: 800,
      useNativeDriver: false,
    });
    animation.start();
    return () => animation.stop();
  }, [reduceMotion, stepProgress, stepProgressAnim]);

  useEffect(() => {
    const target = CHART_TYPES.indexOf(chartType);
    if (reduceMotion) {
      chartIndex.setValue(target);
      return;
    }
    Animated.timing(chartIndex, {
      toValue: target,
      duration: CHART_SWITCH_MS,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: true,
    }).start();
  }, [chartIndex, chartType, reduceMotion]);

  const pillTranslate = chartIndex.interpolate({
    inputRange: [0, 1, 2],
    outputRange: [0, CHART_STEP, CHART_STEP * 2],
  });

  const chartOptions = useMemo(
    () => [
      { id: 'bar' as const, Icon: BarChart3, label: t('a11y.chartBar') },
      { id: 'line' as const, Icon: TrendingUp, label: t('a11y.chartLine') },
      { id: 'pie' as const, Icon: PieChart, label: t('a11y.chartPie') },
    ],
    [t]
  );

  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await refresh();
    } finally {
      setRefreshing(false);
    }
  }, [refresh]);

  const handleConvert = () => {
    const steps = parseInt(converterInput, 10);
    if (!isNaN(steps) && steps >= 0) {
      setConvertedKm(stepsToKm(steps));
      setConvertedMeters(stepsToMeters(steps));
    } else {
      setConvertedKm(null);
      setConvertedMeters(null);
    }
  };

  const rangeItems = useMemo(() => {
    if (range === 'week') return week;
    if (range === 'month') return month;
    return [today];
  }, [month, range, today, week]);

  const summary = useMemo(() => sumStats(rangeItems), [rangeItems]);

  const weekdayLabels = useMemo(
    () => [
      t('activity.weekday.mon'),
      t('activity.weekday.tue'),
      t('activity.weekday.wed'),
      t('activity.weekday.thu'),
      t('activity.weekday.fri'),
      t('activity.weekday.sat'),
      t('activity.weekday.sun'),
    ],
    [t]
  );

  const chartData = useMemo(() => {
    if (range === 'today') {
      const stepsScaled = Math.round(totalSteps / 100);
      return {
        labels: [
          t('activity.chart.minutesShort'),
          t('activity.chart.exercisesShort'),
          t('activity.chart.caloriesShort'),
          t('activity.chart.stepsShort'),
        ],
        datasets: [{
          data: [
            summary.exerciseMinutes,
            summary.exercisesCompleted,
            Math.round(summary.totalCalories / 10),
            stepsScaled,
          ],
        }],
      };
    }

    const items = range === 'week' ? week.slice(-7) : month.slice(-7);
    return {
      labels: items.map((d, i) => {
        if (range === 'week') return weekdayLabels[i] ?? `${i + 1}`;
        const date = new Date(d.dateKey);
        return `${date.getDate()}/${date.getMonth() + 1}`;
      }),
      datasets: [{
        data: items.map(d => d.exerciseMinutes || 0),
      }],
    };
  }, [month, range, summary, week, totalSteps, weekdayLabels, t]);

  const pieData = useMemo(() => [
    {
      name: t('activity.exerciseMinutes'),
      value: summary.exerciseMinutes || 1,
      color: theme.colors.success,
      legendFontColor: theme.colors.text,
    },
    {
      name: t('activity.exercisesCompleted'),
      value: (summary.exercisesCompleted * 10) || 1,
      color: theme.colors.primary,
      legendFontColor: theme.colors.text,
    },
    {
      name: t('activity.calories'),
      value: Math.round(summary.totalCalories / 10) || 1,
      color: theme.colors.error,
      legendFontColor: theme.colors.text,
    },
    {
      name: t('activity.steps'),
      value: Math.round(totalSteps / 100) || 1,
      color: '#4ECDC4',
      legendFontColor: theme.colors.text,
    },
  ], [summary, theme.colors, totalSteps, t]);

  const chartConfig = {
    backgroundColor: theme.colors.surface,
    backgroundGradientFrom: theme.colors.surface,
    backgroundGradientTo: theme.colors.surface,
    decimalPlaces: 0,
    color: (opacity = 1) => `rgba(${theme.colors.primary === '#FF6B35' ? '255, 107, 53' : theme.colors.primary === '#4ECDC4' ? '78, 205, 196' : '99, 102, 241'}, ${opacity})`,
    labelColor: () => theme.colors.textSecondary,
    style: {
      borderRadius: 16,
    },
    propsForLabels: {
      fontSize: 11,
    },
  };

  const progressBarWidth = stepProgressAnim.interpolate({
    inputRange: [0, 1],
    outputRange: ['0%', '100%'],
  });

  const renderPedometerCard = () => {
    if (Platform.OS === 'web') {
      return (
        <View style={[styles.pedometerCard, { backgroundColor: theme.colors.surface }]}>
          <View style={styles.pedometerHeader}>
            <View style={[styles.pedometerIconWrap, { backgroundColor: '#4ECDC420' }]}>
              <Footprints color="#4ECDC4" size={22} />
            </View>
            <Text style={[styles.pedometerTitle, { color: theme.colors.text }]}>
              {t('activity.stepsToday')}
            </Text>
          </View>
          <Text style={[styles.pedometerUnavailableText, { color: theme.colors.textSecondary }]}>
            {t('activity.pedometerWeb')}
          </Text>
        </View>
      );
    }

    if (pedometerStatus === 'idle' || pedometerStatus === 'loading') {
      return (
        <View style={[styles.pedometerCard, { backgroundColor: theme.colors.surface }]}>
          <View style={styles.pedometerLoadingRow}>
            <ActivityIndicator size="small" color={theme.colors.primary} />
            <Text style={[styles.pedometerUnavailableText, { color: theme.colors.textSecondary }]}>
              {t('common.loading')}
            </Text>
          </View>
        </View>
      );
    }

    if (pedometerStatus === 'unavailable' || pedometerStatus === 'denied') {
      return (
        <View style={[styles.pedometerCard, { backgroundColor: theme.colors.surface }]}>
          <View style={styles.pedometerHeader}>
            <View style={[styles.pedometerIconWrap, { backgroundColor: theme.colors.warning + '20' }]}>
              <Footprints color={theme.colors.warning} size={22} />
            </View>
            <Text style={[styles.pedometerTitle, { color: theme.colors.text }]}>
              {t('activity.stepsToday')}
            </Text>
          </View>
          <Text style={[styles.pedometerUnavailableText, { color: theme.colors.textSecondary }]}>
            {t('activity.pedometerUnavailable')}
          </Text>
        </View>
      );
    }

    return (
      <View style={[styles.pedometerCard, { backgroundColor: theme.colors.surface }]}>
        <View style={styles.pedometerHeader}>
          <View style={[styles.pedometerIconWrap, { backgroundColor: '#4ECDC420' }]}>
            <Footprints color="#4ECDC4" size={22} />
          </View>
          <Text style={[styles.pedometerTitle, { color: theme.colors.text }]}>
            {t('activity.stepsToday')}
          </Text>
        </View>

        <View style={styles.pedometerStepsRow}>
          <Text style={[styles.pedometerStepsValue, { color: theme.colors.text }]}>
            {totalSteps.toLocaleString()}
          </Text>
          <Text style={[styles.pedometerStepsUnit, { color: theme.colors.textSecondary }]}>
            {t('activity.steps').toLowerCase()}
          </Text>
        </View>

        <View style={styles.pedometerDistanceRow}>
          <View style={[styles.distanceBadge, { backgroundColor: theme.colors.primary + '15' }]}>
            <Text style={[styles.distanceBadgeText, { color: theme.colors.primary }]}>
              {stepsToKm(totalSteps)} km
            </Text>
          </View>
          <View style={[styles.distanceBadge, { backgroundColor: theme.colors.success + '15' }]}>
            <Text style={[styles.distanceBadgeText, { color: theme.colors.success }]}>
              {stepsToMeters(totalSteps)} m
            </Text>
          </View>
        </View>

        <View style={[styles.progressBarBg, { backgroundColor: theme.colors.border }]}>
          <Animated.View
            style={[
              styles.progressBarFill,
              {
                backgroundColor: stepProgress >= 1 ? theme.colors.success : '#4ECDC4',
                width: progressBarWidth,
              },
            ]}
          />
        </View>
        <Text style={[styles.pedometerGoalText, { color: theme.colors.textSecondary }]}>
          {Math.round(stepProgress * 100)}% — {DAILY_STEP_GOAL.toLocaleString()} {t('activity.steps').toLowerCase()}
        </Text>

        {pedometerStatus === 'ready' && (
          <View style={styles.pedometerLiveRow}>
            <View style={[styles.liveDot, { backgroundColor: '#4ECDC4' }]} />
            <Text style={[styles.pedometerLiveText, { color: '#4ECDC4' }]}>
              {t('home.liveSteps')}
            </Text>
          </View>
        )}
      </View>
    );
  };

  return (
    <View style={{ flex: 1 }}>
      <SafeAreaView style={[styles.container, { backgroundColor: theme.colors.background }]} edges={['top']}>
      <View style={styles.header}>
        <View style={styles.headerText}>
          <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header" numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.7}>{t('activity.title')}</Text>
          <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]} numberOfLines={2}>{t('activity.subtitle')}</Text>
        </View>

        <View style={styles.headerButtons}>
          <TouchableOpacity
            style={[styles.shareButton, { backgroundColor: theme.colors.primary + '15' }]}
            onPress={async () => {
              const statsText = [
                `🏋️ ${t('activity.shareTitle')}`,
                `🔥 ${summary.totalCalories} ${t('activity.calories').toLowerCase()}`,
                `⏱ ${summary.exerciseMinutes} min`,
                `💪 ${summary.exercisesCompleted} ${t('activity.shareWorkouts')}`,
                `👣 ${totalSteps.toLocaleString()} ${t('activity.steps').toLowerCase()} (${stepsToKm(totalSteps)} km)`,
                '',
                '#LuzzyAI #Fitness #Sport',
              ].join('\n');
              try {
                await Share.share({ message: statsText, title: t('activity.shareSubject') });
              } catch (e) {
                logger.log('[Share] error', e);
              }
            }}
            testID="activity.share"
            accessibilityRole="button"
            accessibilityLabel={t('a11y.shareStats')}
            hitSlop={touchHitSlop(40)}
          >
            <Share2 size={16} color={theme.colors.primary} />
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.resetButton, { backgroundColor: theme.colors.surface }]}
            onPress={() => resetToday()}
            testID="activity.reset"
            hitSlop={touchHitSlop(40)}
            accessibilityRole="button"
          >
            <Text style={[styles.resetText, { color: theme.colors.primary }]}>{t('activity.reset')}</Text>
          </TouchableOpacity>
        </View>
      </View>

      <View style={[styles.segment, { backgroundColor: theme.colors.surface }]}>
        <SegButton id="today" label={t('activity.today')} selected={range === 'today'} onSelect={setRange} />
        <SegButton id="week" label={t('activity.week')} selected={range === 'week'} onSelect={setRange} />
        <SegButton id="month" label={t('activity.month')} selected={range === 'month'} onSelect={setRange} />
      </View>

      <View style={styles.chartTypeSelector}>
        <View style={styles.chartTypeBox}>
          {CHART_TYPES.map((type, index) => (
            <View
              key={type}
              style={[
                styles.chartTypeSurface,
                { backgroundColor: theme.colors.surface, left: index * CHART_STEP },
              ]}
            />
          ))}
          <Animated.View
            style={[
              styles.chartTypePill,
              { backgroundColor: theme.colors.primary, transform: [{ translateX: pillTranslate }] },
            ]}
          />
          <View style={styles.chartTypeButtons}>
            {chartOptions.map(({ id, Icon, label }) => {
              const selected = chartType === id;
              return (
                <TouchableOpacity
                  key={id}
                  style={styles.chartTypeButton}
                  onPress={() => setChartType(id)}
                  accessibilityRole="button"
                  accessibilityLabel={label}
                  accessibilityState={{ selected }}
                >
                  <Icon color={selected ? '#FFFFFF' : theme.colors.text} size={18} />
                </TouchableOpacity>
              );
            })}
          </View>
        </View>
      </View>

      <ScrollView
        style={styles.content}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void handleRefresh()}
            tintColor={theme.colors.primary}
            colors={[theme.colors.primary]}
          />
        }
      >
        <View style={[styles.chartContainer, { backgroundColor: theme.colors.surface }]}>
          {Platform.OS !== 'web' ? (
            <AnimatedReveal key={chartType} from="right">
              {chartType === 'bar' && (
                <BarChart
                  data={chartData}
                  width={chartWidth}
                  height={220}
                  chartConfig={chartConfig}
                  style={styles.chart}
                  yAxisLabel=""
                  yAxisSuffix=""
                  fromZero
                  showBarTops={false}
                />
              )}
              {chartType === 'line' && (
                <LineChart
                  data={chartData}
                  width={chartWidth}
                  height={220}
                  chartConfig={chartConfig}
                  style={styles.chart}
                  bezier
                  yAxisSuffix=""
                  fromZero
                />
              )}
              {chartType === 'pie' && (
                <RNPieChart
                  data={pieData}
                  width={chartWidth}
                  height={220}
                  chartConfig={chartConfig}
                  accessor="value"
                  backgroundColor="transparent"
                  paddingLeft="15"
                  style={styles.chart}
                />
              )}
            </AnimatedReveal>
          ) : (
            <View style={styles.webChartFallback}>
              <Text style={[styles.webChartText, { color: theme.colors.textSecondary }]}>
                {t('activity.chartsWebUnavailable')}
              </Text>
              <Text style={[styles.webChartSubtext, { color: theme.colors.textSecondary }]}>
                {t('activity.viewStatsBelow')}
              </Text>
            </View>
          )}
        </View>

        {renderPedometerCard()}
        {pedometerStatus === 'ready' && <StepsWeekChart week={stepsWeek} />}

        {summary.exercisesCompleted === 0 && summary.exerciseMinutes === 0 && summary.totalCalories === 0 ? (
          <View style={[styles.emptyCard, { backgroundColor: theme.colors.surface }]}>
            <EmptyState
              icon={Activity}
              title={t('activity.emptyTitle')}
              message={t('activity.emptyMessage')}
              actionLabel={t('activity.emptyAction')}
              onAction={() => router.push('/(tabs)/exercises')}
            />
          </View>
        ) : null}

        <View style={styles.statsGrid}>
          <StatCard
            title={t('activity.calories')}
            value={summary.totalCalories}
            subtitle={t('activity.total')}
            icon={Flame}
            accent={theme.colors.error}
            testID="activity.stat.calories"
          />
          <StatCard
            title={t('activity.exerciseMinutes')}
            value={summary.exerciseMinutes}
            subtitle={'min'}
            icon={Activity}
            accent={theme.colors.success}
            testID="activity.stat.minutes"
          />
        </View>

        <View style={styles.statsGrid}>
          <StatCard
            title={t('activity.exercisesCompleted')}
            value={summary.exercisesCompleted}
            subtitle={range === 'today' ? t('activity.today') : range === 'week' ? t('activity.last7') : t('activity.last30')}
            icon={Activity}
            accent={theme.colors.primary}
            testID="activity.stat.workouts"
          />
          <StatCard
            title={t('activity.steps')}
            value={totalSteps}
            subtitle={`${stepsToKm(totalSteps)} km`}
            icon={Footprints}
            accent="#4ECDC4"
            testID="activity.stat.steps"
          />
        </View>

        <View style={[styles.diagramCard, { backgroundColor: theme.colors.surface, marginBottom: 12 }]}>
          <Text style={[styles.diagramTitle, { color: theme.colors.text }]}>{t('activity.diagram.stepGoal')}</Text>
          <View style={styles.stepGoalRow}>
            <View style={styles.stepGoalInfo}>
              <Text style={[styles.stepGoalValue, { color: theme.colors.text }]}>{totalSteps.toLocaleString()}</Text>
              <Text style={[styles.stepGoalTarget, { color: theme.colors.textSecondary }]}>/ {DAILY_STEP_GOAL.toLocaleString()}</Text>
            </View>
            <Text style={[styles.stepGoalPct, { color: stepProgress >= 1 ? theme.colors.success : '#4ECDC4' }]}>{Math.round(stepProgress * 100)}%</Text>
          </View>
          <View style={[styles.segmentTrack, { backgroundColor: theme.colors.border }]}>
            <View style={[styles.segmentZone, { width: '33%', backgroundColor: '#4ECDC420', borderRightWidth: 1, borderRightColor: theme.colors.border }]} />
            <View style={[styles.segmentZone, { width: '33%', backgroundColor: theme.colors.primary + '15', borderRightWidth: 1, borderRightColor: theme.colors.border }]} />
            <View style={[styles.segmentZone, { width: '34%', backgroundColor: theme.colors.success + '10' }]} />
            <Animated.View style={[styles.segmentFill, { width: progressBarWidth, backgroundColor: stepProgress >= 1 ? theme.colors.success : '#4ECDC4' }]} />
          </View>
          <View style={styles.segmentLabels}>
            <Text style={[styles.segmentLabel, { color: theme.colors.textSecondary }]}>3k</Text>
            <Text style={[styles.segmentLabel, { color: theme.colors.textSecondary }]}>6k</Text>
            <Text style={[styles.segmentLabel, { color: theme.colors.textSecondary }]}>10k</Text>
          </View>
          {pedometerStatus === 'ready' && (
            <View style={styles.liveRow}>
              <View style={[styles.livePulseDot, { backgroundColor: '#4ECDC4' }]} />
              <Text style={[styles.liveText, { color: '#4ECDC4' }]}>{t('home.liveSteps')}</Text>
            </View>
          )}
        </View>

        <View style={[styles.diagramGrid2, { marginBottom: 12 }]}>
          <View style={[styles.diagramCardSmall, { backgroundColor: theme.colors.surface }]}>
            <Text style={[styles.diagramTitleSmall, { color: theme.colors.textSecondary }]}>{t('activity.diagram.distance')}</Text>
            <Text style={[styles.diagramBigValue, { color: theme.colors.text }]}>{stepsToKm(totalSteps)}</Text>
            <Text style={[styles.diagramUnit, { color: theme.colors.primary }]}>km</Text>
            <View style={[styles.miniBarBg, { backgroundColor: theme.colors.border }]}>
              <View style={[styles.miniBarFill, { width: `${Math.min((stepsToKm(totalSteps) / 10) * 100, 100)}%`, backgroundColor: theme.colors.primary }]} />
            </View>
          </View>
          <View style={[styles.diagramCardSmall, { backgroundColor: theme.colors.surface }]}>
            <Text style={[styles.diagramTitleSmall, { color: theme.colors.textSecondary }]}>{t('activity.diagram.meters')}</Text>
            <Text style={[styles.diagramBigValue, { color: theme.colors.text }]}>{(stepsToMeters(totalSteps) / 1000).toFixed(2)}</Text>
            <Text style={[styles.diagramUnit, { color: theme.colors.success }]}>{t('activity.diagram.goalMultiplier')}</Text>
            <View style={[styles.miniBarBg, { backgroundColor: theme.colors.border }]}>
              <View style={[styles.miniBarFill, { width: `${Math.min((stepsToMeters(totalSteps) / 8000) * 100, 100)}%`, backgroundColor: theme.colors.success }]} />
            </View>
          </View>
          <View style={[styles.diagramCardSmall, { backgroundColor: theme.colors.surface }]}>
            <Text style={[styles.diagramTitleSmall, { color: theme.colors.textSecondary }]}>{t('activity.diagram.calories')}</Text>
            <Text style={[styles.diagramBigValue, { color: theme.colors.text }]}>{summary.totalCalories}</Text>
            <Text style={[styles.diagramUnit, { color: theme.colors.error }]}>{t('activity.diagram.kcal')}</Text>
            <View style={[styles.miniBarBg, { backgroundColor: theme.colors.border }]}>
              <View style={[styles.miniBarFill, { width: `${Math.min((summary.totalCalories / 500) * 100, 100)}%`, backgroundColor: theme.colors.error }]} />
            </View>
          </View>
        </View>

        <View style={[styles.converterCard, { backgroundColor: theme.colors.surface }]}>
          <View style={styles.converterHeader}>
            <View style={[styles.converterIconWrap, { backgroundColor: theme.colors.primary + '15' }]}>
              <ArrowRightLeft color={theme.colors.primary} size={20} />
            </View>
            <Text style={[styles.converterTitle, { color: theme.colors.text }]}>
              {t('activity.stepConverter')}
            </Text>
          </View>

          <View style={styles.converterInputRow}>
            <TextInput
              style={[
                styles.converterInput,
                {
                  backgroundColor: theme.colors.background,
                  color: theme.colors.text,
                  borderColor: theme.colors.border,
                },
              ]}
              value={converterInput}
              onChangeText={setConverterInput}
              placeholder={t('activity.enterSteps')}
              placeholderTextColor={theme.colors.textSecondary}
              keyboardType="numeric"
              onSubmitEditing={handleConvert}
              accessibilityLabel={t('activity.enterSteps')}
            />
            <PressScale
              style={[styles.converterButton, { backgroundColor: theme.colors.primary }]}
              onPress={handleConvert}
              accessibilityRole="button"
              hitSlop={touchHitSlop(42)}
            >
              <Text style={styles.converterButtonText}>{t('activity.convert')}</Text>
            </PressScale>
          </View>

          {convertedKm !== null && convertedMeters !== null && (
            <View style={styles.converterResults}>
              <View style={[styles.converterResultItem, { backgroundColor: theme.colors.background }]}>
                <Text style={[styles.converterResultLabel, { color: theme.colors.textSecondary }]}>
                  {t('activity.kilometers')}
                </Text>
                <Text style={[styles.converterResultValue, { color: theme.colors.primary }]}>
                  {convertedKm} km
                </Text>
              </View>
              <View style={[styles.converterResultItem, { backgroundColor: theme.colors.background }]}>
                <Text style={[styles.converterResultLabel, { color: theme.colors.textSecondary }]}>
                  {t('activity.meters')}
                </Text>
                <Text style={[styles.converterResultValue, { color: theme.colors.success }]}>
                  {convertedMeters.toLocaleString()} m
                </Text>
              </View>
            </View>
          )}
        </View>

        {isLoading ? (
          <View
            style={styles.loadingSkeleton}
            testID="activity.loading"
            accessible
            accessibilityLabel={t('activity.loading')}
          >
            <SkeletonBlock height={14} width="40%" radius={7} />
            <SkeletonBlock height={96} radius={18} />
            <SkeletonBlock height={96} radius={18} />
          </View>
        ) : null}
      </ScrollView>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  header: {
    paddingHorizontal: 20,
    paddingTop: 16,
    paddingBottom: 16,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  headerText: {
    flex: 1,
    minWidth: 0,
    marginRight: 12,
  },
  title: {
    fontSize: 32,
    fontWeight: '700' as const,
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
  },
  headerButtons: {
    flexDirection: 'row' as const,
    gap: 8,
    alignItems: 'center' as const,
  },
  shareButton: {
    width: 40,
    height: 40,
    borderRadius: 14,
    justifyContent: 'center' as const,
    alignItems: 'center' as const,
  },
  resetButton: {
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: 14,
    justifyContent: 'center',
    alignItems: 'center',
  },
  resetText: {
    fontSize: 13,
    fontWeight: '800' as const,
  },
  segment: {
    marginHorizontal: 20,
    borderRadius: 16,
    padding: 6,
    flexDirection: 'row',
    gap: 6,
    marginBottom: 16,
  },
  segButton: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 12,
    alignItems: 'center',
  },
  segText: {
    fontSize: 13,
    fontWeight: '700' as const,
    letterSpacing: 0.2,
  },
  content: { flex: 1 },
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 28,
  },
  emptyCard: {
    borderRadius: 18,
    marginBottom: 12,
  },
  statsGrid: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 12,
  },
  statCard: {
    flex: 1,
    borderRadius: 18,
    padding: 16,
    minHeight: 112,
  },
  statTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 10,
  },
  statIconWrap: {
    width: 36,
    height: 36,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  statTitle: {
    fontSize: 13,
    fontWeight: '700' as const,
  },
  statValue: {
    fontSize: 28,
    fontWeight: '800' as const,
    letterSpacing: -0.5,
  },
  statSubtitle: {
    fontSize: 12,
    marginTop: 4,
  },
  loadingSkeleton: {
    gap: 12,
    paddingVertical: 14,
  },
  chartTypeSelector: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    marginBottom: 16,
    justifyContent: 'center',
  },
  chartTypeBox: {
    width: CHART_STEP * CHART_TYPES.length - CHART_BUTTON_GAP,
    height: CHART_BUTTON_SIZE,
  },
  chartTypeSurface: {
    position: 'absolute' as const,
    top: 0,
    width: CHART_BUTTON_SIZE,
    height: CHART_BUTTON_SIZE,
    borderRadius: 14,
  },
  chartTypePill: {
    position: 'absolute' as const,
    top: 0,
    left: 0,
    width: CHART_BUTTON_SIZE,
    height: CHART_BUTTON_SIZE,
    borderRadius: 14,
  },
  chartTypeButtons: {
    flexDirection: 'row',
    gap: CHART_BUTTON_GAP,
  },
  chartTypeButton: {
    width: CHART_BUTTON_SIZE,
    height: CHART_BUTTON_SIZE,
    borderRadius: 14,
    justifyContent: 'center',
    alignItems: 'center',
  },
  chartContainer: {
    borderRadius: 18,
    padding: 16,
    marginBottom: 16,
    alignItems: 'center',
  },
  chart: {
    borderRadius: 16,
  },
  webChartFallback: {
    height: 220,
    justifyContent: 'center',
    alignItems: 'center',
  },
  webChartText: {
    fontSize: 14,
    fontWeight: '600' as const,
    marginBottom: 4,
  },
  webChartSubtext: {
    fontSize: 12,
  },
  pedometerLoadingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
  },
  pedometerCard: {
    borderRadius: 18,
    padding: 18,
    marginBottom: 16,
  },
  pedometerHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 14,
  },
  pedometerIconWrap: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pedometerTitle: {
    fontSize: 15,
    fontWeight: '700' as const,
  },
  pedometerStepsRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 8,
    marginBottom: 10,
  },
  pedometerStepsValue: {
    fontSize: 36,
    fontWeight: '800' as const,
    letterSpacing: -1,
  },
  pedometerStepsUnit: {
    fontSize: 15,
    fontWeight: '500' as const,
  },
  pedometerDistanceRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 14,
  },
  distanceBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
  },
  distanceBadgeText: {
    fontSize: 13,
    fontWeight: '700' as const,
  },
  progressBarBg: {
    height: 8,
    borderRadius: 4,
    overflow: 'hidden',
    marginBottom: 6,
  },
  progressBarFill: {
    height: '100%',
    borderRadius: 4,
  },
  pedometerGoalText: {
    fontSize: 12,
    marginBottom: 4,
  },
  pedometerLiveRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 6,
  },
  liveDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  pedometerLiveText: {
    fontSize: 13,
    fontWeight: '600' as const,
  },
  pedometerUnavailableText: {
    fontSize: 14,
    textAlign: 'center',
    paddingVertical: 8,
  },
  diagramCard: {
    borderRadius: 18,
    padding: 18,
  },
  diagramTitle: {
    fontSize: 15,
    fontWeight: '800' as const,
    marginBottom: 14,
  },
  stepGoalRow: {
    flexDirection: 'row' as const,
    alignItems: 'baseline',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  stepGoalInfo: {
    flexDirection: 'row' as const,
    alignItems: 'baseline',
    gap: 4,
  },
  stepGoalValue: {
    fontSize: 28,
    fontWeight: '800' as const,
    letterSpacing: -0.5,
  },
  stepGoalTarget: {
    fontSize: 14,
    fontWeight: '500' as const,
  },
  stepGoalPct: {
    fontSize: 22,
    fontWeight: '800' as const,
  },
  segmentTrack: {
    height: 14,
    borderRadius: 7,
    overflow: 'hidden' as const,
    flexDirection: 'row' as const,
    marginBottom: 6,
    position: 'relative' as const,
  },
  segmentZone: {
    height: '100%',
  },
  segmentFill: {
    position: 'absolute' as const,
    top: 0,
    left: 0,
    height: '100%',
    borderRadius: 7,
  },
  segmentLabels: {
    flexDirection: 'row' as const,
    justifyContent: 'space-between',
    paddingHorizontal: 2,
    marginBottom: 4,
  },
  segmentLabel: {
    fontSize: 10,
    fontWeight: '600' as const,
  },
  liveRow: {
    flexDirection: 'row' as const,
    alignItems: 'center',
    gap: 6,
    marginTop: 6,
  },
  livePulseDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  liveText: {
    fontSize: 13,
    fontWeight: '600' as const,
  },
  diagramGrid2: {
    flexDirection: 'row' as const,
    gap: 10,
  },
  diagramCardSmall: {
    flex: 1,
    borderRadius: 16,
    padding: 14,
    gap: 4,
  },
  diagramTitleSmall: {
    fontSize: 11,
    fontWeight: '700' as const,
    textTransform: 'uppercase' as const,
    letterSpacing: 0.5,
    marginBottom: 2,
  },
  diagramBigValue: {
    fontSize: 22,
    fontWeight: '800' as const,
    letterSpacing: -0.5,
  },
  diagramUnit: {
    fontSize: 11,
    fontWeight: '700' as const,
    marginBottom: 8,
  },
  miniBarBg: {
    height: 5,
    borderRadius: 3,
    overflow: 'hidden' as const,
  },
  miniBarFill: {
    height: '100%',
    borderRadius: 3,
    minWidth: 4,
  },
  converterCard: {
    borderRadius: 18,
    padding: 18,
    marginBottom: 16,
  },
  converterHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 16,
  },
  converterIconWrap: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  converterTitle: {
    fontSize: 15,
    fontWeight: '700' as const,
  },
  converterInputRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 12,
  },
  converterInput: {
    flex: 1,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    fontSize: 16,
    borderWidth: 1,
  },
  converterButton: {
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  converterButtonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '700' as const,
  },
  converterResults: {
    flexDirection: 'row',
    gap: 10,
  },
  converterResultItem: {
    flex: 1,
    padding: 14,
    borderRadius: 14,
    alignItems: 'center',
  },
  converterResultLabel: {
    fontSize: 12,
    fontWeight: '600' as const,
    marginBottom: 4,
  },
  converterResultValue: {
    fontSize: 20,
    fontWeight: '800' as const,
  },

});
