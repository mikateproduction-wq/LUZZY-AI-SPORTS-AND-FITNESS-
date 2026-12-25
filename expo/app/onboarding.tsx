import React, { useEffect, useMemo, useState } from 'react';
import {
  View,
  Text,
  TextInput,
  Pressable,
  ScrollView,
  Modal,
  FlatList,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  SafeAreaView,
  Animated,
  Switch,
} from 'react-native';
import { useRouter } from 'expo-router';

import { useAuth } from '@/contexts/AuthContext';
import { useNotifications } from '@/contexts/NotificationContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { UN_COUNTRIES, getCountry, type Country } from '@/data/countries';
import { countryFlag } from '@/utils/countryFlag';
import { CONTINENT_KEYS } from '@/constants/i18n';
import { createProfile, checkPseudoAvailable } from '@/lib/supabase';
import { validatePseudo, normalizePseudo, PSEUDO_MIN, PSEUDO_MAX } from '@/utils/pseudo';
import { sanitizeName } from '@/utils/validation';
import { touchHitSlop } from '@/lib/a11y';
import { logger } from '@/utils/logger';
import { AnimatedBar } from '@/components/AnimatedBar';
import { AnimatedCheck } from '@/components/AnimatedCheck';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { ShakeView } from '@/components/ShakeView';
import { Confetti } from '@/components/Confetti';

type PseudoState = 'idle' | 'checking' | 'available' | 'taken' | 'invalid' | 'error';

const PSEUDO_DEBOUNCE_MS = 400;
const NAME_MAX = 60;
const REMINDER_HOURS = [7, 9, 12, 18, 20] as const;
const WELCOME_DURATION_MS = 1600;

