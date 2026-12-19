import React, { useEffect, useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

import { useReduceMotion } from '@/hooks/useReduceMotion';
import { confettiPieces, MOTION, type ConfettiPiece } from '@/lib/motion';

const PIECES = confettiPieces(18);
const PIECE_SIZE = 8;
const CLEAR_AFTER_MS = MOTION.celebrate + 200;

export interface ConfettiProps {
  /** Chaque changement de valeur (non nulle) relance une salve de confettis. */
  trigger: number;
}

/**
 * Salve de confettis qui part du centre de son parent puis s'estompe (≈ 1,2 s).
 * Rien n'est affiché si la réduction des mouvements est active.
 */
export function Confetti({ trigger }: ConfettiProps) {
  const reduceMotion = useReduceMotion();
  const [runId, setRunId] = useState<number | null>(null);
  const [seenTrigger, setSeenTrigger] = useState(trigger);

  // Dérivation pendant le rendu : un nouveau trigger lance une salve, sans setState dans un effet.
  if (trigger !== seenTrigger) {
    setSeenTrigger(trigger);
    if (trigger && !reduceMotion) setRunId(trigger);
  }

  useEffect(() => {
    if (runId === null) return;
    const timer = setTimeout(() => setRunId(null), CLEAR_AFTER_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [runId]);

  if (runId === null) return null;

  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill} accessible={false}>
      {PIECES.map((piece, index) => (
        <ConfettiParticle key={`${runId}-${index}`} piece={piece} />
      ))}
    </View>
  );
}

function ConfettiParticle({ piece }: { piece: ConfettiPiece }) {
  const [progress] = useState(() => new Animated.Value(0));

  useEffect(() => {
    const animation = Animated.timing(progress, {
      toValue: 1,
      duration: MOTION.celebrate,
      useNativeDriver: true,
    });
    animation.start();
    return () => {
      animation.stop();
    };
  }, [progress]);

  const dx = Math.cos(piece.angle) * piece.distance;
  const dy = Math.sin(piece.angle) * piece.distance;

  return (
    <Animated.View
      style={[
        styles.piece,
        {
          backgroundColor: piece.color,
          opacity: progress.interpolate({ inputRange: [0, 0.7, 1], outputRange: [1, 1, 0] }),
          transform: [
            { translateX: progress.interpolate({ inputRange: [0, 1], outputRange: [0, dx] }) },
            { translateY: progress.interpolate({ inputRange: [0, 1], outputRange: [0, dy + 60] }) },
            {
              rotate: progress.interpolate({
                inputRange: [0, 1],
                outputRange: ['0deg', `${piece.spin}deg`],
              }),
            },
          ],
        },
      ]}
    />
  );
}

const styles = StyleSheet.create({
  piece: {
    position: 'absolute',
    top: '40%',
    left: '50%',
    width: PIECE_SIZE,
    height: PIECE_SIZE * 1.6,
    borderRadius: 2,
  },
});
