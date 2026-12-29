import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { router, Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import * as SplashScreen from "expo-splash-screen";
import * as Linking from "expo-linking";
import React, { memo, useEffect, useRef, useState, useCallback } from "react";
import { Animated, Easing, StyleSheet, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";

import { LanguageProvider, useLanguage } from "@/contexts/LanguageContext";
import { ThemeProvider, useTheme } from "@/contexts/ThemeContext";
import { ProfileProvider } from "@/contexts/ProfileContext";
import { ActivityProvider } from "@/contexts/ActivityContext";
import { FavoritesProvider } from "@/contexts/FavoritesContext";
import { NotificationProvider } from "@/contexts/NotificationContext";
import { AppVisibleProvider } from "@/contexts/AppVisibleContext";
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

interface AppPreloaderProps {
  enabled: boolean;
  onReady: () => void;
}

/**
 * Prépare l'application derrière la fin de la vidéo, pour ne pas la construire sur un écran noir.
 * Réservé aux sessions déjà ouvertes : sur iOS, l'écran de connexion est une fenêtre modale qui passerait
 * par-dessus la vidéo.
 */
function AppPreloader({ enabled, onReady }: AppPreloaderProps) {
  const { user, isLoading } = useAuth();
  const canPreload = enabled && !isLoading && user !== null;

  useEffect(() => {
    if (canPreload) onReady();
  }, [canPreload, onReady]);

  return null;
}

interface StartupRouteControllerProps {
  /** La vidéo et le chargement sont terminés : une fenêtre modale peut s'ouvrir. */
  introDone: boolean;
  onReady: () => void;
}

function StartupRouteController({ introDone, onReady }: StartupRouteControllerProps) {
  const { user, profile, isLoading } = useAuth();
  const [routed, setRouted] = useState<boolean>(false);
  const hasRoutedRef = useRef<boolean>(false);
  const opensAppRef = useRef<boolean>(false);

  useEffect(() => {
    if (isLoading || hasRoutedRef.current || (!user && !introDone)) return;

    hasRoutedRef.current = true;
    opensAppRef.current = user !== null && profile !== null;
    router.replace(!user ? "/auth" : profile ? "/(tabs)" : "/onboarding");
    setRouted(true);
  }, [introDone, isLoading, user, profile]);

  // Démarrage à froid par un lien d'ami : la redirection initiale ne doit pas le perdre.
  useEffect(() => {
    if (!routed || !introDone || !opensAppRef.current) return;
    void Linking.getInitialURL()
      .then((url) => {
        const token = url ? parseInviteToken(url) : null;
        if (token) router.push({ pathname: "/invite", params: { token } });
      })
      .catch((error) => logger.error("[App] lien initial illisible", error));
  }, [introDone, routed]);

  useEffect(() => {
    if (!routed) return;
    let frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(onReady);
    });
    return () => cancelAnimationFrame(frame);
  }, [onReady, routed]);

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

/** Mémorisée : les étapes du démarrage ne doivent pas redessiner toute l'application. */
const RootLayoutNav = memo(function RootLayoutNav() {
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
});

export default function RootLayout() {
  const [phase, setPhase] = useState<AppPhase>("intro");
  const [preloadAllowed, setPreloadAllowed] = useState(false);
  const [showApp, setShowApp] = useState(false);
  const [destinationReady, setDestinationReady] = useState(false);

  const preloadedRef = useRef<boolean>(false);
  const [appOpacity] = useState(() => new Animated.Value(0));

  useEffect(() => {
    SplashScreen.hideAsync();
  }, []);

  // La vidéo s'est déjà fondue au noir, et l'écran de chargement démarre sur du noir : aucun voile entre les deux.
  const handlePreloadAllowed = useCallback(() => setPreloadAllowed(true), []);

  const handlePreloaded = useCallback(() => {
    preloadedRef.current = true;
    setShowApp(true);
  }, []);

  const handleIntroFinished = useCallback(() => {
    logger.log("[App] Intro finished");
    // Application déjà prête derrière la vidéo : elle apparaît sans passer par l'écran de chargement.
    setPhase(preloadedRef.current ? "routing" : "loading");
  }, []);

  const handleLoadingFinished = useCallback(() => {
    setShowApp(true);
    setPhase("routing");
  }, []);

  const handleStartupDestinationReady = useCallback(() => setDestinationReady(true), []);

  // L'application apparaît quand la vidéo est terminée et que l'écran d'arrivée est prêt.
  useEffect(() => {
    if (phase !== "routing" || !destinationReady) return;
    Animated.timing(appOpacity, {
      toValue: 1,
      duration: 400,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: true,
    }).start(() => setPhase("ready"));
  }, [appOpacity, destinationReady, phase]);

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
                    <AppPreloader enabled={preloadAllowed} onReady={handlePreloaded} />

                    {showApp && (
                      <Animated.View
                        style={[StyleSheet.absoluteFill, { opacity: phase === "ready" ? 1 : appOpacity }]}
                        accessibilityElementsHidden={phase !== "ready"}
                        importantForAccessibility={phase === "ready" ? "auto" : "no-hide-descendants"}
                      >
                        <AppVisibleProvider value={phase === "ready"}>
                          <RootLayoutNav />
                        </AppVisibleProvider>
                        <StartupRouteController
                          introDone={phase === "routing" || phase === "ready"}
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
                        <IntroVideoOverlay onPreload={handlePreloadAllowed} onFinished={handleIntroFinished} />
                      </View>
                    )}

                    <ThemeVeil />
                    {/* Remontée avec l'application, pour rester prioritaire sur la barre d'état du thème clair. */}
                    {phase !== "ready" && <StatusBar key={showApp ? "app" : "intro"} style="light" />}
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
