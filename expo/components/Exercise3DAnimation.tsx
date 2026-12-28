import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { WebView, type WebViewMessageEvent } from 'react-native-webview';
import { Pause, Play, Rotate3d } from 'lucide-react-native';

import ExerciseDiagram from '@/components/ExerciseDiagram';
import { useLanguage } from '@/contexts/LanguageContext';
import { useProfile } from '@/contexts/ProfileContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';
import { touchHitSlop } from '@/lib/a11y';
import {
  COACH_MODEL,
  has3DClip,
  loadClip,
  loadCoachGender,
  loadCoachModel,
  loadViewerHtml,
  saveCoachGender,
  type CoachGender,
} from '@/lib/exercise3d';
import { logger } from '@/utils/logger';

/** Fond de studio identique dans tous les thèmes : la tenue sombre du personnage reste lisible. */
const STUDIO_COLOR = '#E9EDF2';
const LOAD_TIMEOUT_MS = 20_000;
const GENDERS: readonly { id: CoachGender; label: 'profile.gender.male' | 'profile.gender.female' }[] = [
  { id: 'male', label: 'profile.gender.male' },
  { id: 'female', label: 'profile.gender.female' },
];

type ViewerCommand = 'body' | 'clip' | 'who' | 'play';
type ViewerMessage = { type: 'boot' } | { type: 'ready'; duration: number } | { type: 'error'; message: string };

export interface Exercise3DAnimationProps {
  exerciseId: string;
  height?: number;
}

/**
 * Démonstration 3D de l'exercice par un homme ou une femme, au choix. Tout est embarqué dans l'app et
 * fonctionne hors connexion. Si l'appareil ne peut pas afficher la 3D, le schéma 2D prend le relais.
 */
