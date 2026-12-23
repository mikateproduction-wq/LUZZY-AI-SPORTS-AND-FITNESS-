import React, { useCallback, useEffect, useState } from 'react';
import { View, Text, Pressable, FlatList, StyleSheet, ActivityIndicator, SafeAreaView } from 'react-native';
import { Trophy } from 'lucide-react-native';
import { useRouter } from 'expo-router';

import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { CONTINENTS, getCountry, type Continent } from '@/data/countries';
import { CONTINENT_KEYS } from '@/constants/i18n';
import { EmptyState } from '@/components/EmptyState';
import { FriendsBoard } from '@/components/FriendsBoard';
import { fetchLeaderboard, type LeaderboardRow, type LeaderboardScope } from '@/lib/supabase';
import { touchHitSlop } from '@/lib/a11y';
import { logger } from '@/utils/logger';

export default function LeaderboardScreen() {
  const router = useRouter();
  const { profile } = useAuth();
  const { t } = useLanguage();
  const { theme } = useTheme();

  const [tab, setTab] = useState<'friends' | 'global'>('friends');
  const [scope, setScope] = useState<LeaderboardScope>('world');
  const [continent, setContinent] = useState<Continent>('europe');
  const [rows, setRows] = useState<LeaderboardRow[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [failed, setFailed] = useState<boolean>(false);

  const load = useCallback(async () => {
    setLoading(true);
    setFailed(false);
    const { data, error } = await fetchLeaderboard({
      scope,
      continent: scope === 'continent' ? continent : null,
      country: scope === 'country' ? profile?.country_code ?? null : null,
      limit: 100,
    });
    if (error) {
      logger.error('[Leaderboard] fetch failed', { status: error.status, code: error.code });
      setRows([]);
      setFailed(true);
    } else {
      setRows(data ?? []);
    }
    setLoading(false);
  }, [scope, continent, profile?.country_code]);

  useEffect(() => {
    load();
  }, [load]);

  const chip = (active: boolean) => ({
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: active ? theme.colors.primary : theme.colors.border,
    backgroundColor: active ? theme.colors.primary : theme.colors.surface,
  });

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: theme.colors.background }]}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} accessibilityRole="button" hitSlop={touchHitSlop(20)}>
          <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('common.back')}</Text>
        </Pressable>
        <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">{t('leaderboard.title')}</Text>
      </View>

      <View style={styles.chips}>
        {(['friends', 'global'] as const).map((key) => (
          <Pressable
            key={key}
            style={chip(tab === key)}
            onPress={() => setTab(key)}
            accessibilityRole="tab"
            accessibilityState={{ selected: tab === key }}
            hitSlop={touchHitSlop(34)}
          >
            <Text style={{ color: tab === key ? '#FFFFFF' : theme.colors.text }}>
              {t(key === 'friends' ? 'leaderboard.tabFriends' : 'leaderboard.world')}
            </Text>
          </Pressable>
        ))}
      </View>

      {tab !== 'global' ? (
        <FriendsBoard />
      ) : (
        <>
      <View style={styles.chips}>
        <Pressable
          style={chip(scope === 'world')}
          onPress={() => setScope('world')}
          accessibilityRole="button"
          accessibilityState={{ selected: scope === 'world' }}
          hitSlop={touchHitSlop(34)}
        >
          <Text style={{ color: scope === 'world' ? '#FFFFFF' : theme.colors.text }}>{t('leaderboard.world')}</Text>
        </Pressable>
        <Pressable
          style={chip(scope === 'continent')}
          onPress={() => setScope('continent')}
          accessibilityRole="button"
          accessibilityState={{ selected: scope === 'continent' }}
          hitSlop={touchHitSlop(34)}
        >
          <Text style={{ color: scope === 'continent' ? '#FFFFFF' : theme.colors.text }}>{t('leaderboard.continent')}</Text>
        </Pressable>
        <Pressable
          style={chip(scope === 'country')}
          onPress={() => setScope('country')}
          accessibilityRole="button"
          accessibilityState={{ selected: scope === 'country' }}
          hitSlop={touchHitSlop(34)}
        >
          <Text style={{ color: scope === 'country' ? '#FFFFFF' : theme.colors.text }}>{t('leaderboard.country')}</Text>
        </Pressable>
      </View>

      {scope === 'continent' ? (
        <View style={styles.chips}>
          {CONTINENTS.map((c) => (
            <Pressable
              key={c}
              style={chip(continent === c)}
              onPress={() => setContinent(c)}
              accessibilityRole="button"
              accessibilityState={{ selected: continent === c }}
              hitSlop={touchHitSlop(34)}
            >
              <Text style={{ color: continent === c ? '#FFFFFF' : theme.colors.text }}>{t(CONTINENT_KEYS[c])}</Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      {loading ? (
        <View style={styles.loadingRow}>
          <ActivityIndicator size="small" color={theme.colors.primary} />
          <Text style={{ color: theme.colors.textSecondary }}>{t('common.loading')}</Text>
        </View>
      ) : failed ? (
        <View style={styles.center}>
          <Text style={{ color: theme.colors.textSecondary, marginBottom: 12 }}>{t('leaderboard.error')}</Text>
          <Pressable onPress={load} accessibilityRole="button" hitSlop={touchHitSlop(20)}>
            <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('common.retry')}</Text>
          </Pressable>
        </View>
      ) : (
        <FlatList
          data={rows}
          keyExtractor={(item) => `${item.rank}-${item.pseudo}`}
          ListEmptyComponent={
            <EmptyState
              icon={Trophy}
              title={t('leaderboard.emptyTitle')}
              message={t('leaderboard.empty')}
              actionLabel={t('common.refresh')}
              onAction={load}
            />
          }
          renderItem={({ item }) => (
            <View style={[styles.row, { borderBottomColor: theme.colors.border }]}>
              <Text style={[styles.rank, { color: theme.colors.textSecondary }]}>{item.rank}</Text>
              <View style={styles.flex}>
                <Text style={{ color: theme.colors.text, fontWeight: '600' }}>{item.pseudo}</Text>
                <Text style={{ color: theme.colors.textSecondary, fontSize: 12 }}>
                  {getCountry(item.country_code)?.name ?? item.country_code}
                </Text>
              </View>
              <Text style={{ color: theme.colors.primary, fontWeight: '700' }}>
                {item.xp} XP
              </Text>
            </View>
          )}
        />
      )}
        </>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  flex: { flex: 1 },
  header: { paddingHorizontal: 20, paddingTop: 8, gap: 8 },
  title: { fontSize: 26, fontWeight: '700' },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, paddingHorizontal: 20, paddingVertical: 12 },
  loadingRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 10, marginTop: 40 },
  center: { alignItems: 'center', marginTop: 40, paddingHorizontal: 20 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: StyleSheet.hairlineWidth,
    gap: 12,
  },
  rank: { width: 36, fontWeight: '700', textAlign: 'center' },
});
