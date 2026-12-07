import { beforeEach, describe, expect, mock, test } from 'bun:test';

(globalThis as { __DEV__?: boolean }).__DEV__ = false;

const openedUrls: string[] = [];
let platformOs = 'ios';
let shouldFail: (url: string) => boolean = () => false;

mock.module('react-native', () => ({
  Linking: {
    openURL: async (url: string) => {
      openedUrls.push(url);
      if (shouldFail(url)) {
        throw new Error('Unable to open URL');
      }
    },
  },
  Platform: {
    get OS() {
      return platformOs;
    },
  },
}));

const {
  buildGmailAppUrl,
  buildGmailAndroidIntentUrl,
  buildGmailWebUrl,
  buildMailtoUrl,
  getGmailAttemptUrls,
  openGmailCompose,
} = await import('./openGmailCompose');

const PARAMS = {
  to: 'mikateproduction@gmail.com',
  subject: 'Contact depuis LUZZY AI : SPORTS AND FITNESS',
};

const ENCODED_SUBJECT = 'Contact%20depuis%20LUZZY%20AI%20%3A%20SPORTS%20AND%20FITNESS';
const ENCODED_TO = 'mikateproduction%40gmail.com';

const isGmailApp = (url: string) => url.startsWith('googlegmail:');
const isIntent = (url: string) => url.startsWith('intent://');
const isWeb = (url: string) => url.startsWith('https://mail.google.com/');
const isMailto = (url: string) => url.startsWith('mailto:');

beforeEach(() => {
  openedUrls.length = 0;
  platformOs = 'ios';
  shouldFail = () => false;
});

describe('construction des URL de rédaction', () => {
  test('schéma googlegmail avec destinataire et sujet encodés', () => {
    expect(buildGmailAppUrl(PARAMS)).toBe(
      `googlegmail:///co?to=${ENCODED_TO}&subject=${ENCODED_SUBJECT}`
    );
  });

  test('les caractères spéciaux du sujet et du destinataire sont encodés', () => {
    const url = buildGmailAppUrl({ to: 'a+b@example.com', subject: 'Question & réponse #1' });
    expect(url).toBe(
      'googlegmail:///co?to=a%2Bb%40example.com&subject=Question%20%26%20r%C3%A9ponse%20%231'
    );
  });

  test('intent Android explicite vers le paquet Gmail', () => {
    expect(buildGmailAndroidIntentUrl(PARAMS)).toBe(
      `intent://co?to=${ENCODED_TO}&subject=${ENCODED_SUBJECT}#Intent;scheme=googlegmail;package=com.google.android.gm;end`
    );
  });

  test('repli web Gmail en mode composition', () => {
    expect(buildGmailWebUrl(PARAMS)).toBe(
      `https://mail.google.com/mail/?view=cm&fs=1&to=${ENCODED_TO}&su=${ENCODED_SUBJECT}`
    );
  });

  test('mailto de dernier recours avec sujet encodé', () => {
    expect(buildMailtoUrl(PARAMS)).toBe(`mailto:${ENCODED_TO}?subject=${ENCODED_SUBJECT}`);
  });
});

describe('ordre des tentatives', () => {
  test('iOS : schéma Gmail puis web', () => {
    expect(getGmailAttemptUrls(PARAMS, 'ios')).toEqual([
      buildGmailAppUrl(PARAMS),
      buildGmailWebUrl(PARAMS),
    ]);
  });

  test('Android : schéma Gmail, intent, puis web', () => {
    expect(getGmailAttemptUrls(PARAMS, 'android')).toEqual([
      buildGmailAppUrl(PARAMS),
      buildGmailAndroidIntentUrl(PARAMS),
      buildGmailWebUrl(PARAMS),
    ]);
  });

  test('web : uniquement le lien Gmail web', () => {
    expect(getGmailAttemptUrls(PARAMS, 'web')).toEqual([buildGmailWebUrl(PARAMS)]);
  });
});

describe('openGmailCompose', () => {
  test('iOS : ouvre le schéma Gmail et s’arrête là', async () => {
    platformOs = 'ios';
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(true);
    expect(openedUrls).toEqual([buildGmailAppUrl(PARAMS)]);
  });

  test('iOS : Gmail absent, repli sur le web', async () => {
    platformOs = 'ios';
    shouldFail = isGmailApp;
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(true);
    expect(openedUrls).toEqual([buildGmailAppUrl(PARAMS), buildGmailWebUrl(PARAMS)]);
  });

  test('Android : schéma refusé, intent utilisé', async () => {
    platformOs = 'android';
    shouldFail = isGmailApp;
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(true);
    expect(openedUrls).toEqual([buildGmailAppUrl(PARAMS), buildGmailAndroidIntentUrl(PARAMS)]);
  });

  test('Android : schéma et intent refusés, repli sur le web', async () => {
    platformOs = 'android';
    shouldFail = (url) => isGmailApp(url) || isIntent(url);
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(true);
    expect(openedUrls.at(-1)).toBe(buildGmailWebUrl(PARAMS));
    expect(openedUrls).toHaveLength(3);
  });

  test('tout échoue sauf mailto : retourne true après mailto', async () => {
    platformOs = 'android';
    shouldFail = (url) => !isMailto(url);
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(true);
    expect(openedUrls.at(-1)).toBe(buildMailtoUrl(PARAMS));
  });

  test('tout échoue, mailto compris : retourne false sans lever d’erreur', async () => {
    platformOs = 'ios';
    shouldFail = () => true;
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(false);
    expect(openedUrls).toEqual([
      buildGmailAppUrl(PARAMS),
      buildGmailWebUrl(PARAMS),
      buildMailtoUrl(PARAMS),
    ]);
  });

  test('web : ne tente jamais les schémas d’application ni l’intent', async () => {
    platformOs = 'web';
    const ok = await openGmailCompose(PARAMS);
    expect(ok).toBe(true);
    expect(openedUrls).toEqual([buildGmailWebUrl(PARAMS)]);
    expect(openedUrls.some(isGmailApp) || openedUrls.some(isIntent)).toBe(false);
  });
});