export default function Exercise3DAnimation({ exerciseId, height = 340 }: Exercise3DAnimationProps) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const { profile } = useProfile();
  const reduceMotion = useReduceMotion();

  const [html, setHtml] = useState<string | null>(null);
  const [gender, setGender] = useState<CoachGender | null>(null);
  const [booted, setBooted] = useState<boolean>(false);
  const [duration, setDuration] = useState<number | null>(null);
  const [failed, setFailed] = useState<boolean>(false);
  // Mouvement réduit : la démonstration attend un appui au lieu de tourner toute seule.
  const [paused, setPaused] = useState<boolean | null>(null);
  const playing = paused === null ? !reduceMotion : !paused;

  const webRef = useRef<WebView<object>>(null);
  const frameRef = useRef<HTMLIFrameElement | null>(null);
  const sentModels = useRef<Set<CoachGender>>(new Set());
  const available = has3DClip(exerciseId);

  const call = useCallback((command: ViewerCommand, ...args: (string | boolean)[]) => {
    if (Platform.OS === 'web') {
      frameRef.current?.contentWindow?.postMessage({ luzzy: command, args }, '*');
    } else {
      webRef.current?.injectJavaScript(`window.luzzy.${command}(${args.map((a) => JSON.stringify(a)).join(',')});true;`);
    }
  }, []);

  const fail = useCallback((reason: unknown) => {
    logger.error('[Exercise3D] viewer unavailable', reason);
    setFailed(true);
  }, []);

  useEffect(() => {
    if (!available) return;
    let cancelled = false;
    void Promise.all([loadViewerHtml(), loadCoachGender(profile?.gender)])
      .then(([page, coach]) => {
        if (cancelled) return;
        setGender((current) => current ?? coach);
        setHtml(page);
      })
      .catch((error: unknown) => {
        if (!cancelled) fail(error);
      });
    return () => {
      cancelled = true;
    };
  }, [available, fail, profile?.gender]);

  const handleMessage = useCallback(
    (raw: string) => {
      let message: ViewerMessage;
      try {
        message = JSON.parse(raw) as ViewerMessage;
      } catch {
        return;
      }
      if (message.type === 'boot') setBooted(true);
      else if (message.type === 'ready') setDuration(message.duration);
      else if (message.type === 'error') fail(message.message);
    },
    [fail]
  );

  // Aperçu web : le lecteur vit dans un cadre isolé et répond par messages.
  useEffect(() => {
    if (Platform.OS !== 'web') return;
    const listener = (event: MessageEvent) => {
      if (event.source === frameRef.current?.contentWindow && typeof event.data === 'string') handleMessage(event.data);
    };
    window.addEventListener('message', listener);
    return () => window.removeEventListener('message', listener);
  }, [handleMessage]);

  useEffect(() => {
    if (!booted) return;
    let cancelled = false;
    loadClip(exerciseId)
      .then((clip) => {
        if (!cancelled) call('clip', clip);
      })
      .catch(fail);
    return () => {
      cancelled = true;
    };
  }, [booted, call, exerciseId, fail]);

  // Le second personnage n'est chargé que si l'utilisateur le demande.
  useEffect(() => {
    if (!booted || !gender) return;
    let cancelled = false;
    void (async () => {
      try {
        if (!sentModels.current.has(gender)) {
          const model = await loadCoachModel(gender);
          if (cancelled) return;
          call('body', COACH_MODEL[gender], model);
          sentModels.current.add(gender);
        }
        call('who', COACH_MODEL[gender]);
      } catch (error) {
        if (!cancelled) fail(error);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [booted, call, fail, gender]);

  useEffect(() => {
    if (booted) call('play', playing);
  }, [booted, call, playing]);

  const ready = duration !== null;
  useEffect(() => {
    if (!available || ready || failed) return;
    const timer = setTimeout(() => fail('timeout'), LOAD_TIMEOUT_MS);
    return () => clearTimeout(timer);
  }, [available, fail, failed, ready]);

  const chooseGender = (next: CoachGender) => {
    setGender(next);
    saveCoachGender(next);
  };

  if (!available || failed) {
    return (
      <View style={styles.fallback}>
        <ExerciseDiagram exerciseId={exerciseId} size={180} />
      </View>
    );
  }

  const PlayIcon = playing ? Pause : Play;

  return (
    <View style={styles.wrapper}>
      <View style={[styles.segment, { backgroundColor: theme.colors.background }]} accessibilityRole="tablist">
        {GENDERS.map(({ id, label }) => {
          const selected = gender === id;
          return (
            <Pressable
              key={id}
              onPress={() => chooseGender(id)}
              accessibilityRole="tab"
              accessibilityState={{ selected }}
              style={[styles.segmentButton, selected && { backgroundColor: theme.colors.accent }]}
            >
              <Text style={[styles.segmentText, { color: selected ? theme.colors.onAccent : theme.colors.text }]}>{t(label)}</Text>
            </Pressable>
          );
        })}
      </View>

      <View style={[styles.stage, { height }]} accessible={false}>
        {html === null ? null : Platform.OS === 'web' ? (
          React.createElement('iframe', {
            ref: frameRef,
            srcDoc: html,
            sandbox: 'allow-scripts',
            style: { width: '100%', height: '100%', border: 'none', display: 'block' },
            title: t('exercise3d.title'),
          })
        ) : (
          <WebView
            ref={webRef}
            source={{ html }}
            originWhitelist={['about:*', 'data:*']}
            javaScriptEnabled
            scrollEnabled={false}
            nestedScrollEnabled
            overScrollMode="never"
            setSupportMultipleWindows={false}
            allowFileAccess={false}
            allowFileAccessFromFileURLs={false}
            allowUniversalAccessFromFileURLs={false}
            mixedContentMode="never"
            cacheEnabled={false}
            // Page fixe et locale : toute navigation est refusée.
            onShouldStartLoadWithRequest={(request) => request.url.startsWith('about:') || request.url.startsWith('data:')}
            onMessage={(event: WebViewMessageEvent) => handleMessage(event.nativeEvent.data)}
            onError={() => fail('webview error')}
            onRenderProcessGone={() => fail('render process gone')}
            onContentProcessDidTerminate={() => fail('content process terminated')}
            accessibilityLabel={t('exercise3d.title')}
            style={styles.webview}
          />
        )}
        {!ready && (
          <View style={styles.loader} pointerEvents="none">
            <ActivityIndicator color={theme.colors.primary} accessibilityLabel={t('exercise3d.loading')} />
          </View>
        )}
        {ready && (
          <Pressable
            onPress={() => setPaused(playing)}
            accessibilityRole="button"
            accessibilityLabel={t(playing ? 'exercise.pause' : 'exercise.start')}
            hitSlop={touchHitSlop(40)}
            style={styles.playButton}
          >
            <PlayIcon color="#1A1A1A" size={18} />
          </Pressable>
        )}
      </View>

      {ready && (
        <View style={styles.hintRow}>
          <Rotate3d size={14} color={theme.colors.textSecondary} />
          <Text style={[styles.hintText, { color: theme.colors.textSecondary }]}>
            {t('exercise3d.hint', { seconds: String(Math.round(duration)) })}
          </Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { width: '100%', gap: 12 },
  fallback: { width: '100%', alignItems: 'center', justifyContent: 'center' },
  segment: { flexDirection: 'row', borderRadius: 12, padding: 4, gap: 4 },
  segmentButton: { flex: 1, minHeight: 44, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  segmentText: { fontSize: 15, fontWeight: '600' },
  stage: { width: '100%', borderRadius: 16, overflow: 'hidden', backgroundColor: STUDIO_COLOR },
  webview: { flex: 1, backgroundColor: 'transparent' },
  loader: { ...StyleSheet.absoluteFill, alignItems: 'center', justifyContent: 'center' },
  playButton: {
    position: 'absolute',
    right: 10,
    bottom: 10,
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(255,255,255,0.85)',
  },
  hintRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6 },
  hintText: { fontSize: 12, fontWeight: '500' },
});
