import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  Alert,
  Image,
  Animated,
  ActivityIndicator,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import * as ImagePicker from 'expo-image-picker';
import { User as UserIcon, Save, Edit, Camera, Trophy, Shield, Star, Diamond, Settings } from 'lucide-react-native';
import { useFocusEffect, useRouter } from 'expo-router';

import { SocialLinks } from '@/components/SocialLinks';
import { useProfile } from '@/contexts/ProfileContext';
import { useAuth } from '@/contexts/AuthContext';
import { getAvatarSignedUrl, mimeTypeFromUri, uploadAvatar, MAX_AVATAR_BYTES, type AvatarFailure } from '@/lib/avatar';
import { OwnProfileSection } from '@/components/OwnProfileSection';
import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useDialog } from '@/components/DialogProvider';
import { touchHitSlop } from '@/lib/a11y';
import { Gender, FitnessLevel, FitnessGoal, ActivityLevel, Rank } from '@/types/fitness';
import { logger } from '@/utils/logger';
import { clampInt, sanitizeText } from '@/utils/validation';
import { AnimatedNumber } from '@/components/AnimatedNumber';
import { BounceOnChange } from '@/components/BounceOnChange';
import { PressScale } from '@/components/PressScale';
import { useReduceMotion } from '@/hooks/useReduceMotion';

const RANK_COLORS: Record<Rank, { bg: string; accent: string; glow: string }> = {
  bronze: { bg: '#CD7F32', accent: '#8B5A2B', glow: '#CD7F3240' },
  silver: { bg: '#C0C0C0', accent: '#808080', glow: '#C0C0C040' },
  gold: { bg: '#FFD700', accent: '#DAA520', glow: '#FFD70040' },
  diamond: { bg: '#B9F2FF', accent: '#00CED1', glow: '#B9F2FF40' },
};

const RANK_ICONS: Record<Rank, React.ComponentType<{ color: string; size: number }>> = {
  bronze: Shield,
  silver: Star,
  gold: Trophy,
  diamond: Diamond,
};

interface SelectOptionProps {
  label: string;
  isSelected: boolean;
  disabled: boolean;
  onPress: () => void;
}

function SelectOption({ label, isSelected, disabled, onPress }: SelectOptionProps) {
  const { theme } = useTheme();
  return (
    <TouchableOpacity
      style={[
        styles.optionButton,
        {
          backgroundColor: isSelected ? theme.colors.accent : theme.colors.surface,
          borderColor: isSelected ? theme.colors.primary : theme.colors.border,
        },
      ]}
      onPress={onPress}
      disabled={disabled}
      hitSlop={touchHitSlop(44)}
      accessibilityRole="button"
      accessibilityState={{ selected: isSelected, disabled }}
    >
      <Text style={[styles.optionText, { color: isSelected ? theme.colors.onAccent : theme.colors.text }]}>{label}</Text>
    </TouchableOpacity>
  );
}

