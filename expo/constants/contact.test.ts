import { describe, expect, test } from 'bun:test';

import { CONTACT_EMAIL } from './contact';

describe('CONTACT_EMAIL', () => {
  test('est l’adresse publique de MIKATÉ PRODUCTION', () => {
    expect(CONTACT_EMAIL).toBe('mikateproduction@gmail.com');
  });

  test('a un format d’adresse e-mail valide, sans espace', () => {
    expect(CONTACT_EMAIL).toMatch(/^[^\s@]+@[^\s@]+\.[^\s@]+$/);
  });
});
