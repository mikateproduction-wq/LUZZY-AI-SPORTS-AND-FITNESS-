import { Linking, Platform } from 'react-native';

import { logger } from '@/utils/logger';

export type GmailComposeParams = {
  to: string;
  subject: string;
};

/** Schéma propre à l'application Gmail : ouvre directement la fenêtre de rédaction. */
export function buildGmailAppUrl({ to, subject }: GmailComposeParams): string {
  return `googlegmail:///co?to=${encodeURIComponent(to)}&subject=${encodeURIComponent(subject)}`;
}

/** Intent Android explicite vers l'application Gmail, utilisé si le schéma direct échoue. */
export function buildGmailAndroidIntentUrl({ to, subject }: GmailComposeParams): string {
  return (
    `intent://co?to=${encodeURIComponent(to)}&subject=${encodeURIComponent(subject)}` +
    '#Intent;scheme=googlegmail;package=com.google.android.gm;end'
  );
}

/** Repli web : rédaction dans Gmail depuis le navigateur. */
export function buildGmailWebUrl({ to, subject }: GmailComposeParams): string {
  return (
    'https://mail.google.com/mail/?view=cm&fs=1' +
    `&to=${encodeURIComponent(to)}&su=${encodeURIComponent(subject)}`
  );
}

/** Dernier recours : lien mailto standard, uniquement si toutes les tentatives Gmail échouent. */
export function buildMailtoUrl({ to, subject }: GmailComposeParams): string {
  return `mailto:${encodeURIComponent(to)}?subject=${encodeURIComponent(subject)}`;
}

/**
 * Liste ordonnée des URL à tenter avant le mailto de secours.
 * Sur le web, les schémas d'application ne sont pas utilisables : seul le lien Gmail web est tenté.
 */
export function getGmailAttemptUrls(params: GmailComposeParams, os: string): string[] {
  if (os === 'ios') {
    return [buildGmailAppUrl(params), buildGmailWebUrl(params)];
  }
  if (os === 'android') {
    return [buildGmailAppUrl(params), buildGmailAndroidIntentUrl(params), buildGmailWebUrl(params)];
  }
  return [buildGmailWebUrl(params)];
}

async function tryOpenUrl(url: string): Promise<boolean> {
  try {
    await Linking.openURL(url);
    return true;
  } catch (error) {
    logger.warn('[Contact] open URL failed', error);
    return false;
  }
}

/**
 * Ouvre la rédaction d'un message dans Gmail (application, puis web), avec mailto en dernier recours.
 * Ne vérifie pas la présence de l'application (pas de Linking.canOpenURL) : on tente et on repli.
 * Retourne true si une des URL a été ouverte.
 */
export async function openGmailCompose(params: GmailComposeParams): Promise<boolean> {
  for (const url of getGmailAttemptUrls(params, Platform.OS)) {
    if (await tryOpenUrl(url)) {
      return true;
    }
  }
  return tryOpenUrl(buildMailtoUrl(params));
}
