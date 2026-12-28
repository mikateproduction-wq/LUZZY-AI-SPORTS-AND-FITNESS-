import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { ArrowLeft, ChevronDown, Trophy } from 'lucide-react-native';
import { useRouter } from 'expo-router';

import { CountryPickerModal } from '@/components/CountryPickerModal';
import { EmptyState } from '@/components/EmptyState';
import { FriendsBoard } from '@/components/FriendsBoard';
import { CONTINENT_KEYS, type Key } from '@/constants/i18n';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { CONTINENTS, getCountry, type Continent } from '@/data/countries';
import { touchHitSlop } from '@/lib/a11y';
import { fetchLeaderboard, type LeaderboardRow, type LeaderboardScope } from '@/lib/supabase';
import { countryFlag } from '@/utils/countryFlag';
import { logger } from '@/utils/logger';

type Tab = LeaderboardScope | 'friends';

const TABS: readonly { id: Tab; label: Key }[] = [
  { id: 'world', label: 'leaderboard.world' },
  { id: 'continent', label: 'leaderboard.continent' },
  { id: 'country', label: 'leaderboard.country' },
  { id: 'friends', label: 'leaderboard.tabFriends' },
];
const TOP_LIMIT = 100;

interface ChipProps {
  label: string;
  selected: boolean;
  onPress: () => void;
}

function Chip({ label, selected, onPress }: ChipProps) {
  const { theme } = useTheme();
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="tab"
      accessibilityState={{ selected }}
      hitSlop={touchHitSlop(36)}
      style={[
        styles.chip,
        {
          borderColor: selected ? theme.colors.primary : theme.colors.border,
          backgroundColor: selected ? theme.colors.accent : theme.colors.surface,
        },
      ]}
    >
      <Text style={[styles.chipText, { color: selected ? theme.colors.onAccent : theme.colors.text }]}>{label}</Text>
    </Pressable>
  );
}

function PlayerRow({ row }: { row: LeaderboardRow }) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  return (
    <View
      style={[
        styles.row,
        { borderBottomColor: theme.colors.border },
        row.is_me && { backgroundColor: theme.colors.primary + '15' },
      ]}
    >
      <Text style={[styles.rank, { color: row.rank <= 3 ? theme.colors.primary : theme.colors.textSecondary }]}>
        {row.rank}
      </Text>
      <View style={styles.flex}>
        <Text style={[styles.pseudo, { color: theme.colors.text }]} numberOfLines={1}>
          {row.is_me ? `${row.pseudo} (${t('friends.you')})` : row.pseudo}
        </Text>
        <Text style={[styles.country, { color: theme.colors.textSecondary }]} numberOfLines={1}>
          {`${countryFlag(row.country_code)} ${getCountry(row.country_code)?.name ?? row.country_code}`}
        </Text>
      </View>
      <Text style={[styles.xp, { color: theme.colors.text }]}>{`${row.xp} XP`}</Text>
    </View>
  );
}

