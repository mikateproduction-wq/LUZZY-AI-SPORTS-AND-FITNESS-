import { describe, expect, test } from 'bun:test';

import { getGridItemWidth, getResponsiveLayout } from '@/lib/responsive';

/**
 * Tailles réelles de fenêtre, en points (iOS) et dp (Android) : [appareil, largeur, hauteur].
 * Chaque cas vérifie les invariants du système responsive dans les mêmes conditions que l'app.
 */
const DEVICE_SIZES: ReadonlyArray<readonly [string, number, number]> = [
  ['iPhone SE 1re génération', 320, 568],
  ['iPhone SE 2e/3e génération et iPhone 8', 375, 667],
  ['iPhone X à 13 mini', 375, 812],
  ['iPhone 12 à 14', 390, 844],
  ['iPhone 14 Pro à 16', 393, 852],
  ['iPhone 16 Pro', 402, 874],
  ['iPhone 8 Plus', 414, 736],
  ['iPhone 11', 414, 896],
  ['iPhone 14 Plus', 428, 926],
  ['iPhone 15 Plus', 430, 932],
  ['iPhone 16 Pro Max', 440, 956],
  ['iPad mini 6', 744, 1133],
  ['iPad 6', 768, 1024],
  ['iPad 9', 810, 1080],
  ['iPad Air', 820, 1180],
  ['iPad Pro 11 pouces', 834, 1194],
  ['iPad Pro 12,9 pouces', 1024, 1366],
  ['Android compact', 360, 640],
  ['Android haut', 360, 800],
  ['Xperia', 384, 854],
  ['Pixel', 393, 873],
  ['Galaxy Ultra', 412, 915],
  ['petite tablette', 600, 960],
  ['tablette 10 pouces', 800, 1280],
  ['pliable déplié', 673, 841],
  ['pliable replié', 374, 841],
];

const CARD_GAP = 12;

describe('matrice des formats d\'écran', () => {
  for (const [device, width, height] of DEVICE_SIZES) {
    describe(`${device} (${width} x ${height})`, () => {
      const layout = getResponsiveLayout(width, height);

      test('marge horizontale entre 12 et 32', () => {
        expect(layout.horizontalPadding).toBeGreaterThanOrEqual(12);
        expect(layout.horizontalPadding).toBeLessThanOrEqual(32);
      });

      test('nombre de colonnes entre 2 et 4', () => {
        expect(layout.columns).toBeGreaterThanOrEqual(2);
        expect(layout.columns).toBeLessThanOrEqual(4);
      });

      test('facteur de police entre 0,9 et 1,15', () => {
        expect(layout.fontScale).toBeGreaterThanOrEqual(0.9);
        expect(layout.fontScale).toBeLessThanOrEqual(1.15);
      });

      test('largeur de contenu nulle ou entre 720 et 960', () => {
        if (layout.contentMaxWidth === null) return;
        expect(layout.contentMaxWidth).toBeGreaterThanOrEqual(720);
        expect(layout.contentMaxWidth).toBeLessThanOrEqual(960);
      });

      test('cartes de largeur positive, sans débordement sur la largeur de l\'écran', () => {
        const cardWidth = getGridItemWidth(width, layout.columns, CARD_GAP);
        expect(cardWidth).toBeGreaterThan(0);
        expect(cardWidth * layout.columns + CARD_GAP * (layout.columns - 1)).toBeLessThanOrEqual(width);
      });

      test('cartes de largeur positive, sans débordement dans la zone de contenu (marges incluses)', () => {
        const sheetWidth = layout.contentMaxWidth ? Math.min(width, layout.contentMaxWidth) : width;
        const innerWidth = sheetWidth - layout.horizontalPadding * 2;
        const cardWidth = getGridItemWidth(innerWidth, layout.columns, CARD_GAP);
        expect(cardWidth).toBeGreaterThan(0);
        expect(cardWidth * layout.columns + CARD_GAP * (layout.columns - 1)).toBeLessThanOrEqual(innerWidth);
      });
    });
  }
});
