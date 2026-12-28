import React, { useCallback, useState } from 'react';
import { RANK_LABEL_KEYS } from '@/constants/ranks';
import { AnimatedReveal } from '@/components/AnimatedReveal';
import { AnimatedNumber } from '@/components/AnimatedNumber';
import { SpinningLogo } from '@/components/SpinningLogo';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { touchHitSlop } from '@/lib/a11y';
import { router } from 'expo-router';
import { Dumbbell, Timer, User, Flame, Clock, Trophy, ChevronRight } from 'lucide-react-native';

import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useAuth } from '@/contexts/AuthContext';
import { useActivity } from '@/contexts/ActivityContext';
import { EXERCISES } from '@/data/exercises';
import WeatherCard from '@/components/WeatherCard';
import { StepsCard } from '@/components/StepsCard';
import { HomeGoals } from '@/components/HomeGoals';
import { PressScale } from '@/components/PressScale';
import { BounceOnChange } from '@/components/BounceOnChange';


export default function HomeScreen() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { rankInfo } = useProfile();
  const { profile: accountProfile, refreshProfile } = useAuth();
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await refreshProfile();
    } finally {
      setRefreshing(false);
    }
  }, [refreshProfile]);
  const { today, streak } = useActivity();

  const displayName = accountProfile?.first_name || t('home.defaultUser');
  const greeting = `${t('home.greeting')} ${displayName}`;

  return (
    <View style={{ flex: 1 }}>
      <SafeAreaView style={[styles.container, { backgroundColor: theme.colors.background }]} edges={['top']}>
        <ScrollView
          showsVerticalScrollIndicator={false}
          contentContainerStyle={styles.scrollContent}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={() => void handleRefresh()}
              tintColor={theme.colors.primary}
              colors={[theme.colors.primary]}
            />
          }
        >
          <View>
            <View style={styles.header}>
              <View style={styles.headerLeft}>
                <Text style={[styles.greeting, { color: theme.colors.text }]} accessibilityRole="header">{greeting}</Text>
                <Text style={[styles.appName, { color: theme.colors.textSecondary }]}>{t('home.appName')}</Text>
              </View>
              <View style={styles.headerRight}>
                {streak > 0 && (
                  <BounceOnChange trigger={streak}>
                    <View
                      style={[styles.streakBadge, { backgroundColor: theme.colors.surface }]}
                      accessible
                      accessibilityLabel={t('streak.a11y', { count: String(streak) })}
                    >
                      <Flame size={16} color={theme.colors.streak} fill={theme.colors.streak} />
                      <Text style={[styles.streakText, { color: theme.colors.text }]}>
                        {streak} {t('streak.label')}
                      </Text>
                    </View>
                  </BounceOnChange>
                )}
              <TouchableOpacity
                style={[styles.rankBadge, { backgroundColor: theme.colors.surface }]}
                accessibilityRole="button"
                accessibilityLabel={`${t('profile.rank')} ${t(RANK_LABEL_KEYS[rankInfo.rank])}`}
                hitSlop={touchHitSlop(32)}
                onPress={() => router.push('/(tabs)/profile')}
              >
                <Trophy size={16} color={rankInfo.rank === 'diamond' ? '#00CED1' : rankInfo.rank === 'gold' ? '#FFD700' : rankInfo.rank === 'silver' ? '#C0C0C0' : '#CD7F32'} />
                <Text style={[styles.rankText, { color: theme.colors.text }]}>
                  {t(RANK_LABEL_KEYS[rankInfo.rank])}
                </Text>
              </TouchableOpacity>
              </View>
            </View>

            {refreshing && (
              <View style={styles.refreshRow}>
                <SpinningLogo spinning size={26} />
              </View>
            )}

            <View style={[styles.statsRow, { backgroundColor: theme.colors.surface }]}>
              <View style={styles.statBlock}>
                <View style={[styles.statIconWrap, { backgroundColor: theme.colors.primary + '15' }]}>
                  <Flame size={16} color={theme.colors.primary} />
                </View>
                <AnimatedNumber value={today.totalCalories} style={[styles.statValue, { color: theme.colors.text }]} />
                <Text style={[styles.statLabel, { color: theme.colors.textSecondary }]}>{t('home.activityLabel')}</Text>
              </View>
              <View style={[styles.statDivider, { backgroundColor: theme.colors.border }]} />
              <View style={styles.statBlock}>
                <View style={[styles.statIconWrap, { backgroundColor: '#10B98115' }]}>
                  <Dumbbell size={16} color="#10B981" />
                </View>
                <AnimatedNumber value={today.exercisesCompleted} style={[styles.statValue, { color: theme.colors.text }]} />
                <Text style={[styles.statLabel, { color: theme.colors.textSecondary }]}>{t('home.workoutsLabel')}</Text>
              </View>
              <View style={[styles.statDivider, { backgroundColor: theme.colors.border }]} />
              <View style={styles.statBlock}>
                <View style={[styles.statIconWrap, { backgroundColor: theme.colors.info + '15' }]}>
                  <Clock size={16} color={theme.colors.info} />
                </View>
                <AnimatedNumber value={today.exerciseMinutes} style={[styles.statValue, { color: theme.colors.text }]} />
                <Text style={[styles.statLabel, { color: theme.colors.textSecondary }]}>{t('home.minutesLabel')}</Text>
              </View>
            </View>

            <HomeGoals />

            <WeatherCard />

            <AnimatedReveal delay={80}>
              <StepsCard />
            </AnimatedReveal>

            <Text style={[styles.sectionTitle, { color: theme.colors.text }]} accessibilityRole="header">{t('home.quickActions')}</Text>

            <AnimatedReveal delay={160}>
            <PressScale
                style={[styles.actionCard, { backgroundColor: theme.colors.surface }]}
                onPress={() => router.push('/(tabs)/exercises')}
                accessibilityRole="button"
              >
                <View style={[styles.actionIcon, { backgroundColor: theme.colors.primary + '15' }]}>
                  <Dumbbell size={22} color={theme.colors.primary} />
                </View>
                <View style={styles.actionContent}>
                  <Text style={[styles.actionTitle, { color: theme.colors.text }]}>{t('home.browseExercises')}</Text>
                  <Text style={[styles.actionSubtitle, { color: theme.colors.textSecondary }]}>
                    {t('home.workoutSubtitle', { count: String(EXERCISES.length) })}
                  </Text>
                </View>
                <ChevronRight size={20} color={theme.colors.textSecondary} />
              </PressScale>
            </AnimatedReveal>

            <AnimatedReveal delay={240}>
            <PressScale
                style={[styles.actionCard, { backgroundColor: theme.colors.surface }]}
                onPress={() => router.push('/timer')}
                accessibilityRole="button"
                accessibilityLabel={t('home.startTimer')}
              >
                <View style={[styles.actionIcon, { backgroundColor: theme.colors.info + '15' }]}>
                  <Timer size={22} color={theme.colors.info} />
                </View>
                <View style={styles.actionContent}>
                  <Text style={[styles.actionTitle, { color: theme.colors.text }]}>{t('home.startTimer')}</Text>
                  <Text style={[styles.actionSubtitle, { color: theme.colors.textSecondary }]}>
                    {t('home.timerSubtitle')}
                  </Text>
                </View>
                <ChevronRight size={20} color={theme.colors.textSecondary} />
              </PressScale>
            </AnimatedReveal>

            <AnimatedReveal delay={320}>
            <PressScale
                style={[styles.actionCard, { backgroundColor: theme.colors.surface }]}
                onPress={() => router.push('/leaderboard')}
                accessibilityRole="button"
              >
                <View style={[styles.actionIcon, { backgroundColor: theme.colors.primary + '15' }]}>
                  <Trophy size={22} color={theme.colors.primary} />
                </View>
                <View style={styles.actionContent}>
                  <Text style={[styles.actionTitle, { color: theme.colors.text }]}>{t('leaderboard.title')}</Text>
                  <Text style={[styles.actionSubtitle, { color: theme.colors.textSecondary }]}>
                    {t('leaderboard.subtitle')}
                  </Text>
                </View>
                <ChevronRight size={20} color={theme.colors.textSecondary} />
              </PressScale>
            </AnimatedReveal>

            <AnimatedReveal delay={400}>
            <PressScale
                style={[styles.actionCard, { backgroundColor: theme.colors.surface }]}
                onPress={() => router.push('/(tabs)/profile')}
                accessibilityRole="button"
              >
                <View style={[styles.actionIcon, { backgroundColor: theme.colors.gold + '15' }]}>
                  <User size={22} color={theme.colors.gold} />
                </View>
                <View style={styles.actionContent}>
                  <Text style={[styles.actionTitle, { color: theme.colors.text }]}>{t('home.myProfile')}</Text>
                  <Text style={[styles.actionSubtitle, { color: theme.colors.textSecondary }]}>
                    {t('home.profileSubtitle')}
                  </Text>
                </View>
                <ChevronRight size={20} color={theme.colors.textSecondary} />
              </PressScale>
            </AnimatedReveal>

            <View style={styles.bottomSpacer} />
          </View>
        </ScrollView>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 20,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 16,
    paddingBottom: 20,
  },
  headerLeft: {
    flex: 1,
  },
  greeting: {
    fontSize: 14,
    fontWeight: '500' as const,
    marginBottom: 2,
  },
  appName: {
    fontSize: 26,
    fontWeight: '900' as const,
    letterSpacing: 1,
  },
  rankBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
  },
  rankText: {
    fontSize: 12,
    fontWeight: '800' as const,
    letterSpacing: 0.5,
  },
  headerRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  streakBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
  },
  streakText: {
    fontSize: 12,
    fontWeight: '800' as const,
    letterSpacing: 0.5,
  },
  statsRow: {
    flexDirection: 'row',
    borderRadius: 20,
    padding: 18,
    marginBottom: 16,
    alignItems: 'center',
  },
  statBlock: {
    flex: 1,
    alignItems: 'center',
    gap: 6,
  },
  statIconWrap: {
    width: 36,
    height: 36,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  statValue: {
    fontSize: 22,
    fontWeight: '800' as const,
  },
  statLabel: {
    fontSize: 11,
    fontWeight: '500' as const,
  },
  statDivider: {
    width: 1,
    height: 44,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '700' as const,
    marginBottom: 12,
    marginTop: 8,
  },
  actionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderRadius: 16,
    marginBottom: 10,
    gap: 14,
  },
  actionIcon: {
    width: 48,
    height: 48,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
  },
  actionContent: {
    flex: 1,
    gap: 2,
  },
  actionTitle: {
    fontSize: 15,
    fontWeight: '700' as const,
  },
  actionSubtitle: {
    fontSize: 12,
  },
  introSection: {
    marginTop: 16,
  },
  introCard: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 14,
    borderRadius: 16,
    gap: 12,
  },
  refreshRow: { alignItems: 'center', marginBottom: 8 },
  introLogo: {
    width: 44,
    height: 44,
    borderRadius: 10,
  },
  introTextWrap: {
    flex: 1,
    gap: 2,
  },
  introTitle: {
    fontSize: 14,
    fontWeight: '700' as const,
  },
  introSubtitle: {
    fontSize: 12,
  },
  bottomSpacer: {
    height: 20,
  },
});
