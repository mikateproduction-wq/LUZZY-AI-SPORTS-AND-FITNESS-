import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { CheckCircle } from 'lucide-react-native';

import { useLanguage } from '@/contexts/LanguageContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useTheme } from '@/contexts/ThemeContext';
import type { SessionComparison } from '@/lib/sessionSummary';
import type { Rank } from '@/types/fitness';

export interface SessionResult {
  xp: number;
  duration: number;
  calories: number;
  weekDone: number;
  weekGoal: number;
  /** undefined : lecture en cours ; null : historique indisponible. */
  comparison: SessionComparison | null | undefined;
}

const RANK_KEYS = {
  bronze: 'profile.rankBronze',
  silver: 'profile.rankSilver',
  gold: 'profile.rankGold',
  diamond: 'profile.rankDiamond',
} as const;

const RANK_ORDER: Rank[] = ['bronze', 'silver', 'gold', 'diamond'];

export function SessionSummaryCard({ result }: { result: SessionResult }) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { rankInfo } = useProfile();
  const { comparison } = result;
  const nextRank = RANK_ORDER[RANK_ORDER.indexOf(rankInfo.rank) + 1];

  const lines: string[] = [
    `${result.duration} min · ${result.calories} ${t('activity.calories')} · +${result.xp} XP`,
  ];
  if (comparison === null) {
    lines.push(t('summary.offline'));
  } else if (comparison) {
    const { daysSinceLast, sessionNumber, truncated } = comparison;
    if (daysSinceLast === null) {
      lines.push(t('summary.first'));
    } else {
      lines.push(
        daysSinceLast === 0
          ? t('summary.today')
          : daysSinceLast === 1
            ? t('summary.yesterday')
            : t('summary.daysAgo', { days: String(daysSinceLast) })
      );
      lines.push(t(truncated ? 'summary.countMin' : 'summary.count', { count: String(sessionNumber) }));
    }
  }
  lines.push(t('summary.weekly', { done: String(result.weekDone), goal: String(result.weekGoal) }));
  lines.push(
    nextRank
      ? t('summary.nextRank', { xp: String(rankInfo.xpToNext), rank: t(RANK_KEYS[nextRank]) })
      : t('summary.maxRank')
  );

  return (
    <View
      style={[styles.card, { backgroundColor: theme.colors.success + '15', borderColor: theme.colors.success }]}
      accessibilityLiveRegion="polite"
    >
      <View style={styles.header}>
        <CheckCircle color={theme.colors.success} size={24} />
        <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">
          {t('summary.title')}
        </Text>
      </View>
      {lines.map((line, index) => (
        <Text key={index} style={[styles.line, { color: theme.colors.text }]}>
          {line}
        </Text>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { padding: 18, borderRadius: 20, borderWidth: 1.5, marginBottom: 28, gap: 6 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 4 },
  title: { fontSize: 17, fontWeight: '800' },
  line: { fontSize: 14, lineHeight: 20 },
});
