import React, { useEffect, useState } from 'react';
import { Animated, Modal, Pressable, StyleSheet, Text, View } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Trophy } from 'lucide-react-native';

import { Confetti } from '@/components/Confetti';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import type { Key } from '@/constants/i18n';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { rankIncreased, SPRING } from '@/lib/motion';
import { logger } from '@/utils/logger';

const LAST_RANK_KEY = '@fitness_last_rank';
const RANK_ORDER = ['bronze', 'silver', 'gold', 'diamond'] as const;

const RANK_LABEL_KEYS: Record<(typeof RANK_ORDER)[number], Key> = {
  bronze: 'profile.rankBronze',
  silver: 'profile.rankSilver',
  gold: 'profile.rankGold',
  diamond: 'profile.rankDiamond',
};

export interface RankUpCelebrationProps {
  /** Rang courant de l'utilisateur (issu du profil). */
  rank: (typeof RANK_ORDER)[number];
}

/**
 * Annonce plein écran quand le rang augmente : badge qui zoome et confettis.
 * Le dernier rang connu est mémorisé localement ; la première visite n'annonce rien.
 * Une montée de rang reçue d'un autre appareil est aussi annoncée au premier affichage.
 */
export function RankUpCelebration({ rank }: RankUpCelebrationProps) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const reduceMotion = useReduceMotion();
  const { user } = useAuth();
  const userId = user?.id ?? null;
  const [visible, setVisible] = useState(false);
  const [confettiTrigger, setConfettiTrigger] = useState(0);
  const [badgeScale] = useState(() => new Animated.Value(0.6));

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;
    const storageKey = `${LAST_RANK_KEY}:${userId}`;

    (async () => {
      try {
        const previous = await AsyncStorage.getItem(storageKey);
        if (cancelled) return;
        // Le XP se charge après le premier rendu : un rang « bronze » transitoire ne doit pas
        // écraser le dernier rang connu, sinon la montée suivante serait annoncée à tort.
        if (previous !== null && rank === 'bronze') return;
        if (previous !== rank) await AsyncStorage.setItem(storageKey, rank);
        if (cancelled) return;
        if (rankIncreased(previous, rank, RANK_ORDER)) {
          setVisible(true);
          setConfettiTrigger((value) => value + 1);
        }
      } catch (error) {
        logger.error('[RankUp] lecture du dernier rang impossible', error);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [rank, userId]);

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

  const rankLabel = t(RANK_LABEL_KEYS[rank]);

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={() => setVisible(false)}>
      <View style={styles.backdrop}>
        <View style={[styles.card, { backgroundColor: theme.colors.surface, borderColor: theme.colors.border }]}>
          <Animated.View style={[styles.badge, { backgroundColor: theme.colors.primary, transform: [{ scale: badgeScale }] }]}>
            <Trophy color="#FFFFFF" size={44} />
          </Animated.View>
          <Text style={[styles.title, { color: theme.colors.text }]} accessibilityRole="header">
            {t('rank.upTitle')}
          </Text>
          <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
            {t('rank.upSubtitle', { rank: rankLabel })}
          </Text>
          <Pressable
            onPress={() => setVisible(false)}
            accessibilityRole="button"
            style={[styles.button, { backgroundColor: theme.colors.primary }]}
          >
            <Text style={styles.buttonText}>{t('common.close')}</Text>
          </Pressable>
          <Confetti trigger={confettiTrigger} />
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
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
