import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { router, Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import * as SplashScreen from "expo-splash-screen";
import * as Linking from "expo-linking";
import React, { useEffect, useRef, useState, useCallback } from "react";
import { Animated, Easing, StyleSheet, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";

import { LanguageProvider, useLanguage } from "@/contexts/LanguageContext";
import { ThemeProvider, useTheme } from "@/contexts/ThemeContext";
import { ProfileProvider } from "@/contexts/ProfileContext";
import { ActivityProvider } from "@/contexts/ActivityContext";
import { FavoritesProvider } from "@/contexts/FavoritesContext";
import { NotificationProvider } from "@/contexts/NotificationContext";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import IntroVideoOverlay from "@/components/IntroVideoOverlay";
import { ResponsiveFrame } from "@/components/ResponsiveFrame";
import { DialogProvider } from "@/components/DialogProvider";
import { SnackbarProvider } from "@/components/SnackbarProvider";
import { RankUpCelebration } from "@/components/RankUpCelebration";
import LoadingOverlay from "@/components/LoadingOverlay";
import { NavigationTheme } from "@/components/NavigationTheme";
import { ThemeVeil } from "@/components/ThemeVeil";
import { logger } from "@/utils/logger";
import { parseInviteToken } from "@/lib/social";

SplashScreen.preventAutoHideAsync();

const queryClient = new QueryClient();

type AppPhase = "intro" | "loading" | "routing" | "ready";

interface StartupRouteControllerProps {
  enabled: boolean;
  onReady: () => void;
}

function StartupRouteController({ enabled, onReady }: StartupRouteControllerProps) {
  const { user, profile, isLoading } = useAuth();
  const hasRoutedRef = useRef<boolean>(false);

  useEffect(() => {
    if (!enabled || isLoading || hasRoutedRef.current) return;

    hasRoutedRef.current = true;
    router.replace(!user ? "/auth" : profile ? "/(tabs)" : "/onboarding");
    // Démarrage à froid par un lien d'ami : la redirection initiale ne doit pas le perdre.
    if (user && profile) {
      void Linking.getInitialURL()
        .then((url) => {
          const token = url ? parseInviteToken(url) : null;
          if (token) router.push({ pathname: "/invite", params: { token } });
        })
        .catch((error) => logger.error("[App] lien initial illisible", error));
    }

    const frame = requestAnimationFrame(() => {
      requestAnimationFrame(onReady);
    });

    return () => cancelAnimationFrame(frame);
  }, [enabled, isLoading, onReady, user, profile]);

  return null;
}

/** Renvoie vers l'écran de connexion dès qu'un bannissement est détecté, quel que soit l'écran ouvert. */
function BannedAccountRedirect() {
  const { isBanned, isLoading } = useAuth();

  useEffect(() => {
    if (!isBanned || isLoading) return;
    if (router.canDismiss()) router.dismissAll();
    router.replace("/auth");
  }, [isBanned, isLoading]);

  return null;
}

function RootLayoutNav() {
  const { t } = useLanguage();
  const { theme } = useTheme();
  return (
    <NavigationTheme>
    <ResponsiveFrame>
      <DialogProvider>
        <SnackbarProvider>
        <Stack
          screenOptions={{
            headerBackTitle: t("common.back"),
            contentStyle: { backgroundColor: theme.colors.background },
          }}
        >
          <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
          <Stack.Screen name="auth" options={{ headerShown: false, presentation: "fullScreenModal" }} />
          <Stack.Screen name="onboarding" options={{ headerShown: false, gestureEnabled: false }} />
          <Stack.Screen name="leaderboard" options={{ headerShown: false }} />
          <Stack.Screen name="settings" options={{ headerShown: false }} />
          <Stack.Screen name="exercise/[id]" options={{ headerShown: false }} />
          <Stack.Screen name="timer" options={{ headerShown: false }} />
          <Stack.Screen name="invite" options={{ headerShown: false, presentation: "modal" }} />
          <Stack.Screen name="+not-found" />
        </Stack>
        <RankUpCelebration />
        <BannedAccountRedirect />
        </SnackbarProvider>
      </DialogProvider>
    </ResponsiveFrame>
    </NavigationTheme>
  );
}

export default function RootLayout() {
  const [phase, setPhase] = useState<AppPhase>("intro");
  const [showApp, setShowApp] = useState(false);

  const [appOpacity] = useState(() => new Animated.Value(0));

  useEffect(() => {
    SplashScreen.hideAsync();
  }, []);

  // La vidéo s'est déjà fondue au noir, et l'écran de chargement démarre sur du noir : aucun voile entre les deux.
  const handleIntroFinished = useCallback(() => {
    logger.log("[App] Intro finished — showing loading");
    setPhase("loading");
  }, []);

  const handleLoadingFinished = useCallback(() => {
    setShowApp(true);
    setPhase("routing");
  }, []);

  const handleStartupDestinationReady = useCallback(() => {
    Animated.timing(appOpacity, {
      toValue: 1,
      duration: 400,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: true,
    }).start(() => setPhase("ready"));
  }, [appOpacity]);

  return (
    <QueryClientProvider client={queryClient}>
      <GestureHandlerRootView style={{ flex: 1 }}>
        <LanguageProvider>
          <ThemeProvider>
            <AuthProvider>
              <ProfileProvider>
                <ActivityProvider>
                  <FavoritesProvider>
                  <NotificationProvider>
                  <View style={styles.root}>
                    {(showApp || phase === "ready") && (
                      <Animated.View style={[StyleSheet.absoluteFill, { opacity: phase === "ready" ? 1 : appOpacity }]}>
                        <RootLayoutNav />
                        <StartupRouteController
                          enabled={phase === "routing"}
                          onReady={handleStartupDestinationReady}
                        />
                      </Animated.View>
                    )}

                    {phase === "loading" && (
                      <View style={StyleSheet.absoluteFill}>
                        <LoadingOverlay onFinished={handleLoadingFinished} />
                      </View>
                    )}

                    {phase === "intro" && (
                      <View style={StyleSheet.absoluteFill}>
                        <IntroVideoOverlay onFinished={handleIntroFinished} />
                      </View>
                    )}

                    <ThemeVeil />
                    {phase !== "ready" && <StatusBar style="light" />}
                  </View>
                  </NotificationProvider>
                </FavoritesProvider>
              </ActivityProvider>
            </ProfileProvider>
            </AuthProvider>
          </ThemeProvider>
        </LanguageProvider>
      </GestureHandlerRootView>
    </QueryClientProvider>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: "#000",
  },
});