export default function OnboardingScreen() {
  const router = useRouter();
  const { user, refreshProfile, signOut } = useAuth();
  const { clearAllLocalData } = useProfile();
  const { t } = useLanguage();
  const { theme } = useTheme();

  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [pseudo, setPseudo] = useState('');
  const [pseudoState, setPseudoState] = useState<PseudoState>('idle');
  const [country, setCountry] = useState<Country | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const { enableReminders } = useNotifications();
  const [reminderOn, setReminderOn] = useState(false);
  const [reminderHour, setReminderHour] = useState<number>(18);
  const [countryQuery, setCountryQuery] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [pseudoShake, setPseudoShake] = useState(0);
  const [formError, setFormError] = useState<string | null>(null);
  const [welcomeVisible, setWelcomeVisible] = useState(false);
  const reduceMotion = useReduceMotion();
  const [welcomeOpacity] = useState(() => new Animated.Value(0));

  // Vérification du pseudo : validation locale d'abord, puis disponibilité en base après une pause.
  useEffect(() => {
    const value = normalizePseudo(pseudo);
    if (value.length === 0) {
      setPseudoState('idle');
      return;
    }
    if (validatePseudo(value) !== null) {
      setPseudoState('invalid');
      return;
    }
    setPseudoState('checking');
    let cancelled = false;
    const timer = setTimeout(async () => {
      const { available, error } = await checkPseudoAvailable(value);
      if (cancelled) return;
      if (error || available === null) {
        logger.error('[Onboarding] pseudo check failed', { status: error?.status });
        setPseudoState('error');
        return;
      }
      setPseudoState(available ? 'available' : 'taken');
      if (!available) setPseudoShake((count) => count + 1);
    }, PSEUDO_DEBOUNCE_MS);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [pseudo]);

  useEffect(() => {
    if (!welcomeVisible) return;
    if (reduceMotion) {
      welcomeOpacity.setValue(1);
      return;
    }
    Animated.timing(welcomeOpacity, { toValue: 1, duration: 250, useNativeDriver: true }).start();
  }, [reduceMotion, welcomeVisible, welcomeOpacity]);

  useEffect(() => {
    if (!welcomeVisible) return;
    const timer = setTimeout(() => {
      void refreshProfile().finally(() => router.replace('/(tabs)'));
    }, WELCOME_DURATION_MS);
    return () => clearTimeout(timer);
  }, [welcomeVisible, refreshProfile, router]);

  const filteredCountries = useMemo(() => {
    const q = countryQuery.trim().toLowerCase();
    if (!q) return UN_COUNTRIES;
    return UN_COUNTRIES.filter((c) => c.name.toLowerCase().includes(q) || c.code.toLowerCase() === q);
  }, [countryQuery]);

  const pseudoMessage: Record<PseudoState, string> = {
    idle: `${PSEUDO_MIN}–${PSEUDO_MAX}`,
    checking: t('onboarding.pseudoChecking'),
    available: t('onboarding.pseudoAvailable'),
    taken: t('form.pseudoTaken'),
    invalid: t('form.pseudoInvalid'),
    error: t('form.pseudoCheckFailed'),
  };
  const pseudoColor =
    pseudoState === 'available' ? theme.colors.success : pseudoState === 'idle' || pseudoState === 'checking'
      ? theme.colors.textSecondary
      : theme.colors.error ?? '#E5484D';

  const canSubmit =
    !submitting &&
    firstName.trim().length > 0 &&
    lastName.trim().length > 0 &&
    pseudoState === 'available' &&
    country !== null;

  const completedFields = [
    firstName.trim().length > 0,
    lastName.trim().length > 0,
    pseudoState === 'available',
    country !== null,
  ].filter(Boolean).length;

  const handleSubmit = async () => {
    if (!user || !canSubmit || !country) return;
    setFormError(null);
    if (!firstName.trim() || !lastName.trim()) {
      setFormError(t('form.requiredNames'));
      return;
    }
    if (!country) {
      setFormError(t('form.requiredCountry'));
      return;
    }
    setSubmitting(true);
    try {
      const { error } = await createProfile(user.id, {
        firstName: sanitizeName(firstName, NAME_MAX),
        lastName: sanitizeName(lastName, NAME_MAX),
        pseudo: normalizePseudo(pseudo),
        countryCode: country.code,
      });
      if (error) {
        logger.error('[Onboarding] createProfile failed', { status: error.status, code: error.code });
        // 23503 : le compte de la session n'existe plus. On termine la session et on renvoie à la connexion.
        if (error.code === '23503') {
          await signOut();
          await clearAllLocalData();
          router.replace('/auth');
          return;
        }
        // 23505 : violation d'unicité, le pseudo vient d'être pris par un autre joueur.
        setPseudoState(error.code === '23505' ? 'taken' : 'error');
        if (error.code === '23505') setPseudoShake((count) => count + 1);
        setFormError(error.code === '23505' ? t('form.pseudoTaken') : t('form.saveError'));
        return;
      }
      // La permission n'est demandée qu'après un choix explicite ; un refus ne bloque pas l'inscription.
      if (reminderOn) await enableReminders(reminderHour, 0);
      setWelcomeVisible(true);
    } catch (err) {
      logger.error('[Onboarding] unexpected failure', err);
      setFormError(t('form.saveError'));
    } finally {
      setSubmitting(false);
    }
  };

  const inputStyle = [
    styles.input,
    { backgroundColor: theme.colors.surface, borderColor: theme.colors.border, color: theme.colors.text },
  ];

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: theme.colors.background }]}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">{t('onboarding.title')}</Text>
          <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>{t('onboarding.subtitle')}</Text>
          <View style={styles.progressWrap} importantForAccessibility="no-hide-descendants">
            <AnimatedBar
              progress={completedFields / 4}
              color={theme.colors.primary}
              trackColor={theme.colors.border}
              height={4}
            />
          </View>

          <Text style={[styles.label, { color: theme.colors.textSecondary }]}>{t('form.firstName')}</Text>
          <TextInput
            value={firstName}
            onChangeText={(v) => setFirstName(v.slice(0, NAME_MAX))}
            autoCapitalize="words"
            autoComplete="given-name"
            accessibilityLabel={t('form.firstName')}
            accessibilityHint={t('a11y.requiredField')}
            maxLength={NAME_MAX}
            style={inputStyle}
            placeholderTextColor={theme.colors.textSecondary}
          />

          <Text style={[styles.label, { color: theme.colors.textSecondary }]}>{t('form.lastName')}</Text>
          <TextInput
            value={lastName}
            onChangeText={(v) => setLastName(v.slice(0, NAME_MAX))}
            autoCapitalize="words"
            autoComplete="family-name"
            accessibilityLabel={t('form.lastName')}
            accessibilityHint={t('a11y.requiredField')}
            maxLength={NAME_MAX}
            style={inputStyle}
            placeholderTextColor={theme.colors.textSecondary}
          />

          <Text style={[styles.label, { color: theme.colors.textSecondary }]}>{t('form.pseudo')}</Text>
          <ShakeView trigger={pseudoShake}>
            <TextInput
              value={pseudo}
              onChangeText={(v) => setPseudo(v.slice(0, PSEUDO_MAX))}
              autoCapitalize="none"
              autoCorrect={false}
              maxLength={PSEUDO_MAX}
              accessibilityLabel={t('form.pseudo')}
              accessibilityHint={t('a11y.requiredField')}
              style={inputStyle}
              placeholderTextColor={theme.colors.textSecondary}
            />
          </ShakeView>
          <View style={styles.hintRow}>
            <AnimatedCheck visible={pseudoState === 'available'} color={theme.colors.success} size={14} />
            <Text style={[styles.hint, { color: pseudoColor }]} accessibilityLiveRegion="polite">
              {pseudoState === 'idle' ? t('form.pseudoHint', { min: String(PSEUDO_MIN), max: String(PSEUDO_MAX) }) : pseudoMessage[pseudoState]}
            </Text>
          </View>

          <Text style={[styles.label, { color: theme.colors.textSecondary }]}>{t('form.country')}</Text>
          <Pressable
            onPress={() => setPickerOpen(true)}
            accessibilityRole="button"
            style={[...inputStyle, styles.countryButton]}
            accessibilityLabel={t('form.country')}
            accessibilityHint={t('a11y.requiredField')}
            accessibilityValue={{ text: country?.name ?? '' }}
          >
            <Text style={{ color: country ? theme.colors.text : theme.colors.textSecondary }}>
              {country ? `${countryFlag(country.code)} ${country.name}` : t('form.countryPlaceholder')}
            </Text>
          </Pressable>

          <View style={styles.reminderRow}>
            <View style={styles.flex}>
              <Text style={{ color: theme.colors.text, fontWeight: '600' }}>{t('onboarding.reminderTitle')}</Text>
              <Text style={[styles.hint, { color: theme.colors.textSecondary }]}>{t('onboarding.reminderHint')}</Text>
            </View>
            <Switch
              value={reminderOn}
              onValueChange={setReminderOn}
              accessibilityLabel={t('onboarding.reminderTitle')}
              trackColor={{ false: theme.colors.border, true: theme.colors.primary }}
            />
          </View>
          {reminderOn && (
            <View style={styles.hourRow}>
              {REMINDER_HOURS.map((hour) => (
                <Pressable
                  key={hour}
                  onPress={() => setReminderHour(hour)}
                  accessibilityRole="button"
                  accessibilityState={{ selected: reminderHour === hour }}
                  style={[
                    styles.hourChip,
                    {
                      borderColor: theme.colors.border,
                      backgroundColor: reminderHour === hour ? theme.colors.primary : theme.colors.surface,
                    },
                  ]}
                >
                  <Text style={{ color: reminderHour === hour ? '#FFFFFF' : theme.colors.text }}>{hour}:00</Text>
                </Pressable>
              ))}
            </View>
          )}

          {formError ? <Text style={[styles.error, { color: '#E5484D' }]}>{formError}</Text> : null}

          <Pressable
            onPress={handleSubmit}
            disabled={!canSubmit}
            accessibilityState={{ disabled: !canSubmit, busy: submitting }}
            accessibilityRole="button"
            style={[
              styles.submit,
              { backgroundColor: theme.colors.primary, opacity: canSubmit ? 1 : 0.5 },
            ]}
          >
            <Text style={styles.submitText}>{submitting ? t('onboarding.submitting') : t('onboarding.submit')}</Text>
          </Pressable>
        </ScrollView>
      </KeyboardAvoidingView>

      <Animated.View
        pointerEvents={welcomeVisible ? 'auto' : 'none'}
        importantForAccessibility={welcomeVisible ? 'yes' : 'no-hide-descendants'}
        accessibilityElementsHidden={!welcomeVisible}
        style={[styles.welcome, { backgroundColor: theme.colors.background, opacity: welcomeOpacity }]}
      >
        <AnimatedCheck visible={welcomeVisible} color={theme.colors.success} size={72} />
        <Text style={[styles.welcomeTitle, { color: theme.colors.text }]} accessibilityRole="header">
          {t('onboarding.welcomeTitle', { name: firstName.trim() })}
        </Text>
        <Text style={[styles.welcomeSubtitle, { color: theme.colors.textSecondary }]}>
          {t('onboarding.welcomeSubtitle')}
        </Text>
        <Confetti trigger={welcomeVisible ? 1 : 0} />
      </Animated.View>

      <Modal visible={pickerOpen} animationType="slide" onRequestClose={() => setPickerOpen(false)}>
        <SafeAreaView style={[styles.safe, { backgroundColor: theme.colors.background }]}>
          <View style={styles.pickerHeader}>
            <TextInput
              value={countryQuery}
              onChangeText={setCountryQuery}
              placeholder={t('form.countrySearch')}
              accessibilityLabel={t('form.countrySearch')}
              placeholderTextColor={theme.colors.textSecondary}
              autoCorrect={false}
              style={[...inputStyle, styles.flex]}
            />
            <Pressable
              onPress={() => setPickerOpen(false)}
              accessibilityRole="button"
              style={styles.closeButton}
              hitSlop={touchHitSlop(34)}
            >
              <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('common.close')}</Text>
            </Pressable>
          </View>
          <FlatList
            data={filteredCountries}
            keyExtractor={(item) => item.code}
            initialNumToRender={30}
            renderItem={({ item }) => (
              <Pressable
                onPress={() => {
                  setCountry(getCountry(item.code));
                  setPickerOpen(false);
                  setCountryQuery('');
                }}
                accessibilityRole="button"
                style={[styles.countryRow, { borderBottomColor: theme.colors.border }]}
              >
                <Text style={{ color: theme.colors.text, flex: 1 }}>{`${countryFlag(item.code)}  ${item.name}`}</Text>
                <Text style={{ color: theme.colors.textSecondary, fontSize: 12 }}>
                  {t(CONTINENT_KEYS[item.continent])}
                </Text>
              </Pressable>
            )}
          />
        </SafeAreaView>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  flex: { flex: 1 },
  content: { padding: 20, paddingBottom: 40 },
  title: { fontSize: 26, fontWeight: '700', marginBottom: 6 },
  subtitle: { fontSize: 14, marginBottom: 20, lineHeight: 20 },
  label: { fontSize: 13, marginTop: 14, marginBottom: 6 },
  input: {
    borderWidth: 1,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 16,
  },
  countryButton: { justifyContent: 'center' },
  reminderRow: { flexDirection: 'row', alignItems: 'center', gap: 12, marginTop: 20 },
  hourRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 10 },
  hourChip: { borderWidth: 1, borderRadius: 999, paddingHorizontal: 14, paddingVertical: 10 },
  hintRow: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 6, minHeight: 16 },
  hint: { fontSize: 12, flexShrink: 1 },
  progressWrap: { marginBottom: 4 },
  welcome: {
    position: 'absolute' as const,
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 32,
    gap: 16,
  },
  welcomeTitle: { fontSize: 24, fontWeight: '800', textAlign: 'center' },
  welcomeSubtitle: { fontSize: 15, textAlign: 'center', lineHeight: 22 },
  error: { fontSize: 14, marginTop: 16 },
  submit: { marginTop: 28, borderRadius: 14, paddingVertical: 16, alignItems: 'center' },
  submitText: { color: '#FFFFFF', fontSize: 16, fontWeight: '700' },
  pickerHeader: { flexDirection: 'row', alignItems: 'center', padding: 16, gap: 12 },
  closeButton: { paddingHorizontal: 8, paddingVertical: 8 },
  countryRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
});