export default function LeaderboardScreen() {
  const router = useRouter();
  const { profile } = useAuth();
  const { t } = useLanguage();
  const { theme } = useTheme();

  const homeCountry = profile?.country_code ?? null;
  const homeContinent = getCountry(homeCountry ?? '')?.continent ?? 'africa';

  const [tab, setTab] = useState<Tab>('world');
  const [chosenContinent, setChosenContinent] = useState<Continent | null>(null);
  const [chosenCountry, setChosenCountry] = useState<string | null>(null);
  const [pickerOpen, setPickerOpen] = useState<boolean>(false);
  const [rows, setRows] = useState<LeaderboardRow[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [failed, setFailed] = useState<boolean>(false);
  const requestRef = useRef<number>(0);

  // Par défaut : le continent et le pays du joueur.
  const continent = chosenContinent ?? homeContinent;
  const countryCode = chosenCountry ?? homeCountry;
  const country = countryCode ? getCountry(countryCode) : null;

  const load = useCallback(async () => {
    if (tab === 'friends') return;
    // Une réponse lente ne remplace jamais le classement demandé ensuite.
    const request = ++requestRef.current;
    setLoading(true);
    setFailed(false);
    const { data, error } = await fetchLeaderboard({
      scope: tab,
      continent: tab === 'continent' ? continent : null,
      country: tab === 'country' ? countryCode : null,
      limit: TOP_LIMIT,
    });
    if (request !== requestRef.current) return;
    if (error) logger.error('[Leaderboard] fetch failed', { status: error.status, code: error.code });
    setRows(data ?? []);
    setFailed(error !== null);
    setLoading(false);
  }, [tab, continent, countryCode]);

  useEffect(() => {
    void load();
  }, [load]);

  const goBack = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/(tabs)');
  };

  const me = rows.find((row) => row.is_me);
  const top = rows.filter((row) => row.rank <= TOP_LIMIT);
  // Pas d'invitation à se classer quand le joueur regarde un pays ou un continent qui n'est pas le sien.
  const eligible =
    tab === 'world' ||
    (tab === 'continent' && continent === homeContinent) ||
    (tab === 'country' && countryCode === homeCountry);

  return (
    <SafeAreaView style={[styles.flex, { backgroundColor: theme.colors.background }]}>
      <View style={styles.header}>
        <Pressable
          onPress={goBack}
          accessibilityRole="button"
          accessibilityLabel={t('common.back')}
          style={[styles.back, { backgroundColor: theme.colors.surface }]}
        >
          <ArrowLeft color={theme.colors.text} size={22} />
        </Pressable>
        <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header" numberOfLines={1}>
          {t('leaderboard.title')}
        </Text>
      </View>

      <View style={styles.chips} accessibilityRole="tablist">
        {TABS.map(({ id, label }) => (
          <Chip key={id} label={t(label)} selected={tab === id} onPress={() => setTab(id)} />
        ))}
      </View>

      {tab === 'friends' ? (
        <FriendsBoard />
      ) : (
        <>
          {tab === 'continent' && (
            <View style={styles.chips} accessibilityRole="tablist">
              {CONTINENTS.map((c) => (
                <Chip
                  key={c}
                  label={t(CONTINENT_KEYS[c])}
                  selected={continent === c}
                  onPress={() => setChosenContinent(c)}
                />
              ))}
            </View>
          )}
          {tab === 'country' && (
            <Pressable
              onPress={() => setPickerOpen(true)}
              accessibilityRole="button"
              accessibilityLabel={t('form.country')}
              accessibilityValue={{ text: country?.name ?? '' }}
              style={[styles.countryButton, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}
            >
              <Text style={[styles.flex, styles.pseudo, { color: theme.colors.text }]} numberOfLines={1}>
                {country ? `${countryFlag(country.code)}  ${country.name}` : t('form.countryPlaceholder')}
              </Text>
              <ChevronDown color={theme.colors.textSecondary} size={20} />
            </Pressable>
          )}

          {loading ? (
            <ActivityIndicator
              style={styles.center}
              color={theme.colors.primary}
              accessibilityLabel={t('common.loading')}
            />
          ) : failed ? (
            <View style={styles.center}>
              <Text style={{ color: theme.colors.textSecondary }}>{t('leaderboard.error')}</Text>
              <Pressable onPress={() => void load()} accessibilityRole="button" hitSlop={touchHitSlop(20)}>
                <Text style={[styles.retry, { color: theme.colors.primary }]}>{t('common.retry')}</Text>
              </Pressable>
            </View>
          ) : (
            <FlatList
              data={top}
              keyExtractor={(item) => `${item.rank}-${item.pseudo}`}
              renderItem={({ item }) => <PlayerRow row={item} />}
              ListEmptyComponent={
                <EmptyState
                  icon={Trophy}
                  title={t('leaderboard.emptyTitle')}
                  message={t('leaderboard.empty')}
                  actionLabel={t('common.refresh')}
                  onAction={() => void load()}
                />
              }
            />
          )}

          {!loading && !failed && (me || (eligible && top.length > 0)) && (
            <View style={[styles.footer, { backgroundColor: theme.colors.surface, borderTopColor: theme.colors.border }]}>
              {me ? (
                <>
                  <Text style={[styles.flex, styles.pseudo, { color: theme.colors.text }]}>{t('leaderboard.me')}</Text>
                  <Text style={[styles.xp, { color: theme.colors.primary }]}>{`#${me.rank}  ·  ${me.xp} XP`}</Text>
                </>
              ) : (
                <Text style={[styles.flex, { color: theme.colors.textSecondary }]}>{t('leaderboard.notRanked')}</Text>
              )}
            </View>
          )}
        </>
      )}

      <CountryPickerModal
        visible={pickerOpen}
        onClose={() => setPickerOpen(false)}
        onSelect={(selected) => {
          setChosenCountry(selected.code);
          setPickerOpen(false);
        }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 20, paddingTop: 12, paddingBottom: 4 },
  back: { width: 44, height: 44, borderRadius: 22, alignItems: 'center', justifyContent: 'center' },
  title: { flex: 1, fontSize: 26, fontWeight: '700' },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, paddingHorizontal: 20, paddingVertical: 8 },
  chip: { minHeight: 36, justifyContent: 'center', paddingHorizontal: 14, borderRadius: 999, borderWidth: 1 },
  chipText: { fontSize: 14, fontWeight: '600' },
  countryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    minHeight: 48,
    marginHorizontal: 20,
    marginVertical: 8,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderRadius: 12,
  },
  center: { alignItems: 'center', gap: 12, marginTop: 40, paddingHorizontal: 20 },
  retry: { fontSize: 15, fontWeight: '600' },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  rank: { width: 32, fontSize: 16, fontWeight: '700', textAlign: 'center', fontVariant: ['tabular-nums'] },
  pseudo: { fontSize: 15, fontWeight: '600' },
  country: { fontSize: 12, marginTop: 2 },
  xp: { fontSize: 15, fontWeight: '700', fontVariant: ['tabular-nums'] },
  footer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    minHeight: 56,
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
});
