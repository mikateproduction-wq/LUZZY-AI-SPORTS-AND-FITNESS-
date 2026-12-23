import { describe, expect, mock, test } from 'bun:test';

mock.module('@/lib/supabase', () => ({ supabaseRequest: async () => ({ data: null, error: null }) }));
const { buildInviteUrl, parseInviteToken } = await import('@/lib/social');

const token = 'ab'.repeat(32);

describe("lien d'ami", () => {
  test('accepte le lien et le jeton seul', () => {
    expect(parseInviteToken(buildInviteUrl(token))).toBe(token);
    expect(parseInviteToken(`  ${token.toUpperCase()} `)).toBe(token);
  });
  test('refuse tout le reste', () => {
    for (const value of ['', 'https://evil.test/?token=' + token, `luzzyai://invite?token=${token}&x=1`, token + 'a']) {
      expect(parseInviteToken(value)).toBeNull();
    }
  });
});
