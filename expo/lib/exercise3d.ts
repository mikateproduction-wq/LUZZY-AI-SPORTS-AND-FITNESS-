import AsyncStorage from '@react-native-async-storage/async-storage';
import { Asset } from 'expo-asset';
import * as FileSystem from 'expo-file-system/legacy';
import { Platform } from 'react-native';

import { EXERCISE_3D_CLIPS } from '@/constants/exercise3dClips';
import type { Gender } from '@/types/fitness';

export type CoachGender = 'male' | 'female';

const COACH_STORAGE_KEY = '@exercise3d_coach';
/** Noms des personnages dans les fichiers 3D. */
export const COACH_MODEL: Record<CoachGender, string> = { male: 'homme', female: 'femme' };

const VIEWER = require('@/assets/exercise3d/viewer.html') as number;
const MODELS: Record<CoachGender, number> = {
  male: require('@/assets/exercise3d/homme.bin') as number,
  female: require('@/assets/exercise3d/femme.bin') as number,
};

/** Fichiers embarqués déjà lus : le lecteur et les deux personnages servent à tous les exercices. */
const cache = new Map<number, Promise<string>>();

async function readAsset(source: number, encoding: 'utf8' | 'base64'): Promise<string> {
  const asset = Asset.fromModule(source);
  if (Platform.OS === 'web') {
    const bytes = new Uint8Array(await (await fetch(asset.uri)).arrayBuffer());
    if (encoding === 'utf8') return new TextDecoder().decode(bytes);
    let binary = '';
    for (const byte of bytes) binary += String.fromCharCode(byte);
    return btoa(binary);
  }
  await asset.downloadAsync();
  if (!asset.localUri) throw new Error('3D asset unavailable');
  return FileSystem.readAsStringAsync(asset.localUri, { encoding });
}

function readCached(source: number, encoding: 'utf8' | 'base64'): Promise<string> {
  let pending = cache.get(source);
  if (!pending) {
    pending = readAsset(source, encoding);
    // Un échec n'est pas gardé : la prochaine ouverture réessaie.
    pending.catch(() => cache.delete(source));
    cache.set(source, pending);
  }
  return pending;
}

export function has3DClip(exerciseId: string): boolean {
  return exerciseId in EXERCISE_3D_CLIPS;
}

export const loadViewerHtml = (): Promise<string> => readCached(VIEWER, 'utf8');
export const loadCoachModel = (gender: CoachGender): Promise<string> => readCached(MODELS[gender], 'base64');
export const loadClip = (exerciseId: string): Promise<string> => readAsset(EXERCISE_3D_CLIPS[exerciseId], 'base64');

/** Choix mémorisé, sinon le personnage qui correspond au profil. */
export async function loadCoachGender(profileGender: Gender | undefined): Promise<CoachGender> {
  const saved = await AsyncStorage.getItem(COACH_STORAGE_KEY).catch(() => null);
  if (saved === 'male' || saved === 'female') return saved;
  return profileGender === 'female' ? 'female' : 'male';
}

export function saveCoachGender(gender: CoachGender): void {
  AsyncStorage.setItem(COACH_STORAGE_KEY, gender).catch(() => undefined);
}
