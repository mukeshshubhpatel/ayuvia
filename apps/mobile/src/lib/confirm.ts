import { Alert, Platform } from "react-native";

/** Yes/no question before a destructive action. Android dialog on the phone, browser dialog on the web preview. */
export function confirm(message: string, yes: string, no: string): Promise<boolean> {
  if (Platform.OS === "web") return Promise.resolve(globalThis.confirm?.(message) ?? false);
  return new Promise((resolve) =>
    Alert.alert("", message, [
      { text: no, style: "cancel", onPress: () => resolve(false) },
      { text: yes, style: "destructive", onPress: () => resolve(true) },
    ], { cancelable: true, onDismiss: () => resolve(false) }),
  );
}
