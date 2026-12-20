import React, { useState, useMemo, useCallback, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Image,
  Animated,
  Modal,
  FlatList,
  RefreshControl,
  type GestureResponderEvent,
  type ListViewToken,
  LayoutAnimation,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { router } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { Search, Heart, Zap, Target, Wind, Trophy, Flame, Clock, Medal, X, ChevronRight } from 'lucide-react-native';

import { EXERCISES } from '@/data/exercises';
import { useQuery } from '@tanstack/react-query';
import { fetchExerciseCatalog } from '@/lib/catalog';
import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';
import type { Key as TranslationKey } from '@/constants/i18n';
import { getExerciseTranslation } from '@/data/exerciseTranslations';
import { Exercise, ExerciseCategory, FitnessLevel } from '@/types/fitness';
import { SPORTS, SPORT_NAMES } from '@/constants/sports';
import { useResponsive } from '@/hooks/useResponsive';
import { getGridItemWidth } from '@/lib/responsive';
import { touchHitSlop } from '@/lib/a11y';
import { EmptyState } from '@/components/EmptyState';
import { AnimatedReveal } from '@/components/AnimatedReveal';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { PressScale } from '@/components/PressScale';
import { SkeletonRow } from '@/components/SkeletonRow';
import { FavoriteButton } from '@/components/FavoriteButton';

const SPORT_GRID_GAP = 10;
const SCREEN_HORIZONTAL_PADDING = 16;
const SKELETON_ROW_COUNT = 6;
/** Décalage entre deux lignes de la cascade initiale, et nombre maximal de lignes décalées. */
const REVEAL_STAGGER_MS = 40;
const REVEAL_MAX_STAGGER_ROWS = 8;
const ROW_VIEWABILITY_CONFIG = { itemVisiblePercentThreshold: 30 };

function getDailyChallenges(catalog: Exercise[]) {
  const now = new Date();
  const dayOfYear = Math.floor((now.getTime() - new Date(now.getFullYear(), 0, 0).getTime()) / 86400000);
  const seed = dayOfYear * 137 + now.getFullYear() * 31;
  const shuffled = [...catalog].sort((a, b) => {
    const ha = ((seed ^ a.id.charCodeAt(0) * 17) % 100);
    const hb = ((seed ^ b.id.charCodeAt(0) * 17) % 100);
    return ha - hb;
  });
  return shuffled.slice(0, 3);
}

const LEVELS: { id: FitnessLevel | 'all'; nameKey: TranslationKey }[] = [
  { id: 'all', nameKey: 'exercises.levelAll' },
  { id: 'beginner', nameKey: 'profile.fitnessLevel.beginner' },
  { id: 'intermediate', nameKey: 'profile.fitnessLevel.intermediate' },
  { id: 'expert', nameKey: 'profile.fitnessLevel.expert' },
];

const CATEGORIES: { id: ExerciseCategory | 'all'; nameKey: TranslationKey; icon: typeof Target }[] = [
  { id: 'all', nameKey: 'exercises.categoryAll', icon: Target },
  { id: 'cardio', nameKey: 'exercises.categoryCardio', icon: Zap },
  { id: 'strength', nameKey: 'exercises.categoryStrength', icon: Target },
  { id: 'yoga', nameKey: 'exercises.categoryYoga', icon: Heart },
  { id: 'stretching', nameKey: 'exercises.categoryMobility', icon: Wind },
];

interface ExerciseRowProps {
  exercise: Exercise;
  revealed: boolean;
  revealDelay: number;
}

function ExerciseRow({ exercise, revealed, revealDelay }: ExerciseRowProps) {
  const { theme } = useTheme();
  const { language, t } = useLanguage();
  // Une ligne déjà révélée puis remontée par la liste virtualisée s'affiche sans rejouer l'animation.
  const [revealedAtMount] = useState<boolean>(revealed);

  const translation = getExerciseTranslation(exercise.id, language);
  const displayName = translation?.name ?? exercise.name;
  const displayMuscles = translation?.targetMuscles ?? exercise.targetMuscles;
  const levelDots = exercise.difficulty === 'beginner' ? 1 : exercise.difficulty === 'intermediate' ? 2 : 3;

  return (
    <AnimatedReveal delay={revealDelay} play={revealed} instant={revealedAtMount}>
      <PressScale
        style={[styles.exerciseCard, { borderBottomColor: theme.colors.border }]}
        onPress={() => router.push(`/exercise/${exercise.id}` as any)}
        accessibilityRole="button"
        testID={`exercise.card.${exercise.id}`}
      >
        <Image source={{ uri: exercise.imageUrl }} style={styles.exerciseThumb} resizeMode="cover" accessible={false} />
        <View style={styles.exerciseContent}>
          <Text style={[styles.exerciseName, { color: theme.colors.text }]} numberOfLines={1}>{displayName}</Text>
          <Text style={[styles.exerciseMeta, { color: theme.colors.textSecondary }]} numberOfLines={1}>
            {exercise.duration} min · {t('exercise.musclesCount', { count: String(displayMuscles.length) })}
          </Text>
          <View style={styles.boltsRow}>
            {[1, 2, 3].map((i) => (
              <Zap
                key={i}
                size={13}
                color={i <= levelDots ? theme.colors.primary : theme.colors.border}
                fill={i <= levelDots ? theme.colors.primary : 'transparent'}
              />
            ))}
          </View>
        </View>
        <FavoriteButton exerciseKey={exercise.id} size={18} />
        <ChevronRight size={18} color={theme.colors.textSecondary} />
      </PressScale>
    </AnimatedReveal>
  );
}

export default function ExercisesScreen() {
  const { theme, themeOpacity } = useTheme();
  const layout = useResponsive();
  const sportColumns = layout.columns;
  const sheetWidth = layout.contentMaxWidth ? Math.min(layout.width, layout.contentMaxWidth) : layout.width;
  const sportCardWidth = getGridItemWidth(
    sheetWidth - SCREEN_HORIZONTAL_PADDING * 2,
    sportColumns,
    SPORT_GRID_GAP,
  );
  const challengeCardWidth = layout.breakpoint === 'compact' ? 138 : 168;
  const { language, t } = useLanguage();
  const [selectedCategory, setSelectedCategory] = useState<ExerciseCategory | 'all'>('all');
  const [selectedLevel, setSelectedLevel] = useState<FitnessLevel | 'all'>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const reduceMotion = useReduceMotion();
  const [focusAnim] = useState(() => new Animated.Value(0));
  const searchWidth = focusAnim.interpolate({ inputRange: [0, 1], outputRange: ['92%', '100%'] });
  const animateLayout = useCallback(() => {
    if (!reduceMotion) LayoutAnimation.configureNext(LayoutAnimation.Presets.easeInEaseOut);
  }, [reduceMotion]);
  const setSearchFocus = useCallback((focused: boolean) => {
    if (reduceMotion) {
      focusAnim.setValue(focused ? 1 : 0);
      return;
    }
    Animated.timing(focusAnim, { toValue: focused ? 1 : 0, duration: 250, useNativeDriver: false }).start();
  }, [focusAnim, reduceMotion]);
  const [selectedSport, setSelectedSport] = useState<string | null>(null);
  const { refreshProfile } = useAuth();
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    try {
      await refreshProfile();
    } finally {
      setRefreshing(false);
    }
  }, [refreshProfile]);
  const [showSportPicker, setShowSportPicker] = useState<boolean>(false);

  // Read-only catalog from Supabase merged over the local bundle
  // (local data is used immediately and serves as the offline fallback).
  const catalogQuery = useQuery({
    queryKey: ['exercises', 'catalog'],
    queryFn: fetchExerciseCatalog,
    staleTime: 10 * 60 * 1000,
  });
  const catalog = catalogQuery.data?.exercises ?? EXERCISES;
  const dailyChallenges = useMemo(() => getDailyChallenges(catalog), [catalog]);

  const sportExerciseIds = useMemo<Set<string> | null>(() => {
    if (!selectedSport) return null;
    const sport = SPORTS.find(s => s.id === selectedSport);
    return sport ? new Set(sport.exerciseIds) : null;
  }, [selectedSport]);

  const getSportName = useCallback((sportId: string): string => {
    const names = SPORT_NAMES[sportId];
    return names?.[language] ?? names?.en ?? sportId;
  }, [language]);

  const filteredExercises = useMemo(() => {
    const normalizedSearch = searchQuery.trim().toLowerCase();
    return catalog.filter((exercise) => {
      const matchesCategory = selectedCategory === 'all' || exercise.category === selectedCategory;
      const matchesLevel = selectedLevel === 'all' || exercise.difficulty === selectedLevel;
      const translation = getExerciseTranslation(exercise.id, language);
      const displayName = translation?.name ?? exercise.name;
      const matchesSearch = !normalizedSearch || displayName.toLowerCase().includes(normalizedSearch);
      const matchesSport = !sportExerciseIds || sportExerciseIds.has(exercise.id);
      return matchesCategory && matchesLevel && matchesSearch && matchesSport;
    });
  }, [language, searchQuery, selectedCategory, selectedLevel, sportExerciseIds, catalog]);

  const [listFade] = useState(() => new Animated.Value(0));
  const [listSlide] = useState(() => new Animated.Value(12));

  useEffect(() => {
    listFade.setValue(0);
    listSlide.setValue(12);
    Animated.parallel([
      Animated.timing(listFade, { toValue: 1, duration: 300, useNativeDriver: true }),
      Animated.timing(listSlide, { toValue: 0, duration: 300, useNativeDriver: true }),
    ]).start();
  }, [selectedCategory, selectedLevel, selectedSport, searchQuery, listFade, listSlide]);

  // Lignes déjà révélées, avec leur délai. Une ligne n'est révélée qu'une fois :
  // son retour dans la liste ne rejoue pas l'animation.
  const [revealedRows, setRevealedRows] = useState<ReadonlyMap<string, number>>(() => new Map());
  // Passe à vrai dès que l'utilisateur fait défiler : les lignes qui entrent ensuite n'attendent pas la cascade.
  const scrolledRef = useRef(false);

  const onViewableItemsChanged = useCallback(({ viewableItems }: { viewableItems: ListViewToken[] }) => {
    setRevealedRows((previous) => {
      let next: Map<string, number> | null = null;
      for (const token of viewableItems) {
        const index = token.index;
        if (!token.isViewable || index === undefined || previous.has(token.item.id)) continue;
        if (next?.has(token.item.id)) continue;
        next ??= new Map(previous);
        const delay = scrolledRef.current ? 0 : Math.min(index, REVEAL_MAX_STAGGER_ROWS) * REVEAL_STAGGER_MS;
        next.set(token.item.id, delay);
      }
      return next ?? previous;
    });
  }, []);

  return (
    <Animated.View style={{ flex: 1, opacity: themeOpacity }}>
      <SafeAreaView style={[styles.container, { backgroundColor: theme.colors.background }]} edges={['top']}>
        <View style={styles.header}>
          <Text style={[styles.title, { color: theme.colors.text }]} numberOfLines={2} accessibilityRole="header">{t('exercises.homeTitle')}</Text>
          <View style={styles.headerBadges}>
            <View style={styles.flameBadge}>
              <Flame size={16} color="#FF4D4D" fill="#FF4D4D" />
            </View>
            <View style={[styles.countPill, { backgroundColor: theme.colors.primary + '14', borderColor: theme.colors.primary + '35' }]}>
              <Text style={[styles.countValue, { color: theme.colors.primary }]}>{filteredExercises.length}</Text>
            </View>
          </View>
        </View>

        <View style={styles.searchContainer}>
          <Animated.View style={[styles.searchBox, { width: searchWidth, backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}>
            <Search color={theme.colors.textSecondary} size={19} />
            <TextInput
              style={[styles.searchInput, { color: theme.colors.text }]}
              placeholder={t('exercises.searchPlaceholder')}
              accessibilityLabel={t('exercises.searchPlaceholder')}
              placeholderTextColor={theme.colors.textSecondary}
              value={searchQuery}
              onChangeText={setSearchQuery}
              returnKeyType="search"
              onFocus={() => setSearchFocus(true)}
              onBlur={() => setSearchFocus(false)}
            />
          </Animated.View>
        </View>

        <View style={styles.sportSection}>
          <PressScale
            style={[
              styles.sportPickerBtn,
              {
                backgroundColor: selectedSport ? theme.colors.primary + '15' : theme.colors.surface,
                borderColor: selectedSport ? theme.colors.primary : theme.colors.border,
              },
            ]}
            onPress={() => setShowSportPicker(true)}
            hitSlop={touchHitSlop(46)}
            accessibilityRole="button"
          >
            <View style={[styles.sportIconBubble, { backgroundColor: selectedSport ? theme.colors.primary + '18' : theme.colors.background }]}> 
              <Medal size={15} color={selectedSport ? theme.colors.primary : theme.colors.textSecondary} />
            </View>
            <Text style={[styles.sportPickerText, { color: selectedSport ? theme.colors.primary : theme.colors.text }]}>
              {selectedSport ? getSportName(selectedSport) : t('exercises.bySport')}
            </Text>
            {selectedSport ? (
              <TouchableOpacity
                onPress={(e: GestureResponderEvent) => { e.stopPropagation(); setSelectedSport(null); }}
                accessibilityRole="button"
                accessibilityLabel={t('a11y.clearSport')}
                hitSlop={touchHitSlop(14)}
              >
                <X size={14} color={theme.colors.textSecondary} />
              </TouchableOpacity>
            ) : (
              <ChevronRight size={16} color={theme.colors.textSecondary} />
            )}
          </PressScale>
        </View>

        <Modal visible={showSportPicker} animationType="slide" transparent onRequestClose={() => setShowSportPicker(false)}>
          <View style={styles.modalOverlay}>
            <View
              style={[
                styles.modalContent,
                {
                  width: sheetWidth,
                  alignSelf: 'center',
                  backgroundColor: theme.colors.background,
                },
              ]}
            > 
              <View style={styles.modalHandle} />
              <View style={styles.modalHeader}>
                <View>
                  <Text style={[styles.modalTitle, { color: theme.colors.text }]} accessibilityRole="header">{t('exercises.pickSport')}</Text>
                  <Text style={[styles.modalSubtitle, { color: theme.colors.textSecondary }]}>{t('exercises.pickSportDesc')}</Text>
                </View>
                <TouchableOpacity
                  onPress={() => setShowSportPicker(false)}
                  style={[styles.modalClose, { backgroundColor: theme.colors.surface }]}
                  accessibilityRole="button"
                  accessibilityLabel={t('common.close')}
                  hitSlop={touchHitSlop(38)}
                >
                  <X size={20} color={theme.colors.text} />
                </TouchableOpacity>
              </View>
              <FlatList
                key={`cols-${sportColumns}`}
                data={SPORTS}
                keyExtractor={(item) => item.id}
                numColumns={sportColumns}
                contentContainerStyle={styles.sportGrid}
                columnWrapperStyle={styles.sportGridRow}
                showsVerticalScrollIndicator={false}
                renderItem={({ item: sport }) => {
                  const isActive = selectedSport === sport.id;
                  return (
                    <TouchableOpacity
                      style={[
                        styles.sportCard,
                        {
                          width: sportCardWidth,
                          backgroundColor: isActive ? theme.colors.primary + '15' : theme.colors.surface,
                          borderColor: isActive ? theme.colors.primary : theme.colors.border,
                        },
                      ]}
                      onPress={() => {
                        animateLayout();
                        setSelectedSport(sport.id);
                        setShowSportPicker(false);
                      }}
                      activeOpacity={0.82}
                      accessibilityRole="button"
                      accessibilityState={{ selected: isActive }}
                    >
                      <Text style={styles.sportEmoji}>{sport.emoji}</Text>
                      <Text style={[styles.sportName, { color: isActive ? theme.colors.primary : theme.colors.text }]} numberOfLines={2}>
                        {getSportName(sport.id)}
                      </Text>
                    </TouchableOpacity>
                  );
                }}
              />
            </View>
          </View>
        </Modal>

        <View style={styles.challengesSection}>
          <View style={styles.challengesHeader}>
            <View style={styles.challengesTitleRow}>
              <Trophy color="#F59E0B" size={15} />
              <Text style={[styles.challengesTitle, { color: theme.colors.text }]}>{t('exercises.dailyChallenges')}</Text>
            </View>
            <View style={styles.challengesBadge}>
              <Text style={styles.challengesBadgeText}>3</Text>
            </View>
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.challengesScroll}>
            {dailyChallenges.map((ch) => {
              const tr = getExerciseTranslation(ch.id, language);
              const name = tr?.name ?? ch.name;
              return (
                <PressScale
                  key={ch.id}
                  style={[styles.challengeCard, { width: challengeCardWidth, backgroundColor: theme.colors.surface, borderColor: '#F59E0B30' }]}
                  onPress={() => router.push(`/exercise/${ch.id}` as any)}
                  accessibilityRole="button"
                  testID={`challenge.${ch.id}`}
                >
                  <View style={styles.challengeImageWrap}>
                    <Image source={{ uri: ch.imageUrl }} style={styles.challengeImg} accessible={false} />
                    <LinearGradient colors={['transparent', 'rgba(0,0,0,0.48)']} style={styles.challengeGradient} />
                  </View>
                  <View style={styles.challengeCardBody}>
                    <Text style={[styles.challengeName, { color: theme.colors.text }]} numberOfLines={1}>{name}</Text>
                    <View style={styles.challengeStats}>
                      <View style={styles.challengeStat}>
                        <Clock size={10} color={theme.colors.textSecondary} />
                        <Text style={[styles.challengeStatText, { color: theme.colors.textSecondary }]}>{ch.duration}m</Text>
                      </View>
                      <View style={styles.challengeStat}>
                        <Flame size={10} color={theme.colors.textSecondary} />
                        <Text style={[styles.challengeStatText, { color: theme.colors.textSecondary }]}>{ch.caloriesBurn} cal</Text>
                      </View>
                    </View>
                  </View>
                </PressScale>
              );
            })}
          </ScrollView>
        </View>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          style={styles.levelsScroll}
          contentContainerStyle={styles.categoriesContent}
          testID="exercises.levels"
        >
          {LEVELS.map((level) => {
            const isSelected = selectedLevel === level.id;
            return (
              <TouchableOpacity
                key={level.id}
                style={[
                  styles.levelChip,
                  {
                    backgroundColor: isSelected ? theme.colors.primary : theme.colors.surface,
                    borderColor: isSelected ? theme.colors.primary : theme.colors.border,
                  },
                ]}
                onPress={() => {
                  animateLayout();
                  setSelectedLevel(level.id);
                }}
                accessibilityRole="button"
                accessibilityState={{ selected: isSelected }}
                hitSlop={touchHitSlop(34)}
                testID={`exercises.level.${level.id}`}
                activeOpacity={0.84}
              >
                <Text style={[styles.categoryText, { color: isSelected ? '#FFFFFF' : theme.colors.text }]}>{t(level.nameKey)}</Text>
              </TouchableOpacity>
            );
          })}
        </ScrollView>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          style={styles.categoriesScroll}
          contentContainerStyle={styles.categoriesContent}
          testID="exercises.categories"
        >
          {CATEGORIES.map((category) => {
            const Icon = category.icon;
            const isSelected = selectedCategory === category.id;
            return (
              <TouchableOpacity
                key={category.id}
                style={[
                  styles.categoryChip,
                  {
                    backgroundColor: isSelected ? theme.colors.primary : theme.colors.surface,
                    borderColor: isSelected ? theme.colors.primary : theme.colors.border,
                  },
                ]}
                onPress={() => {
                  animateLayout();
                  setSelectedCategory(category.id);
                }}
                accessibilityRole="button"
                accessibilityState={{ selected: isSelected }}
                hitSlop={touchHitSlop(34)}
                testID={`exercises.category.${category.id}`}
                activeOpacity={0.84}
              >
                <Icon color={isSelected ? '#FFFFFF' : theme.colors.text} size={17} />
                <Text style={[styles.categoryText, { color: isSelected ? '#FFFFFF' : theme.colors.text }]}>{t(category.nameKey)}</Text>
              </TouchableOpacity>
            );
          })}
        </ScrollView>

        <Animated.View style={{ flex: 1, opacity: listFade, transform: [{ translateY: listSlide }] }}>
          {catalogQuery.isPending ? (
            <View
              style={[styles.exercisesList, styles.exercisesContent]}
              accessibilityRole="progressbar"
              accessibilityLabel={t('common.loading')}
            >
              {Array.from({ length: SKELETON_ROW_COUNT }, (_, index) => (
                <SkeletonRow key={index} />
              ))}
            </View>
          ) : (
            <FlatList
              data={filteredExercises}
              keyExtractor={(exercise) => exercise.id}
              renderItem={({ item }) => (
                <ExerciseRow
                  exercise={item}
                  revealed={revealedRows.has(item.id)}
                  revealDelay={revealedRows.get(item.id) ?? 0}
                />
              )}
              refreshControl={
                <RefreshControl
                  refreshing={refreshing}
                  onRefresh={() => void handleRefresh()}
                  tintColor={theme.colors.primary}
                  colors={[theme.colors.primary]}
                />
              }
              style={styles.exercisesList}
              contentContainerStyle={styles.exercisesContent}
              showsVerticalScrollIndicator={false}
              onScrollBeginDrag={() => {
                scrolledRef.current = true;
              }}
              onViewableItemsChanged={onViewableItemsChanged}
              viewabilityConfig={ROW_VIEWABILITY_CONFIG}
              ListEmptyComponent={
                <EmptyState
                  icon={Search}
                  title={t('exercises.emptyTitle')}
                  message={t('exercises.emptyMessage')}
                  actionLabel={t('exercises.resetFilters')}
                  onAction={() => {
                    setSelectedCategory('all');
                    setSelectedLevel('all');
                    setSearchQuery('');
                    setSelectedSport(null);
                  }}
                />
              }
            />
          )}
        </Animated.View>
      </SafeAreaView>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    paddingHorizontal: 20,
    paddingTop: 14,
    paddingBottom: 12,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  title: {
    flex: 1,
    fontSize: 19,
    fontWeight: '900' as const,
    letterSpacing: -0.3,
    textTransform: 'uppercase' as const,
  },
  headerBadges: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  flameBadge: {
    width: 30,
    height: 30,
    borderRadius: 15,
    alignItems: 'center',
    justifyContent: 'center',
  },
  countPill: {
    minWidth: 34,
    borderRadius: 14,
    borderWidth: 1,
    paddingHorizontal: 8,
    paddingVertical: 5,
    alignItems: 'center',
  },
  countValue: {
    fontSize: 13,
    fontWeight: '900' as const,
  },
  sportSection: {
    paddingHorizontal: 20,
    marginBottom: 10,
  },
  sportPickerBtn: {
    minHeight: 46,
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 9,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 16,
    borderWidth: 1,
  },
  sportIconBubble: {
    width: 30,
    height: 30,
    borderRadius: 15,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sportPickerText: {
    flex: 1,
    fontSize: 13,
    fontWeight: '800' as const,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'flex-end' as const,
  },
  modalContent: {
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    maxHeight: '78%' as const,
    paddingBottom: 30,
  },
  modalHandle: {
    width: 42,
    height: 5,
    borderRadius: 3,
    backgroundColor: 'rgba(150,150,150,0.35)',
    alignSelf: 'center',
    marginTop: 10,
  },
  modalHeader: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    justifyContent: 'space-between' as const,
    paddingHorizontal: 20,
    paddingTop: 18,
    paddingBottom: 14,
    gap: 14,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: '800' as const,
    letterSpacing: -0.3,
  },
  modalSubtitle: {
    fontSize: 12,
    marginTop: 3,
  },
  modalClose: {
    width: 38,
    height: 38,
    borderRadius: 19,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sportGrid: {
    paddingHorizontal: SCREEN_HORIZONTAL_PADDING,
    paddingBottom: 20,
  },
  sportGridRow: {
    justifyContent: 'space-between' as const,
    marginBottom: 10,
  },
  sportCard: {
    padding: 16,
    borderRadius: 18,
    borderWidth: 1,
    alignItems: 'center' as const,
    gap: 8,
  },
  sportEmoji: {
    fontSize: 32,
  },
  sportName: {
    fontSize: 13,
    fontWeight: '700' as const,
    textAlign: 'center' as const,
  },
  challengesSection: {
    marginBottom: 11,
  },
  challengesHeader: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    justifyContent: 'space-between' as const,
    paddingHorizontal: 20,
    marginBottom: 8,
  },
  challengesTitleRow: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 7,
  },
  challengesTitle: {
    fontSize: 14,
    fontWeight: '800' as const,
  },
  challengesBadge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 12,
    backgroundColor: '#F59E0B20',
  },
  challengesBadgeText: {
    fontSize: 11,
    fontWeight: '800' as const,
    color: '#F59E0B',
  },
  challengesScroll: {
    paddingHorizontal: 20,
    gap: 10,
  },
  challengeCard: {
    borderRadius: 16,
    overflow: 'hidden' as const,
    borderWidth: 1,
  },
  challengeImageWrap: {
    height: 72,
  },
  challengeImg: {
    width: '100%',
    height: '100%',
  },
  challengeGradient: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
  },
  challengeCardBody: {
    padding: 9,
    gap: 5,
  },
  challengeName: {
    fontSize: 12,
    fontWeight: '800' as const,
    lineHeight: 15,
  },
  challengeStats: {
    flexDirection: 'row' as const,
    gap: 8,
  },
  challengeStat: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    gap: 2,
  },
  challengeStatText: {
    fontSize: 10,
    fontWeight: '600' as const,
  },
  searchContainer: {
    paddingHorizontal: 20,
    marginBottom: 9,
  },
  searchBox: {
    minHeight: 46,
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 14,
    borderRadius: 16,
    gap: 10,
    borderWidth: 1,
  },
  searchInput: {
    flex: 1,
    fontSize: 14,
    fontWeight: '500' as const,
  },
  levelsScroll: {
    maxHeight: 38,
    marginBottom: 7,
  },
  categoriesScroll: {
    maxHeight: 42,
    marginBottom: 10,
  },
  categoriesContent: {
    paddingHorizontal: 20,
    gap: 7,
  },
  levelChip: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 13,
    paddingVertical: 8,
    borderRadius: 18,
    borderWidth: 1,
  },
  categoryChip: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 13,
    paddingVertical: 8,
    borderRadius: 20,
    gap: 6,
    borderWidth: 1,
  },
  categoryText: {
    fontSize: 13,
    fontWeight: '800' as const,
  },
  exercisesList: {
    flex: 1,
  },
  exercisesContent: {
    paddingHorizontal: 20,
    paddingBottom: 22,
  },
  exerciseCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    paddingVertical: 12,
    borderBottomWidth: 1,
  },
  exerciseThumb: {
    width: 68,
    height: 68,
    borderRadius: 16,
  },
  exerciseContent: {
    flex: 1,
    gap: 4,
  },
  exerciseName: {
    fontSize: 15,
    fontWeight: '800' as const,
    letterSpacing: -0.2,
  },
  exerciseMeta: {
    fontSize: 12.5,
    fontWeight: '500' as const,
  },
  boltsRow: {
    flexDirection: 'row',
    gap: 3,
    marginTop: 2,
  },
});
