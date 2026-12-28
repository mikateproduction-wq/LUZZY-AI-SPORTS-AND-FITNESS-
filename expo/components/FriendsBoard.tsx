import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, FlatList, Modal, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import * as Clipboard from 'expo-clipboard';
import { UserMinus } from 'lucide-react-native';

import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { touchHitSlop } from '@/lib/a11y';
import {
  createFriendInvite,
  fetchFriendLeaderboard,
  fetchFriendRequests,
  respondFriendRequest,
  parseInviteToken,
  removeFriend,
  type FriendInvite,
  type FriendRequest,
  type FriendRow,
  type InviteError,
} from '@/lib/social';
import { logger } from '@/utils/logger';

const INVITE_ERROR_KEYS = {
  profile_required: 'invite.profileRequired',
  too_many_invites: 'invite.tooMany',
  too_many_attempts: 'invite.tooManyAttempts',
  network: 'invite.network',
  unknown: 'leaderboard.error',
} as const;

function formatCountdown(ms: number): string {
  const seconds = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

/** Lien d'ami : le jeton reste en mémoire et disparaît avec la fenêtre. */
function InviteModal({ visible, onClose }: { visible: boolean; onClose: () => void }) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const [invite, setInvite] = useState<FriendInvite | null>(null);
  const [error, setError] = useState<InviteError | null>(null);
  const [copied, setCopied] = useState<boolean>(false);
  const [now, setNow] = useState<number>(() => Date.now());
  const [busy, setBusy] = useState<boolean>(false);

  const generate = useCallback(async () => {
    setBusy(true);
    setError(null);
    setCopied(false);
    const result = await createFriendInvite();
    setInvite(result.data);
    setError(result.error);
    setNow(Date.now());
    setBusy(false);
  }, []);

  useEffect(() => {
    if (visible) {
      void generate();
    } else {
      setInvite(null);
    }
  }, [visible, generate]);

  useEffect(() => {
    if (!invite) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [invite]);

  const remaining = invite ? invite.expiresAt - now : 0;
  const active = invite !== null && remaining > 0;

  const copy = async () => {
    if (!invite || !active) return;
    try {
      await Clipboard.setStringAsync(invite.url);
      setCopied(true);
    } catch (err) {
      logger.error('[FriendsBoard] clipboard unavailable', err);
    }
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={[styles.sheet, { backgroundColor: theme.colors.surface }]}>
          <Text style={[styles.sheetTitle, { color: theme.colors.text }]} accessibilityRole="header">
            {t('invite.title')}
          </Text>
          <Text style={{ color: theme.colors.textSecondary }}>{t('invite.privacy')}</Text>
          {busy && <ActivityIndicator color={theme.colors.primary} />}
          {error && <Text style={{ color: theme.colors.error }}>{t(INVITE_ERROR_KEYS[error])}</Text>}
          {invite && active && (
            <>
              <Text selectable numberOfLines={2} style={{ color: theme.colors.text, fontSize: 12 }}>
                {invite.url}
              </Text>
              <Text style={{ color: theme.colors.textSecondary }}>
                {t('invite.expires', { time: formatCountdown(remaining) })}
              </Text>
              <Pressable
                onPress={() => void copy()}
                accessibilityRole="button"
                style={[styles.button, { backgroundColor: theme.colors.accent }]}
              >
                <Text style={[styles.buttonText, { color: theme.colors.onAccent }]}>{t(copied ? 'invite.copied' : 'invite.copy')}</Text>
              </Pressable>
            </>
          )}
          {invite && !active && <Text style={{ color: theme.colors.warning }}>{t('invite.expired')}</Text>}
          {!busy && !active && (
            <Pressable onPress={() => void generate()} accessibilityRole="button" style={styles.linkButton}>
              <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('invite.new')}</Text>
            </Pressable>
          )}
          <Pressable onPress={onClose} accessibilityRole="button" style={styles.linkButton}>
            <Text style={{ color: theme.colors.textSecondary }}>{t('common.close')}</Text>
          </Pressable>
        </View>
      </View>
    </Modal>
  );
}

