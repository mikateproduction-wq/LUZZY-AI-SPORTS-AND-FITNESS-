import React from "react";
import { View, Text, StyleSheet, TouchableOpacity } from "react-native";

import { useTheme } from "@/contexts/ThemeContext";
import { useLanguage } from "@/contexts/LanguageContext";
import { logger } from "@/utils/logger";

type Props = {
  children: React.ReactNode;
};

type ImplProps = Props & {
  theme: ReturnType<typeof useTheme>["theme"];
  t: ReturnType<typeof useLanguage>["t"];
};

type State = {
  hasError: boolean;
};

class ErrorBoundaryImpl extends React.Component<ImplProps, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: unknown) {
    logger.error("[ErrorBoundary] caught error", error);
  }

  private handleRetry = () => {
    this.setState({ hasError: false });
  };

  render() {
    if (this.state.hasError) {
      const { theme, t } = this.props;
      return (
        <View
          style={[styles.container, { backgroundColor: theme.colors.background }]}
          testID="errorBoundary.container"
        >
          <View style={[styles.card, { backgroundColor: theme.colors.surface }]}> 
            <Text style={[styles.title, { color: theme.colors.text }]}>{t("error.boundaryTitle")}</Text>
            <Text style={[styles.subtitle, { color: theme.colors.textSecondary }]}>
              {t("error.unexpected")}
            </Text>
            <TouchableOpacity
              onPress={this.handleRetry}
              accessibilityRole="button"
              style={[styles.button, { backgroundColor: theme.colors.accent }]}
              testID="errorBoundary.retry"
            >
              <Text style={[styles.buttonText, { color: theme.colors.onAccent }]}>{t("error.retry")}</Text>
            </TouchableOpacity>
          </View>
        </View>
      );
    }

    return this.props.children;
  }
}

function ErrorBoundaryWithTheme(props: Props) {
  const { theme } = useTheme();
  const { t } = useLanguage();
  return <ErrorBoundaryImpl {...props} theme={theme} t={t} />;
}

export const AppErrorBoundary = React.memo(ErrorBoundaryWithTheme);

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    padding: 20,
  },
  card: {
    width: "100%",
    borderRadius: 18,
    padding: 18,
  },
  title: {
    fontSize: 22,
    fontWeight: "800" as const,
    marginBottom: 6,
  },
  subtitle: {
    fontSize: 14,
    lineHeight: 20,
    marginBottom: 14,
  },
  button: {
    borderRadius: 14,
    paddingVertical: 12,
    alignItems: "center",
  },
  buttonText: {
    fontWeight: "700" as const,
    fontSize: 15,
  },
});
