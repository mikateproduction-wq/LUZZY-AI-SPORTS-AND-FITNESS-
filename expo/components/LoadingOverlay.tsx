import { useEffect, useState } from 'react';
import { Animated, Easing, Image, StyleSheet, Text, View, useWindowDimensions } from 'react-native';

import { useAuth } from '@/contexts/AuthContext';
import { useReduceMotion } from '@/hooks/useReduceMotion';

const BAR_MAX_WIDTH = 220;
const LOGO_MAX_SIZE = 300;
const REVEAL_MS = 500;
/** La barre avance vers 90 % pendant l'attente, puis se remplit dès que la session est prête. */
const WAIT_MS = 6000;
const WAIT_TARGET = 0.9;
const FILL_MS = 250;
const EXIT_MS = 250;

interface Props {
  onFinished: () => void;
}

/**
 * Écran de chargement affiché le temps réel de la restauration de session. Si elle est déjà terminée
 * à la fin de la vidéo, l'écran reste noir et l'application apparaît directement.
 */
export default function LoadingOverlay({ onFinished }: Props) {
  const { isLoading } = useAuth();
  const [skipped] = useState<boolean>(() => !isLoading);
  const reduceMotion = useReduceMotion();
  const { width: screenWidth } = useWindowDimensions();
  const barWidth = Math.min(screenWidth * 0.4, BAR_MAX_WIDTH);
  const logoSize = Math.min(screenWidth * 0.62, LOGO_MAX_SIZE);
  const [logoOpacity] = useState(() => new Animated.Value(0));
  const [logoScale] = useState(() => new Animated.Value(0.92));
  const [progress] = useState(() => new Animated.Value(0));
  const [exitOpacity] = useState(() => new Animated.Value(1));
  const [revealed, setRevealed] = useState<boolean>(false);

  useEffect(() => {
    if (skipped) onFinished();
  }, [onFinished, skipped]);

  useEffect(() => {
    if (skipped) return;
    if (reduceMotion) logoScale.setValue(1);
    const reveal = Animated.parallel([
      Animated.timing(logoOpacity, { toValue: 1, duration: REVEAL_MS, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
      Animated.timing(logoScale, { toValue: 1, duration: REVEAL_MS, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
    ]);
    reveal.start(({ finished }) => {
      if (finished) setRevealed(true);
    });
    return () => reveal.stop();
  }, [logoOpacity, logoScale, reduceMotion, skipped]);

  const ready = revealed && !isLoading;

  useEffect(() => {
    if (skipped) return;
    if (!ready) {
      const wait = Animated.timing(progress, { toValue: WAIT_TARGET, duration: WAIT_MS, easing: Easing.out(Easing.cubic), useNativeDriver: true });
      wait.start();
      return () => wait.stop();
    }
    const exit = Animated.sequence([
      Animated.timing(progress, { toValue: 1, duration: FILL_MS, easing: Easing.out(Easing.quad), useNativeDriver: true }),
      Animated.timing(exitOpacity, { toValue: 0, duration: EXIT_MS, useNativeDriver: true }),
    ]);
    exit.start(({ finished }) => {
      if (finished) onFinished();
    });
    return () => exit.stop();
  }, [exitOpacity, onFinished, progress, ready, skipped]);

  if (skipped) return <View style={styles.root} />;

  return (
    <Animated.View style={[styles.root, { opacity: exitOpacity }]} testID="loading.screen">
      <View style={styles.center}>
        <Animated.View style={{ opacity: logoOpacity, transform: [{ scale: logoScale }], alignItems: 'center' }}>
          <Image
            source={require('@/assets/images/logo.png')}
            accessible={false}
            style={{ width: logoSize, height: logoSize }}
            resizeMode="contain"
          />
          <Text style={styles.wordmark}>LUZZY AI</Text>
        </Animated.View>
        <View style={[styles.track, { width: barWidth }]}>
          <Animated.View style={[styles.bar, { width: barWidth, transform: [{ scaleX: progress }] }]} />
        </View>
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  root: { position: 'absolute', top: 0, right: 0, bottom: 0, left: 0, backgroundColor: '#000000', alignItems: 'center', justifyContent: 'center' },
  center: { alignItems: 'center', gap: 36 },
  wordmark: { marginTop: 8, color: '#F4F4F4', fontSize: 16, fontWeight: '600', letterSpacing: 6 },
  track: { height: 2, borderRadius: 1, backgroundColor: '#2A2A2A', overflow: 'hidden' },
  bar: { height: 2, backgroundColor: '#D9D9D9', transformOrigin: 'left' },
});
