import { Theme } from '@/types/fitness';

/**
 * Deux thèmes, une seule identité : l'orange LUZZY sur fond clair ou sombre.
 * `primary` : orange lisible en texte et en icône. `accent` : orange de la marque, pour les aplats.
 * `onAccent` : texte posé sur `accent`. `onStatus` : texte posé sur success, warning ou error.
 */
export const THEMES: Record<Theme['id'], Theme> = {
  light: {
    id: 'light',
    isDark: false,
    colors: {
      primary: '#B33A08',
      primaryDark: '#9A3412',
      primaryLight: '#FF6B35',
      secondary: '#FFB84D',
      accent: '#FF6B35',
      onAccent: '#17110D',
      onStatus: '#FFFFFF',
      background: '#FFFFFF',
      surface: '#F6F7F9',
      text: '#15181D',
      textSecondary: '#59616D',
      border: '#E3E6EB',
      success: '#186F34',
      warning: '#8E5300',
      error: '#C32B38',
      steps: '#0A6D68',
      info: '#2459D6',
      gold: '#8E5300',
      streak: '#C9291E',
    },
  },
  dark: {
    id: 'dark',
    isDark: true,
    colors: {
      primary: '#FF7A45',
      primaryDark: '#E5602B',
      primaryLight: '#FF9A70',
      secondary: '#FFB84D',
      accent: '#FF7A45',
      onAccent: '#17110D',
      onStatus: '#17110D',
      background: '#0F1115',
      surface: '#191C22',
      text: '#F4F5F7',
      textSecondary: '#A9B0BB',
      border: '#2B3038',
      success: '#4CC38A',
      warning: '#F5B83D',
      error: '#FF7B84',
      steps: '#4ECDC4',
      info: '#7DB0FF',
      gold: '#F5B83D',
      streak: '#FF7066',
    },
  },
};

export const DEFAULT_THEME = THEMES.light;

/** Anciens thèmes retirés : chaque utilisateur garde l'ambiance, claire ou sombre, qu'il avait choisie. */
const LEGACY_THEMES: Record<string, Theme['id']> = {
  energetic: 'light',
  ocean: 'light',
  forest: 'light',
  sunset: 'light',
  cyber: 'dark',
  neon: 'dark',
  matrix: 'dark',
  midnightPulse: 'dark',
  auroraGrid: 'dark',
};

export function resolveTheme(savedId: string | null | undefined): Theme {
  if (savedId === 'light' || savedId === 'dark') return THEMES[savedId];
  return THEMES[(savedId && Object.hasOwn(LEGACY_THEMES, savedId) && LEGACY_THEMES[savedId]) || DEFAULT_THEME.id];
}
