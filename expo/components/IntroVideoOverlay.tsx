import { setAudioModeAsync } from 'expo-audio';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Animated, Easing, StyleSheet, View, useWindowDimensions } from 'react-native';
import { useVideoPlayer, VideoView, type VideoSource } from 'expo-video';

import { logger } from '@/utils/logger';

const INTRO_VIDEO_SOURCE = require('../assets/videos/intro.mp4') as VideoSource;
const INITIAL_FALLBACK_MS = 25000;
const FINISH_BUFFER_MS = 1500;
const MIN_FALLBACK_MS = 8000;
const MAX_FALLBACK_MS = 60000;
const ERROR_FALLBACK_MS = 1200;

const REVEAL_MS = 350;
/** Clôture : l'écran passe au noir à partir de la 12e seconde, jusqu'à la fin de la vidéo (13,1 s). */
const FADE_OUT_START_S = 12;
const FADE_OUT_MS = 1100;
/** Bref temps de noir complet avant l'application. */
const BLACK_HOLD_MS = 200;
/** Au-delà de cette largeur (tablettes), la vidéo n'est plus agrandie, pour rester nette. */
const VIDEO_MAX_WIDTH = 600;

interface Props {
  onFinished: () => void;
}

/**
 * Vidéo d'introduction du studio, sur fond noir. Elle est affichée en entier et centrée : son fond noir
 * se confond avec celui de l'écran, quel que soit le format.
 * Les fondus passent par un voile noir posé sur la vidéo : sur Android, l'opacité n'agit pas de façon
 * fiable sur la surface vidéo elle-même.
 */
export default function IntroVideoOverlay({ onFinished }: Props) {
  const { width, height } = useWindowDimensions();
  const videoWidth = Math.min(width, VIDEO_MAX_WIDTH);
  const [veilOpacity] = useState(() => new Animated.Value(1));
  const isEndingRef = useRef<boolean>(false);
  const isRevealedRef = useRef<boolean>(false);
  const durationHandledRef = useRef<boolean>(false);
  const fallbackRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearFallback = useCallback((): void => {
    if (fallbackRef.current) {
      clearTimeout(fallbackRef.current);
      fallbackRef.current = null;
    }
  }, []);

  const fadeToBlack = useCallback((): void => {
    if (isEndingRef.current) return;
    isEndingRef.current = true;
    clearFallback();

    Animated.sequence([
      Animated.timing(veilOpacity, {
        toValue: 1,
        duration: FADE_OUT_MS,
        easing: Easing.inOut(Easing.quad),
        useNativeDriver: true,
      }),
      Animated.delay(BLACK_HOLD_MS),
    ]).start(() => onFinished());
  }, [clearFallback, onFinished, veilOpacity]);

  const scheduleFallback = useCallback(
    (timeoutMs: number): void => {
      if (isEndingRef.current) return;
      clearFallback();
      fallbackRef.current = setTimeout(fadeToBlack, timeoutMs);
    },
    [clearFallback, fadeToBlack]
  );

  const player = useVideoPlayer(INTRO_VIDEO_SOURCE, (p) => {
    p.loop = false;
    p.muted = false;
    p.volume = 1;
    p.audioMixingMode = 'duckOthers';
    p.timeUpdateEventInterval = 0.1;
  });

  const reveal = useCallback((): void => {
    if (isEndingRef.current || isRevealedRef.current) return;
    isRevealedRef.current = true;
    Animated.timing(veilOpacity, {
      toValue: 0,
      duration: REVEAL_MS,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: true,
    }).start();
  }, [veilOpacity]);

  useEffect(() => {
    let active = true;
    scheduleFallback(INITIAL_FALLBACK_MS);

    // Le mode audio est réglé avant la lecture : le changer pendant couperait brièvement le son.
    // La lecture démarre même si l'appareil refuse ce réglage.
    void setAudioModeAsync({ playsInSilentMode: true, interruptionMode: 'duckOthers' })
      .catch((error) => logger.warn('[Intro] audio mode unavailable', error))
      .finally(() => {
        if (active) player.play();
      });

    const subscriptions = [
      player.addListener('statusChange', ({ status }) => {
        if (status === 'readyToPlay') {
          if (!durationHandledRef.current && player.duration > 0) {
            durationHandledRef.current = true;
            const durationMs = player.duration * 1000;
            scheduleFallback(
              Math.min(Math.max(durationMs + FINISH_BUFFER_MS, MIN_FALLBACK_MS), MAX_FALLBACK_MS)
            );
          }
        } else if (status === 'error') {
          scheduleFallback(ERROR_FALLBACK_MS);
        }
      }),
      player.addListener('timeUpdate', ({ currentTime }) => {
        // Filet de sécurité si l'événement de première image n'arrive pas.
        if (currentTime > 0) reveal();
        if (currentTime >= FADE_OUT_START_S) fadeToBlack();
      }),
      player.addListener('playToEnd', () => fadeToBlack()),
    ];

    return () => {
      active = false;
      clearFallback();
      subscriptions.forEach((sub) => sub.remove());
    };
  }, [clearFallback, fadeToBlack, player, reveal, scheduleFallback]);

  return (
    <View style={styles.overlay} pointerEvents="auto">
      <VideoView
        player={player}
        style={{ width: videoWidth, height }}
        contentFit="contain"
        nativeControls={false}
        allowsPictureInPicture={false}
        onFirstFrameRender={reveal}
      />
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, styles.veil, { opacity: veilOpacity }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: {
    ...StyleSheet.absoluteFill,
    zIndex: 9999,
    backgroundColor: '#000000',
    alignItems: 'center',
    justifyContent: 'center',
  },
  veil: {
    backgroundColor: '#000000',
  },
});
