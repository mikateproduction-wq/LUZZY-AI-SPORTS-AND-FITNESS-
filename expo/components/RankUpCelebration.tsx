import React, { useEffect, useState } from 'react';
import { Animated, BackHandler, Pressable, StyleSheet, Text, View } from 'react-native';
import { Trophy } from 'lucide-react-native';

import { Confetti } from '@/components/Confetti';
import { useLanguage } from '@/contexts/LanguageContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useTheme } from '@/contexts/ThemeContext';
import type { Key } from '@/constants/i18n';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { SPRING } from '@/lib/motion';
import type { Rank } from '@/types/fitness';

const RANK_LABEL_KEYS: Record<Rank, Key> = {
  bronze: 'profile.rankBronze',
  silver: 'profile.rankSilver',
  gold: 'profile.rankGold',
  diamond: 'profile.rankDiamond',
};

const FADE_MS = 220;

/**
 * Annonce plein écran d'une montée de rang. ProfileContext la déclenche uniquement après une séance
 * terminée qui fait monter le rang, depuis n'importe quel écran. Le composant reste monté en
 * permanence : le confetti part au changement de rang, pas au montage.
 */
export function RankUpCelebration() {
  const { rankUp, dismissRankUp } = useProfile();
  const { theme } = useTheme();
  const { t } = useLanguage();
  const reduceMotion = useReduceMotion();
  const visible = rankUp !== null;

  // Dernier rang annoncé : conserve le libellé pendant le fondu de sortie.
  const [shownRank, setShownRank] = useState<Rank | null>(rankUp);
  const [confettiTrigger, setConfettiTrigger] = useState<number>(0);
  const [fadeOpacity] = useState(() => new Animated.Value(0));
  const [badgeScale] = useState(() => new Animated.Value(0.6));

  // Dérivation pendant le rendu (même schéma que Confetti) : pas de setState dans un effet.
  if (rankUp !== null && rankUp !== shownRank) {
    setShownRank(rankUp);
    setConfettiTrigger((value) => value + 1);
  }

  useEffect(() => {
    Animated.timing(fadeOpacity, {
      toValue: visible ? 1 : 0,
      duration: reduceMotion ? 0 : FADE_MS,
      useNativeDriver: true,
    }).start();
  }, [fadeOpacity, reduceMotion, visible]);

  useEffect(() => {
    if (!visible) return;
    if (reduceMotion) {
      badgeScale.setValue(1);
      return;
    }
    badgeScale.setValue(0.6);
    Animated.spring(badgeScale, {
      toValue: 1,
      tension: SPRING.tension,
      friction: 7,
      useNativeDriver: true,
    }).start();
  }, [badgeScale, reduceMotion, visible]);

  // Le bouton retour Android ferme l'annonce au lieu de quitter l'écran.
  useEffect(() => {
    if (!visible) return;
    const subscription = BackHandler.addEventListener('hardwareBackPress', () => {
      dismissRankUp();
      return true;
    });
    return () => subscription.remove();
  }, [dismissRankUp, visible]);

  const rankLabel = shownRank ? t(RANK_LABEL_KEYS[shownRank]) : '';

  return (
    <Animated.View
      pointerEvents={visible ? 'auto' : 'none'}
      importantForAccessibility={visible ? 'yes' : 'no-hide-descendants'}
      accessibilityElementsHidden={!visible}
      style={[styles.backdrop, { opacity: fadeOpacity }]}
    >
      <View style={[styles.card, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}>
        <Animated.View
          style={[styles.badge, { backgroundColor: theme.colors.primary, transform: [{ scale: badgeScale }] }]}
        >
          <Trophy color="#FFFFFF" size={44} />
        </Animated.View>
        <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">
          {t('rank.upTitle')}
        </Text>
        <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
          {t('rank.upSubtitle', { rank: rankLabel })}
        </Text>
        <Pressable
          onPress={dismissRankUp}
          accessibilityRole="button"
          style={[styles.button, { backgroundColor: theme.colors.primary }]}
        >
          <Text style={styles.buttonText}>{t('common.close')}</Text>
        </Pressable>
        <Confetti trigger={confettiTrigger} />
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    zIndex: 1000,
    elevation: 20,
    backgroundColor: 'rgba(0,0,0,0.6)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  card: {
    width: '100%',
    maxWidth: 360,
    borderRadius: 24,
    borderWidth: 1,
    padding: 28,
    alignItems: 'center',
    gap: 12,
    overflow: 'hidden',
  },
  badge: {
    width: 88,
    height: 88,
    borderRadius: 44,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 6,
  },
  title: {
    fontSize: 22,
    fontWeight: '800',
    textAlign: 'center',
  },
  subtitle: {
    fontSize: 15,
    textAlign: 'center',
    lineHeight: 21,
  },
  button: {
    marginTop: 10,
    paddingHorizontal: 28,
    paddingVertical: 12,
    borderRadius: 12,
    minHeight: 48,
    justifyContent: 'center',
  },
  buttonText: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: '700',
  },
});