/** Classement entre amis et demandes à confirmer. */
export function FriendsBoard() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const [requests, setRequests] = useState<FriendRequest[]>([]);
  const [rows, setRows] = useState<FriendRow[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [failed, setFailed] = useState<boolean>(false);
  const [inviting, setInviting] = useState<boolean>(false);
  const [link, setLink] = useState<string>('');
  const [linkInvalid, setLinkInvalid] = useState<boolean>(false);

  const load = useCallback(async () => {
    setLoading(true);
    setFailed(false);
    const [{ data, error }, pending] = await Promise.all([fetchFriendLeaderboard(), fetchFriendRequests()]);
    setRequests(pending.data ?? []);
    if (error) {
      logger.error('[FriendsBoard] fetch failed', { status: error.status, code: error.code });
    }
    setRows(data ?? []);
    setFailed(error !== null);
    setLoading(false);
  }, []);

  // Recharge aussi au retour de l'écran d'invitation.
  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load])
  );

  const openLink = () => {
    const token = parseInviteToken(link);
    setLinkInvalid(token === null);
    if (!token) return;
    setLink('');
    router.push({ pathname: '/invite', params: { token } });
  };

  const confirmRemove = (pseudo: string) => {
    Alert.alert(t('friends.remove'), t('friends.removeConfirm', { name: pseudo }), [
      { text: t('common.cancel'), style: 'cancel' },
      {
        text: t('friends.remove'),
        style: 'destructive',
        onPress: () => {
          void (async () => {
            const error = await removeFriend(pseudo);
            if (error) setFailed(true);
            else await load();
          })();
        },
      },
    ]);
  };

  const respond = async (id: string, accept: boolean) => {
    const error = await respondFriendRequest(id, accept);
    if (error) Alert.alert(t(INVITE_ERROR_KEYS[error]));
    await load();
  };

  const header = (
      <View style={styles.tools}>
        <Pressable
          onPress={() => setInviting(true)}
          accessibilityRole="button"
          style={[styles.button, { backgroundColor: theme.colors.accent }]}
        >
          <Text style={[styles.buttonText, { color: theme.colors.onAccent }]}>{t('friends.invite')}</Text>
        </Pressable>
        <View style={styles.pasteRow}>
          <TextInput
            value={link}
            onChangeText={(value) => {
              setLink(value);
              setLinkInvalid(false);
            }}
            placeholder={t('friends.paste')}
            placeholderTextColor={theme.colors.textSecondary}
            accessibilityLabel={t('friends.paste')}
            autoCapitalize="none"
            autoCorrect={false}
            maxLength={200}
            style={[styles.input, { color: theme.colors.text, borderColor: theme.colors.border }]}
          />
          <Pressable onPress={openLink} accessibilityRole="button" hitSlop={touchHitSlop(24)}>
            <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('friends.add')}</Text>
          </Pressable>
        </View>
        {linkInvalid && <Text style={{ color: theme.colors.error }}>{t('invite.invalid')}</Text>}
        {requests.length > 0 && (
          <View style={styles.requests}>
            <Text style={{ color: theme.colors.text, fontWeight: '700' }}>{t('friends.requests')}</Text>
            <Text style={{ color: theme.colors.textSecondary, fontSize: 12 }}>{t('friends.requestWarning')}</Text>
            {requests.map((request) => (
              <View key={request.request_id} style={styles.pasteRow}>
                <Text style={[styles.flex, { color: theme.colors.text }]}>{request.pseudo}</Text>
                <Pressable
                  onPress={() => void respond(request.request_id, true)}
                  accessibilityRole="button"
                  hitSlop={touchHitSlop(24)}
                >
                  <Text style={{ color: theme.colors.primary, fontWeight: '700' }}>{t('friends.accept')}</Text>
                </Pressable>
                <Pressable
                  onPress={() => void respond(request.request_id, false)}
                  accessibilityRole="button"
                  hitSlop={touchHitSlop(24)}
                >
                  <Text style={{ color: theme.colors.textSecondary }}>{t('friends.decline')}</Text>
                </Pressable>
              </View>
            ))}
          </View>
        )}
      </View>
  );

  const alone = rows.length <= 1;

  return (
    <View style={styles.flex}>
      {loading ? (
        <ActivityIndicator style={styles.loading} color={theme.colors.primary} />
      ) : failed ? (
        <View style={styles.loading}>
          <Text style={{ color: theme.colors.textSecondary }}>{t('leaderboard.error')}</Text>
          <Pressable onPress={() => void load()} accessibilityRole="button" style={styles.linkButton}>
            <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('common.retry')}</Text>
          </Pressable>
        </View>
      ) : (
        <FlatList
          data={rows}
          keyExtractor={(item) => `${item.rank}-${item.pseudo}`}
          keyboardShouldPersistTaps="handled"
          ListHeaderComponent={header}
          ListFooterComponent={
            alone ? <Text style={[styles.caption, { color: theme.colors.textSecondary }]}>{t('friends.empty')}</Text> : undefined
          }
          renderItem={({ item }) => (
            <View style={[styles.row, { borderBottomColor: theme.colors.border }]}>
              <Text style={[styles.rank, { color: theme.colors.textSecondary }]}>{item.rank}</Text>
              <Text style={[styles.flex, { color: item.is_me ? theme.colors.primary : theme.colors.text, fontWeight: '600' }]}>
                {item.is_me ? `${item.pseudo} (${t('friends.you')})` : item.pseudo}
              </Text>
              <Text style={{ color: theme.colors.primary, fontWeight: '700' }}>{item.xp} XP</Text>
              {!item.is_me && (
                <Pressable
                  onPress={() => confirmRemove(item.pseudo)}
                  accessibilityRole="button"
                  accessibilityLabel={`${t('friends.remove')} ${item.pseudo}`}
                  hitSlop={touchHitSlop(20)}
                >
                  <UserMinus size={18} color={theme.colors.textSecondary} />
                </Pressable>
              )}
            </View>
          )}
        />
      )}
      <InviteModal visible={inviting} onClose={() => setInviting(false)} />
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  requests: { gap: 8, paddingTop: 8 },
  tools: { paddingHorizontal: 20, paddingBottom: 8, gap: 10 },
  pasteRow: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  input: { flex: 1, borderWidth: 1, borderRadius: 12, paddingHorizontal: 12, paddingVertical: 10 },
  button: { borderRadius: 12, paddingVertical: 12, alignItems: 'center' },
  buttonText: { fontWeight: '700' },
  linkButton: { alignItems: 'center', paddingVertical: 8 },
  caption: { paddingHorizontal: 20, paddingVertical: 12, textAlign: 'center' },
  loading: { marginTop: 40, alignItems: 'center' },
  row: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 20, paddingVertical: 14, borderBottomWidth: StyleSheet.hairlineWidth, gap: 12 },
  rank: { width: 36, fontWeight: '700', textAlign: 'center' },
  backdrop: { flex: 1, backgroundColor: 'rgba(0,0,0,0.6)', justifyContent: 'center', padding: 24 },
  sheet: { borderRadius: 20, padding: 20, gap: 12 },
  sheetTitle: { fontSize: 18, fontWeight: '700' },
});
