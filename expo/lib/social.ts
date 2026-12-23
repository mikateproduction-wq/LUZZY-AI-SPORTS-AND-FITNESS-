import { supabaseRequest, type SupabaseError } from '@/lib/supabase';

/** Durée de vie d'un lien d'invitation, identique à la limite imposée par le serveur. */
export const INVITE_TTL_MS = 10 * 60 * 1000;

const INVITE_PREFIX = 'luzzyai://invite?token=';
const TOKEN_PATTERN = /^[0-9a-f]{64}$/;
const LINK_PATTERN = /^luzzyai:\/\/\/?invite\/?\?token=([0-9a-f]{64})$/;

export interface FriendRow {
  rank: number;
  pseudo: string;
  xp: number;
  is_me: boolean;
}

export interface FriendRequest {
  request_id: string;
  pseudo: string;
}

export interface FriendInvite {
  token: string;
  url: string;
  expiresAt: number;
}

export type RedeemStatus = 'pending' | 'already_friends' | 'self' | 'invalid' | 'friend_limit';

export type InviteError = 'profile_required' | 'too_many_invites' | 'too_many_attempts' | 'network' | 'unknown';

/** Extrait le jeton d'un lien collé (ou du jeton seul). Tout autre contenu est refusé. */
export function parseInviteToken(input: string): string | null {
  const value = input.trim().toLowerCase();
  if (value.length > 200) return null;
  if (TOKEN_PATTERN.test(value)) return value;
  return LINK_PATTERN.exec(value)?.[1] ?? null;
}

export function buildInviteUrl(token: string): string {
  return `${INVITE_PREFIX}${token}`;
}

export function toInviteError(error: SupabaseError): InviteError {
  if (error.message === 'profile_required') return 'profile_required';
  if (error.message === 'too_many_attempts') return 'too_many_attempts';
  if (error.message === 'too_many_active_invites' || error.message === 'too_many_invites_created') {
    return 'too_many_invites';
  }
  return error.status === 0 ? 'network' : 'unknown';
}

export async function createFriendInvite(): Promise<{ data: FriendInvite | null; error: InviteError | null }> {
  const { data, error } = await supabaseRequest<{ invite_token: string; invite_expires_at: string }[]>(
    'rpc/create_friend_invite',
    { method: 'POST', body: {} }
  );
  if (error) return { data: null, error: toInviteError(error) };
  const row = data?.[0];
  if (!row || !TOKEN_PATTERN.test(row.invite_token)) return { data: null, error: 'unknown' };
  const serverExpiry = Date.parse(row.invite_expires_at);
  // Borne locale : une horloge d'appareil décalée ne doit jamais afficher plus de 10 minutes.
  const expiresAt = Number.isNaN(serverExpiry)
    ? Date.now() + INVITE_TTL_MS
    : Math.min(serverExpiry, Date.now() + INVITE_TTL_MS);
  return { data: { token: row.invite_token, url: buildInviteUrl(row.invite_token), expiresAt }, error: null };
}

export async function redeemFriendInvite(
  token: string
): Promise<{ data: { status: RedeemStatus; friendPseudo: string | null } | null; error: InviteError | null }> {
  if (!TOKEN_PATTERN.test(token)) return { data: { status: 'invalid', friendPseudo: null }, error: null };
  const { data, error } = await supabaseRequest<
    | { status: RedeemStatus; friend_pseudo: string | null }
    | { status: RedeemStatus; friend_pseudo: string | null }[]
  >('rpc/redeem_friend_invite', { method: 'POST', body: { p_token: token } });
  if (error) return { data: null, error: toInviteError(error) };
  const row = Array.isArray(data) ? data[0] : data;
  if (!row) return { data: null, error: 'unknown' };
  return { data: { status: row.status, friendPseudo: row.friend_pseudo ?? null }, error: null };
}

export async function fetchFriendLeaderboard(): Promise<{ data: FriendRow[] | null; error: SupabaseError | null }> {
  return supabaseRequest<FriendRow[]>('rpc/get_friend_leaderboard', { method: 'POST', body: {} });
}

export async function removeFriend(pseudo: string): Promise<SupabaseError | null> {
  const { error } = await supabaseRequest<boolean>('rpc/remove_friend', {
    method: 'POST',
    body: { p_pseudo: pseudo },
  });
  return error;
}

export async function fetchFriendRequests(): Promise<{ data: FriendRequest[] | null; error: SupabaseError | null }> {
  return supabaseRequest<FriendRequest[]>('rpc/get_my_friend_requests', { method: 'POST', body: {} });
}

/** Seul le créateur du lien peut confirmer : un lien intercepté ne suffit pas à devenir ami. */
export async function respondFriendRequest(requestId: string, accept: boolean): Promise<InviteError | null> {
  const { error } = await supabaseRequest<string>('rpc/respond_friend_request', {
    method: 'POST',
    body: { p_request_id: requestId, p_accept: accept },
  });
  return error ? toInviteError(error) : null;
}
