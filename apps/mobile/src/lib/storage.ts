import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

// On a phone, values go into the Android Keystore through SecureStore (encrypted at rest).
// SecureStore does not exist on the web preview, which falls back to localStorage.
const web = Platform.OS === "web";

export async function readItem(key: string): Promise<string | null> {
  if (web) return globalThis.localStorage?.getItem(key) ?? null;
  return SecureStore.getItemAsync(key);
}

export async function writeItem(key: string, value: string | null): Promise<void> {
  if (web) {
    if (value === null) globalThis.localStorage?.removeItem(key);
    else globalThis.localStorage?.setItem(key, value);
    return;
  }
  if (value === null) await SecureStore.deleteItemAsync(key);
  else await SecureStore.setItemAsync(key, value);
}
