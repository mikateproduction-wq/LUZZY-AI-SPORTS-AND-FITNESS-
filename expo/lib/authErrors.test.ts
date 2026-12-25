import { describe, expect, test } from 'bun:test';

import { isBannedError, notifyAccountBanned, onAccountBanned, parseAuthParams } from '@/lib/authErrors';

describe('parseAuthParams', () => {
  test('lit la requête et le fragment', () => {
    const params = parseAuthParams(
      'luzzyai://auth-callback?error=access_denied&error_code=user_banned#error_description=User+is+banned'
    );
    expect(params.error_code).toBe('user_banned');
    expect(params.error_description).toBe('User is banned');
  });

  test('lit les jetons du fragment', () => {
    expect(parseAuthParams('luzzyai://auth-callback#access_token=a.b.c&refresh_token=r').refresh_token).toBe('r');
  });

  test('ignore une séquence invalide sans lever d’erreur', () => {
    expect(parseAuthParams('x://y#a=%E0%A4%A&b=2')).toEqual({ b: '2' });
  });
});

describe('isBannedError', () => {
  test('reconnaît les formes renvoyées par Supabase', () => {
    expect(isBannedError('user_banned')).toBe(true);
    expect(isBannedError(undefined, 'User is banned')).toBe(true);
    expect(isBannedError('account_banned')).toBe(true);
  });

  test('ne confond pas les autres erreurs', () => {
    expect(isBannedError('access_denied', 'invalid_grant', undefined)).toBe(false);
  });
});

describe('notification', () => {
  test('un abonné retiré n’est plus appelé', () => {
    let calls = 0;
    const unsubscribe = onAccountBanned(() => calls++);
    notifyAccountBanned();
    unsubscribe();
    notifyAccountBanned();
    expect(calls).toBe(1);
  });
});
