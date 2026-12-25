import { Tabs, useRouter } from "expo-router";
import { Home, Dumbbell, Activity, Sparkles, User } from "lucide-react-native";
import React, { type ComponentProps, useEffect } from "react";
import { Easing } from "react-native";

import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { useLanguage } from "@/contexts/LanguageContext";
import { useReduceMotion } from "@/hooks/useReduceMotion";
import { TAB_CROSS_FADE, TAB_CROSS_FADE_MS } from "@/lib/navigationTheme";

type BottomTabNavigationOptions = Exclude<ComponentProps<typeof Tabs>["screenOptions"], ((...args: never[]) => unknown) | undefined>;

/** Fondu où l'un des deux onglets reste toujours opaque : le fond n'apparaît jamais entre les deux. */
const tabCrossFade: BottomTabNavigationOptions['sceneStyleInterpolator'] = ({ current }) => ({
  sceneStyle: { opacity: current.progress.interpolate(TAB_CROSS_FADE) },
});

const TAB_TRANSITION: BottomTabNavigationOptions['transitionSpec'] = {
  animation: 'timing',
  config: { duration: TAB_CROSS_FADE_MS, easing: Easing.inOut(Easing.ease) },
};

export default function TabLayout() {
  const { theme } = useTheme();
  const { t } = useLanguage();
  const router = useRouter();
  const reduceMotion = useReduceMotion();
  const { user, profile, isLoading, error } = useAuth();

  // Garde réactive : une session sans profil en base ne peut jamais atteindre l'application.
  // Une erreur de chargement n'est pas traitée comme « pas de profil » (évite d'enfermer un joueur existant).
  const needsOnboarding = !isLoading && user !== null && profile === null && !error;

  useEffect(() => {
    if (needsOnboarding) router.replace("/onboarding");
  }, [needsOnboarding, router]);

  if (needsOnboarding) return null;

  return (
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: theme.colors.primary,
        tabBarInactiveTintColor: theme.colors.textSecondary,
        tabBarStyle: {
          backgroundColor: theme.colors.background,
          borderTopColor: theme.colors.border,
        },
        headerShown: false,
        // Onglets montés d'avance : aucun écran vide à la première visite.
        lazy: false,
        animation: reduceMotion ? 'none' : 'fade',
        transitionSpec: TAB_TRANSITION,
        sceneStyleInterpolator: tabCrossFade,
        sceneStyle: { backgroundColor: theme.colors.background },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: t("tabs.home"),
          tabBarIcon: ({ color, size }) => <Home color={color} size={size} />,
        }}
      />
      <Tabs.Screen
        name="exercises"
        options={{
          title: t("tabs.exercises"),
          tabBarIcon: ({ color, size }) => <Dumbbell color={color} size={size} />,
        }}
      />
      <Tabs.Screen
        name="coach"
        options={{
          title: t("tabs.coach"),
          tabBarIcon: ({ color, size }) => <Sparkles color={color} size={size} />,
        }}
      />
      <Tabs.Screen
        name="activity"
        options={{
          title: t("tabs.activity"),
          tabBarIcon: ({ color, size }) => <Activity color={color} size={size} />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: t("tabs.profile"),
          tabBarIcon: ({ color, size }) => <User color={color} size={size} />,
        }}
      />
    </Tabs>
  );
}
