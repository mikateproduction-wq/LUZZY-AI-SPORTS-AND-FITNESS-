import React from 'react';
import { Linking, Platform, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Linkedin } from 'lucide-react-native';

import { BrandIcon } from '@/components/BrandIcon';
import { useLanguage } from '@/contexts/LanguageContext';
import { touchHitSlop } from '@/lib/a11y';
import { logger } from '@/utils/logger';

type SocialLinkDefinition = {
  id: string;
  /** Nom du réseau, utilisé dans le libellé d'accessibilité. */
  network: string;
  /** Texte visible du bouton (handle ou libellé traduit). */
  label: string;
  url: string;
  backgroundColor: string;
  icon: React.ReactNode;
};

/**
 * Liste unique des comptes officiels de MIKATÉ PRODUCTION, partagée par le profil et les réglages.
 * Chaque bouton ouvre le lien dans l'application du téléphone (ou un nouvel onglet sur le web).
 */
export function SocialLinks() {
  const { t } = useLanguage();

  const links: SocialLinkDefinition[] = [
    {
      id: 'x',
      network: 'X',
      label: '@mikatproduction',
      url: 'https://x.com/mikatproduction',
      backgroundColor: '#000000',
      icon: <BrandIcon name="x" size={18} color="#FFFFFF" />,
    },
    {
      id: 'facebook',
      network: 'Facebook',
      label: t('social.facebook'),
      url: 'https://web.facebook.com/profile.php?id=61588056604314',
      backgroundColor: '#1877F2',
      icon: <BrandIcon name="facebook" size={20} color="#FFFFFF" />,
    },
    {
      id: 'instagram',
      network: 'Instagram',
      label: '@mikateproduction01',
      url: 'https://www.instagram.com/mikateproduction01/',
      backgroundColor: '#E1306C',
      icon: <BrandIcon name="instagram" size={20} color="#FFFFFF" />,
    },
    {
      id: 'github',
      network: 'GitHub',
      label: t('social.github'),
      url: 'https://github.com/mikateproduction-wq',
      backgroundColor: '#181717',
      icon: <BrandIcon name="github" size={20} color="#FFFFFF" />,
    },
    {
      id: 'linkedin',
      network: 'LinkedIn',
      label: t('social.linkedin'),
      url: 'https://www.linkedin.com/company/mikat%C3%A9-production/',
      backgroundColor: '#0A66C2',
      icon: <Linkedin color="#FFFFFF" size={20} />,
    },
  ];

  const openLink = async (url: string) => {
    try {
      if (Platform.OS === 'web') {
        window.open(url, '_blank');
      } else {
        await Linking.openURL(url);
      }
    } catch (error) {
      logger.error('[Social] open URL error', error);
    }
  };

  return (
    <View style={styles.list}>
      {links.map((link) => (
        <TouchableOpacity
          key={link.id}
          style={[styles.button, { backgroundColor: link.backgroundColor }]}
          onPress={() => void openLink(link.url)}
          hitSlop={touchHitSlop(44)}
          activeOpacity={0.8}
          accessibilityRole="button"
          accessibilityLabel={t('social.openProfile', { network: link.network })}
        >
          {link.icon}
          <Text style={styles.label}>{link.label}</Text>
        </TouchableOpacity>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: {
    flexDirection: 'column',
    gap: 10,
  },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    minHeight: 44,
    paddingVertical: 13,
    paddingHorizontal: 18,
    borderRadius: 14,
  },
  label: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '600' as const,
    flex: 1,
  },
});
