import React, { useMemo, useState } from 'react';
import { FlatList, Modal, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { CONTINENT_KEYS } from '@/constants/i18n';
import { UN_COUNTRIES, type Country } from '@/data/countries';
import { touchHitSlop } from '@/lib/a11y';
import { countryFlag } from '@/utils/countryFlag';

export interface CountryPickerModalProps {
  visible: boolean;
  onClose: () => void;
  onSelect: (country: Country) => void;
}

/** Liste des 193 pays avec recherche, partagée par l'inscription, le profil et le classement. */
export function CountryPickerModal({ visible, onClose, onSelect }: CountryPickerModalProps) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const [query, setQuery] = useState<string>('');

  const countries = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return UN_COUNTRIES;
    return UN_COUNTRIES.filter((c) => c.name.toLowerCase().includes(q) || c.code.toLowerCase() === q);
  }, [query]);

  return (
    <Modal visible={visible} animationType="slide" onRequestClose={onClose}>
      <SafeAreaView style={[styles.flex, { backgroundColor: theme.colors.background }]}>
        <View style={styles.header}>
          <TextInput
            value={query}
            onChangeText={setQuery}
            placeholder={t('form.countrySearch')}
            accessibilityLabel={t('form.countrySearch')}
            placeholderTextColor={theme.colors.textSecondary}
            autoCorrect={false}
            style={[
              styles.input,
              { backgroundColor: theme.colors.surface, borderColor: theme.colors.border, color: theme.colors.text },
            ]}
          />
          <Pressable onPress={onClose} accessibilityRole="button" style={styles.close} hitSlop={touchHitSlop(34)}>
            <Text style={{ color: theme.colors.primary, fontWeight: '600' }}>{t('common.close')}</Text>
          </Pressable>
        </View>
        <FlatList
          data={countries}
          keyExtractor={(item) => item.code}
          initialNumToRender={30}
          keyboardShouldPersistTaps="handled"
          renderItem={({ item }) => (
            <Pressable
              onPress={() => {
                setQuery('');
                onSelect(item);
              }}
              accessibilityRole="button"
              style={[styles.row, { borderBottomColor: theme.colors.border }]}
            >
              <Text style={[styles.flex, { color: theme.colors.text }]}>{`${countryFlag(item.code)}  ${item.name}`}</Text>
              <Text style={{ color: theme.colors.textSecondary, fontSize: 12 }}>{t(CONTINENT_KEYS[item.continent])}</Text>
            </Pressable>
          )}
        />
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  header: { flexDirection: 'row', alignItems: 'center', padding: 16, gap: 12 },
  input: { flex: 1, borderWidth: 1, borderRadius: 12, paddingHorizontal: 14, paddingVertical: 12, fontSize: 16 },
  close: { paddingHorizontal: 8, paddingVertical: 8 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
});
