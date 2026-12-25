/**
 * Lecture des erreurs d'authentification Supabase, sans dépendance native (testable).
 */

/** Lit les paires clé=valeur de la requête (?a=b) et du fragment (#c=d) d'une URL de retour OAuth. */
export function parseAuthParams(url: string): Record<string, string> {
  const hashIndex = url.indexOf('#');
  const beforeHash = hashIndex === -1 ? url : url.slice(0, hashIndex);
  const queryIndex = beforeHash.indexOf('?');
  const parts = [
    queryIndex === -1 ? '' : beforeHash.slice(queryIndex + 1),
    hashIndex === -1 ? '' : url.slice(hashIndex + 1),
  ];

  const out: Record<string, string> = {};
  for (const pair of parts.join('&').split('&')) {
    const eq = pair.indexOf('=');
    if (eq <= 0) continue;
    try {
      const key = decodeURIComponent(pair.slice(0, eq));
      out[key] = decodeURIComponent(pair.slice(eq + 1).replace(/\+/g, ' '));
    } catch {
      // Séquence %xx invalide : la paire est ignorée.
    }
  }
  return out;
}

/** Vrai si l'une des valeurs désigne un compte banni (`user_banned`, `account_banned`, « User is banned »). */
export function isBannedError(...values: unknown[]): boolean {
  return values.some(
    (value) => typeof value === 'string' && /user_banned|account_banned|user is banned/i.test(value)
  );
}

type Listener = () => void;

const bannedListeners = new Set<Listener>();

/** S'abonne à la découverte d'un bannissement pendant une requête. */
export function onAccountBanned(listener: Listener): () => void {
  bannedListeners.add(listener);
  return () => {
    bannedListeners.delete(listener);
  };
}

export function notifyAccountBanned(): void {
  bannedListeners.forEach((listener) => listener());
}
