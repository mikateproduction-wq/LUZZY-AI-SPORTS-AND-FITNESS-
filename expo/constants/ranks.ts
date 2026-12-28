import type { Key } from '@/constants/i18n';
import type { Rank } from '@/types/fitness';

export const RANK_LABEL_KEYS: Record<Rank, Key> = {
  bronze: 'profile.rankBronze',
  silver: 'profile.rankSilver',
  gold: 'profile.rankGold',
  diamond: 'profile.rankDiamond',
};