export default function ProfileScreen() {
  const { theme } = useTheme();
  const { profile, updateProfile, xp, rankInfo } = useProfile();
  const { t } = useLanguage();
  const { showError } = useDialog();
  const { profile: authProfile, user } = useAuth();
  const router = useRouter();
  const [isEditing, setIsEditing] = useState(!profile);
  const [age, setAge] = useState(profile?.age?.toString() || '');
  const [height, setHeight] = useState(profile?.height?.toString() || '');
  const [weight, setWeight] = useState(profile?.weight?.toString() || '');
  const [gender, setGender] = useState<Gender>(profile?.gender || 'male');
  const [fitnessLevel, setFitnessLevel] = useState<FitnessLevel>(
    profile?.fitnessLevel || 'beginner'
  );
  const [fitnessGoal, setFitnessGoal] = useState<FitnessGoal>(
    profile?.fitnessGoal || 'general_health'
  );
  const [activityLevel, setActivityLevel] = useState<ActivityLevel>(
    profile?.activityLevel || 'sedentary'
  );
  const [medicalRestrictions, setMedicalRestrictions] = useState(
    profile?.medicalRestrictions || ''
  );

  const reduceMotion = useReduceMotion();
  const [rankProgressAnim] = useState(() => new Animated.Value(0));
  const [rankGlowAnim] = useState(() => new Animated.Value(0));

  // L'écran est monté dès l'ouverture de l'app : le formulaire suit le profil quand il arrive
  // (stockage local, puis serveur), sans écraser une modification en cours.
  const [seenProfile, setSeenProfile] = useState(profile);
  if (profile !== seenProfile) {
    setSeenProfile(profile);
    if (profile && (!seenProfile || !isEditing)) {
      setAge(profile.age?.toString() || '');
      setHeight(profile.height?.toString() || '');
      setWeight(profile.weight?.toString() || '');
      setGender(profile.gender || 'male');
      setFitnessLevel(profile.fitnessLevel || 'beginner');
      setFitnessGoal(profile.fitnessGoal || 'general_health');
      setActivityLevel(profile.activityLevel || 'sedentary');
      setMedicalRestrictions(profile.medicalRestrictions || '');
      setIsEditing(false);
    }
  }

  useEffect(() => {
    if (reduceMotion) {
      rankProgressAnim.setValue(rankInfo.progress);
      return;
    }
    const animation = Animated.timing(rankProgressAnim, {
      toValue: rankInfo.progress,
      duration: 1200,
      useNativeDriver: false,
    });
    animation.start();
    return () => animation.stop();
  }, [rankInfo.progress, rankProgressAnim, reduceMotion]);

  // Le halo ne tourne que lorsque l'écran est affiché, sur le fil natif.
  useFocusEffect(
    useCallback(() => {
      if (reduceMotion) return;
      const loop = Animated.loop(
        Animated.sequence([
          Animated.timing(rankGlowAnim, { toValue: 1, duration: 2000, useNativeDriver: true }),
          Animated.timing(rankGlowAnim, { toValue: 0, duration: 2000, useNativeDriver: true }),
        ])
      );
      loop.start();
      return () => loop.stop();
    }, [rankGlowAnim, reduceMotion])
  );

  const rankColors = RANK_COLORS[rankInfo.rank];
  const RankIcon = RANK_ICONS[rankInfo.rank];

  const rankLabel = useMemo(() => {
    const labels: Record<Rank, string> = {
      bronze: t('profile.rankBronze'),
      silver: t('profile.rankSilver'),
      gold: t('profile.rankGold'),
      diamond: t('profile.rankDiamond'),
    };
    return labels[rankInfo.rank];
  }, [rankInfo.rank, t]);

  const progressBarWidth = rankProgressAnim.interpolate({
    inputRange: [0, 1],
    outputRange: ['0%', '100%'],
  });

  const glowOpacity = rankGlowAnim.interpolate({
    inputRange: [0, 1],
    outputRange: [0.3, 0.8],
  });

  const [isSavingPhoto, setIsSavingPhoto] = useState(false);
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const avatarRetried = useRef(false);
  const userId = user?.id ?? null;
  const avatarInitial = authProfile?.first_name?.trim().charAt(0).toUpperCase() ?? '';

  /** Recharge l'URL signée (valable 60 minutes) de la photo depuis le stockage. */
  const loadAvatar = useCallback(async () => {
    if (!userId) {
      setAvatarUrl(null);
      return;
    }
    const result = await getAvatarSignedUrl(userId);
    setAvatarUrl(result.ok ? result.url : null);
  }, [userId]);

  useEffect(() => {
    void loadAvatar();
  }, [loadAvatar]);

  const avatarErrorText = useCallback(
    (reason: AvatarFailure): string => {
      switch (reason) {
        case 'too_large':
          return t('avatar.tooLarge');
        case 'unsupported_type':
          return t('avatar.unsupported');
        case 'invalid_signature':
          return t('avatar.invalidSignature');
        case 'type_mismatch':
          return t('avatar.typeMismatch');
        case 'read_failed':
          return t('avatar.readFailed');
        case 'unauthorized':
        case 'invalid_user':
          return t('avatar.unauthorized');
        case 'network':
          return t('avatar.network');
        default:
          return t('avatar.server');
      }
    },
    [t]
  );

  const applyPickedPhoto = useCallback(
    async (asset: ImagePicker.ImagePickerAsset) => {
      if (!userId) {
        void showError(t('avatar.unauthorized'), t('profile.permissionTitle'));
        return;
      }
      if (typeof asset.fileSize === 'number' && asset.fileSize > MAX_AVATAR_BYTES) {
        void showError(t('avatar.tooLarge'), t('profile.permissionTitle'));
        return;
      }

      setIsSavingPhoto(true);
      try {
        const result = await uploadAvatar(userId, asset.uri, asset.mimeType ?? mimeTypeFromUri(asset.uri));
        if (!result.ok) {
          void showError(avatarErrorText(result.reason), t('profile.permissionTitle'));
          return;
        }
        avatarRetried.current = false;
        await loadAvatar();
      } catch (e) {
        logger.error('[Profile] photo upload error', e);
        void showError(t('avatar.server'), t('profile.permissionTitle'));
      } finally {
        setIsSavingPhoto(false);
      }
    },
    [avatarErrorText, loadAvatar, t, userId, showError]
  );

  const pickImage = useCallback(async () => {
    try {
      const permissionResult = await ImagePicker.requestMediaLibraryPermissionsAsync();

      if (permissionResult.granted === false) {
        void showError(t('profile.permissionMessage'), t('profile.permissionTitle'));
        return;
      }

      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Images,
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.6,
      });

      if (!result.canceled && result.assets[0]) {
        await applyPickedPhoto(result.assets[0]);
      }
    } catch (e) {
      logger.error('[Profile] pickImage error', e);
      void showError(t('avatar.pickError'), t('profile.permissionTitle'));
    }
  }, [applyPickedPhoto, showError, t]);

  const takePhoto = useCallback(async () => {
    try {
      const permissionResult = await ImagePicker.requestCameraPermissionsAsync();
      if (permissionResult.granted === false) {
        void showError(t('profile.permissionMessage'), t('profile.permissionTitle'));
        return;
      }

      const result = await ImagePicker.launchCameraAsync({
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.6,
      });

      if (!result.canceled && result.assets[0]) {
        await applyPickedPhoto(result.assets[0]);
      }
    } catch (e) {
      logger.error('[Profile] takePhoto error', e);
      void showError(t('avatar.cameraError'), t('profile.permissionTitle'));
    }
  }, [applyPickedPhoto, showError, t]);

  const handleAvatarPress = useCallback(() => {
    Alert.alert(
      t('profile.title'),
      undefined,
      [
        { text: t('avatar.takePhoto'), onPress: () => void takePhoto() },
        { text: t('avatar.pickGallery'), onPress: () => void pickImage() },
        { text: t('common.cancel'), style: 'cancel' },
      ]
    );
  }, [pickImage, t, takePhoto]);

  const handleSave = () => {
    // Server-mirrored validation: bounds enforced again before persisting
    // (CWE-20) — the UI is never trusted as the only guard.
    const safeRestrictions = sanitizeText(medicalRestrictions);
    const safeAge = clampInt(age, 10, 100, NaN as unknown as number);
    if (Number.isNaN(safeAge)) {
      void showError(t('profile.errorAge'));
      return;
    }
    const safeHeight = clampInt(height, 80, 250, NaN as unknown as number);
    if (Number.isNaN(safeHeight)) {
      void showError(t('profile.errorHeight'));
      return;
    }
    const safeWeight = clampInt(weight, 25, 400, NaN as unknown as number);
    if (Number.isNaN(safeWeight)) {
      void showError(t('profile.errorWeight'));
      return;
    }

    void updateProfile({
      ...profile,
      age: safeAge,
      height: safeHeight,
      weight: safeWeight,
      gender,
      fitnessLevel,
      fitnessGoal,
      activityLevel,
      medicalRestrictions: safeRestrictions,
    });

    setIsEditing(false);
    void showError(t('profile.successMessage'), t('profile.successTitle'));
  };

  return (
    <View style={{ flex: 1 }}>
      <SafeAreaView style={[styles.container, { backgroundColor: theme.colors.background }]} edges={['top']}>
      <View style={styles.header}>
        <View style={styles.headerText}>
          <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header" numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.7}>{t('profile.title')}</Text>
          <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
            {t('profile.subtitle')}
          </Text>
        </View>
        <View style={styles.headerActions}>
          <TouchableOpacity
            style={[styles.settingsButton, { backgroundColor: theme.colors.surface }]}
            onPress={() => router.push('/settings')}
            activeOpacity={0.7}
            accessibilityRole="button"
            accessibilityLabel={t('profile.openSettings')}
          >
            <Settings color={theme.colors.text} size={20} />
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.editButton, { backgroundColor: theme.colors.surface }]}
            onPress={() => setIsEditing(!isEditing)}
            accessibilityRole="button"
            accessibilityLabel={isEditing ? t('a11y.cancelEdit') : t('a11y.editProfile')}
            hitSlop={touchHitSlop(40)}
          >
            <Edit color={theme.colors.primary} size={20} />
          </TouchableOpacity>
        </View>
      </View>

      <ScrollView
        style={styles.content}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <TouchableOpacity
          style={styles.avatarWrapper}
          onPress={handleAvatarPress}
          accessibilityRole="button"
          accessibilityLabel={t('a11y.changeAvatar')}
          accessibilityState={{ busy: isSavingPhoto, disabled: isSavingPhoto }}
          activeOpacity={0.8}
          disabled={isSavingPhoto}
        >
          <BounceOnChange trigger={avatarUrl ?? ''}>
            <View style={[styles.avatarContainer, { backgroundColor: theme.colors.accent }]}>
              {isSavingPhoto ? (
                <ActivityIndicator color={theme.colors.onAccent} />
              ) : avatarUrl ? (
                <Image
                  source={{ uri: avatarUrl }}
                  accessibilityLabel={t('a11y.avatar')}
                  style={styles.avatarImage}
                  onError={() => {
                    if (!avatarRetried.current) {
                      avatarRetried.current = true;
                      void loadAvatar();
                    }
                  }}
                />
              ) : avatarInitial ? (
                <Text style={[styles.avatarInitial, { color: theme.colors.onAccent }]}>{avatarInitial}</Text>
              ) : (
                <UserIcon color={theme.colors.onAccent} size={48} />
              )}
            </View>
          </BounceOnChange>
          <View style={[styles.cameraIconContainer, { backgroundColor: theme.colors.accent, borderColor: theme.colors.background }]}>
            <Camera color={theme.colors.onAccent} size={18} />
          </View>
        </TouchableOpacity>

        <OwnProfileSection />

        <View style={[styles.rankCard, { backgroundColor: theme.colors.surface }]}>
          <Animated.View
            style={[
              styles.rankGlow,
              {
                backgroundColor: rankColors.glow,
                opacity: glowOpacity,
              },
            ]}
          />
          <View style={styles.rankHeader}>
            <BounceOnChange trigger={rankInfo.rank}>
              <View style={[styles.rankBadge, { backgroundColor: rankColors.bg + '25' }]}>
                <RankIcon color={rankColors.bg} size={28} />
              </View>
            </BounceOnChange>
            <View style={styles.rankHeaderText}>
              <Text style={[styles.rankLabel, { color: theme.colors.textSecondary }]}>
                {t('profile.rank')}
              </Text>
              <Text style={[styles.rankName, { color: theme.colors.text }]}>
                {rankLabel}
              </Text>
            </View>
            <View style={[styles.xpBadge, { backgroundColor: theme.colors.primary + '15' }]}>
              <AnimatedNumber
                value={xp}
                format={(value) => `${value} XP`}
                style={[styles.xpBadgeText, { color: theme.colors.primary }]}
              />
            </View>
          </View>

          <View style={styles.rankProgressSection}>
            <View style={[styles.rankProgressBg, { backgroundColor: theme.colors.border }]}>
              <Animated.View
                style={[
                  styles.rankProgressFill,
                  {
                    backgroundColor: rankColors.bg,
                    width: progressBarWidth,
                  },
                ]}
              />
            </View>
            <Text style={[styles.rankProgressText, { color: theme.colors.textSecondary }]}>
              {rankInfo.xpToNext > 0
                ? t('profile.xpToNext', { xp: String(rankInfo.xpToNext) })
                : t('profile.maxRank')}
            </Text>
          </View>

          <View style={styles.rankTiers}>
            {(['bronze', 'silver', 'gold', 'diamond'] as Rank[]).map((r) => {
              const isActive = r === rankInfo.rank;
              const isPast = RANK_COLORS[r] && getRankOrder(r) < getRankOrder(rankInfo.rank);
              const tierColor = RANK_COLORS[r];
              return (
                <View
                  key={r}
                  style={[
                    styles.rankTierItem,
                    {
                      backgroundColor: isActive
                        ? tierColor.bg + '20'
                        : isPast
                        ? tierColor.bg + '10'
                        : theme.colors.background,
                      borderColor: isActive ? tierColor.bg : 'transparent',
                      borderWidth: isActive ? 1.5 : 0,
                    },
                  ]}
                >
                  <View style={[styles.rankTierDot, { backgroundColor: isPast || isActive ? tierColor.bg : theme.colors.border }]} />
                  <Text
                    style={[
                      styles.rankTierText,
                      {
                        color: isActive || isPast ? theme.colors.text : theme.colors.textSecondary,
                        fontWeight: isActive ? '700' as const : '500' as const,
                      },
                    ]}
                  >
                    {t(`profile.rank${r.charAt(0).toUpperCase() + r.slice(1)}` as any)}
                  </Text>
                </View>
              );
            })}
          </View>

          <PressScale
            style={[styles.leaderboardButton, { backgroundColor: theme.colors.accent }]}
            onPress={() => router.push('/leaderboard')}
            accessibilityRole="button"
          >
            <Trophy color={theme.colors.onAccent} size={18} />
            <Text style={[styles.leaderboardButtonText, { color: theme.colors.onAccent }]}>{t('leaderboard.open')}</Text>
          </PressScale>
        </View>

        <View style={styles.form}>
          <View style={styles.row}>
            <View style={[styles.field, styles.halfField]}>
              <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.age')}</Text>
              <TextInput
                style={[
                  styles.input,
                  {
                    backgroundColor: theme.colors.surface,
                    color: theme.colors.text,
                    borderColor: theme.colors.border,
                  },
                ]}
                value={age}
                onChangeText={setAge}
                placeholder={t('profile.agePlaceholder')}
                accessibilityLabel={t('profile.age')}
                placeholderTextColor={theme.colors.textSecondary}
                keyboardType="numeric"
                editable={isEditing}
              />
            </View>

            <View style={[styles.field, styles.halfField]}>
              <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.height')}</Text>
              <TextInput
                style={[
                  styles.input,
                  {
                    backgroundColor: theme.colors.surface,
                    color: theme.colors.text,
                    borderColor: theme.colors.border,
                  },
                ]}
                value={height}
                onChangeText={setHeight}
                placeholder={t('profile.heightPlaceholder')}
                accessibilityLabel={t('profile.height')}
                placeholderTextColor={theme.colors.textSecondary}
                keyboardType="numeric"
                editable={isEditing}
              />
            </View>
          </View>

          <View style={styles.field}>
            <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.weight')}</Text>
            <TextInput
              style={[
                styles.input,
                {
                  backgroundColor: theme.colors.surface,
                  color: theme.colors.text,
                  borderColor: theme.colors.border,
                },
              ]}
              value={weight}
              onChangeText={setWeight}
              placeholder={t('profile.weightPlaceholder')}
              accessibilityLabel={t('profile.weight')}
              placeholderTextColor={theme.colors.textSecondary}
              keyboardType="numeric"
              editable={isEditing}
            />
          </View>

          <View style={styles.field}>
            <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.gender')}</Text>
            <View style={styles.optionsRow}>
              <SelectOption
                label={t('profile.gender.male')}
                disabled={!isEditing}
                isSelected={gender === 'male'}
                onPress={() => setGender('male')}
              />
              <SelectOption
                label={t('profile.gender.female')}
                disabled={!isEditing}
                isSelected={gender === 'female'}
                onPress={() => setGender('female')}
              />
              <SelectOption
                label={t('profile.gender.other')}
                disabled={!isEditing}
                isSelected={gender === 'other'}
                onPress={() => setGender('other')}
              />
            </View>
          </View>

          <View style={styles.field}>
            <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.fitnessLevel')}</Text>
            <View style={styles.optionsColumn}>
              <SelectOption
                label={t('profile.fitnessLevel.beginner')}
                disabled={!isEditing}
                isSelected={fitnessLevel === 'beginner'}
                onPress={() => setFitnessLevel('beginner')}
              />
              <SelectOption
                label={t('profile.fitnessLevel.intermediate')}
                disabled={!isEditing}
                isSelected={fitnessLevel === 'intermediate'}
                onPress={() => setFitnessLevel('intermediate')}
              />
              <SelectOption
                label={t('profile.fitnessLevel.expert')}
                disabled={!isEditing}
                isSelected={fitnessLevel === 'expert'}
                onPress={() => setFitnessLevel('expert')}
              />
            </View>
          </View>

          <View style={styles.field}>
            <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.fitnessGoal')}</Text>
            <View style={styles.optionsColumn}>
              <SelectOption
                label={t('profile.fitnessGoal.weightLoss')}
                disabled={!isEditing}
                isSelected={fitnessGoal === 'weight_loss'}
                onPress={() => setFitnessGoal('weight_loss')}
              />
              <SelectOption
                label={t('profile.fitnessGoal.muscleGain')}
                disabled={!isEditing}
                isSelected={fitnessGoal === 'muscle_gain'}
                onPress={() => setFitnessGoal('muscle_gain')}
              />
              <SelectOption
                label={t('profile.fitnessGoal.endurance')}
                disabled={!isEditing}
                isSelected={fitnessGoal === 'endurance'}
                onPress={() => setFitnessGoal('endurance')}
              />
              <SelectOption
                label={t('profile.fitnessGoal.flexibility')}
                disabled={!isEditing}
                isSelected={fitnessGoal === 'flexibility'}
                onPress={() => setFitnessGoal('flexibility')}
              />
              <SelectOption
                label={t('profile.fitnessGoal.generalHealth')}
                disabled={!isEditing}
                isSelected={fitnessGoal === 'general_health'}
                onPress={() => setFitnessGoal('general_health')}
              />
            </View>
          </View>

          <View style={styles.field}>
            <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.activityLevel')}</Text>
            <View style={styles.optionsColumn}>
              <SelectOption
                label={t('profile.activityLevel.sedentary')}
                disabled={!isEditing}
                isSelected={activityLevel === 'sedentary'}
                onPress={() => setActivityLevel('sedentary')}
              />
              <SelectOption
                label={t('profile.activityLevel.lightlyActive')}
                disabled={!isEditing}
                isSelected={activityLevel === 'lightly_active'}
                onPress={() => setActivityLevel('lightly_active')}
              />
              <SelectOption
                label={t('profile.activityLevel.moderatelyActive')}
                disabled={!isEditing}
                isSelected={activityLevel === 'moderately_active'}
                onPress={() => setActivityLevel('moderately_active')}
              />
              <SelectOption
                label={t('profile.activityLevel.veryActive')}
                disabled={!isEditing}
                isSelected={activityLevel === 'very_active'}
                onPress={() => setActivityLevel('very_active')}
              />
              <SelectOption
                label={t('profile.activityLevel.extremelyActive')}
                disabled={!isEditing}
                isSelected={activityLevel === 'extremely_active'}
                onPress={() => setActivityLevel('extremely_active')}
              />
            </View>
          </View>

          <View style={styles.field}>
            <Text style={[styles.label, { color: theme.colors.text }]}>{t('profile.medicalRestrictions')}</Text>
            <TextInput
              style={[
                styles.input,
                styles.textArea,
                {
                  backgroundColor: theme.colors.surface,
                  color: theme.colors.text,
                  borderColor: theme.colors.border,
                },
              ]}
              value={medicalRestrictions}
              onChangeText={setMedicalRestrictions}
              placeholder={t('profile.medicalRestrictionsPlaceholder')}
              accessibilityLabel={t('profile.medicalRestrictions')}
              placeholderTextColor={theme.colors.textSecondary}
              multiline
              numberOfLines={4}
              editable={isEditing}
            />
          </View>

          {isEditing && (
            <TouchableOpacity
              style={[styles.saveButton, { backgroundColor: theme.colors.accent }]}
              onPress={handleSave}
              accessibilityRole="button"
            >
              <Save color={theme.colors.onAccent} size={20} />
              <Text style={[styles.saveButtonText, { color: theme.colors.onAccent }]}>{t('profile.saveProfile')}</Text>
            </TouchableOpacity>
          )}
        </View>

        <View style={[styles.socialCard, { backgroundColor: theme.colors.surface }]}>
          <Text style={[styles.socialTitle, { color: theme.colors.textSecondary }]}>{t('social.followUs')}</Text>
          <SocialLinks />
        </View>

      </ScrollView>

      </SafeAreaView>
    </View>
  );
}

function getRankOrder(rank: Rank): number {
  const order: Record<Rank, number> = { bronze: 0, silver: 1, gold: 2, diamond: 3 };
  return order[rank];
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    paddingHorizontal: 20,
    paddingTop: 16,
    paddingBottom: 24,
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
  headerActions: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  settingsButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: 'center',
    alignItems: 'center',
  },
  editButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
  },
  content: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 32,
  },
  avatarWrapper: {
    alignSelf: 'center' as const,
    marginBottom: 24,
    position: 'relative' as const,
  },
  avatarContainer: {
    width: 100,
    height: 100,
    borderRadius: 50,
    justifyContent: 'center',
    alignItems: 'center',
    overflow: 'hidden' as const,
  },
  avatarImage: {
    width: '100%',
    height: '100%',
  },
  avatarInitial: {
    fontSize: 44,
    fontWeight: '700',
  },
  cameraIconContainer: {
    position: 'absolute' as const,
    bottom: 32,
    right: 0,
    width: 32,
    height: 32,
    borderRadius: 16,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 2,
  },
  rankCard: {
    borderRadius: 20,
    padding: 20,
    marginBottom: 24,
    overflow: 'hidden' as const,
  },
  rankGlow: {
    position: 'absolute' as const,
    top: -40,
    right: -40,
    width: 160,
    height: 160,
    borderRadius: 80,
  },
  rankHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
  },
  rankBadge: {
    width: 52,
    height: 52,
    borderRadius: 16,
    justifyContent: 'center',
    alignItems: 'center',
  },
  rankHeaderText: {
    flex: 1,
    marginLeft: 14,
  },
  rankLabel: {
    fontSize: 12,
    fontWeight: '600' as const,
    textTransform: 'uppercase' as const,
    letterSpacing: 1,
    marginBottom: 2,
  },
  rankName: {
    fontSize: 22,
    fontWeight: '800' as const,
    letterSpacing: -0.3,
  },
  xpBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
  },
  xpBadgeText: {
    fontSize: 13,
    fontWeight: '700' as const,
  },
  rankProgressSection: {
    marginBottom: 16,
  },
  rankProgressBg: {
    height: 10,
    borderRadius: 5,
    overflow: 'hidden' as const,
    marginBottom: 8,
  },
  rankProgressFill: {
    height: '100%',
    borderRadius: 5,
  },
  rankProgressText: {
    fontSize: 12,
    fontWeight: '500' as const,
  },
  leaderboardButton: {
    flexDirection: 'row' as const,
    alignItems: 'center' as const,
    justifyContent: 'center' as const,
    gap: 8,
    marginTop: 16,
    minHeight: 48,
    borderRadius: 12,
  },
  leaderboardButtonText: {
    fontSize: 15,
    fontWeight: '700' as const,
  },
  rankTiers: {
    flexDirection: 'row',
    gap: 8,
  },
  rankTierItem: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 8,
    paddingHorizontal: 6,
    borderRadius: 10,
    gap: 4,
  },
  rankTierDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
  },
  rankTierText: {
    fontSize: 10,
  },
  form: {
    gap: 20,
  },
  field: {
    gap: 8,
  },
  halfField: {
    flex: 1,
  },
  row: {
    flexDirection: 'row',
    gap: 12,
  },
  label: {
    fontSize: 14,
    fontWeight: '600' as const,
  },
  input: {
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderRadius: 12,
    fontSize: 16,
    borderWidth: 1,
  },
  optionsRow: {
    flexDirection: 'row',
    gap: 8,
  },
  optionsColumn: {
    gap: 8,
  },
  optionButton: {
    flex: 1,
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 1,
  },
  optionText: {
    fontSize: 14,
    fontWeight: '600' as const,
  },
  saveButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 16,
    borderRadius: 12,
    gap: 8,
    marginTop: 12,
  },
  saveButtonText: {
    fontSize: 16,
    fontWeight: '600' as const,
  },
  textArea: {
    minHeight: 90,
    paddingTop: 14,
    textAlignVertical: 'top' as const,
  },
  socialCard: {
    borderRadius: 20,
    padding: 20,
    marginTop: 24,
    gap: 14,
  },
  socialTitle: {
    fontSize: 11,
    fontWeight: '700' as const,
    letterSpacing: 1.5,
    textAlign: 'center' as const,
    textTransform: 'uppercase' as const,
  },
});
