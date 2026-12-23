import Constants from "expo-constants";
import { Platform } from "react-native";

/**
 * Where the API lives.
 * 1. EXPO_PUBLIC_API_URL, if set (use this for staging and production builds).
 * 2. In development, the computer running `expo start`: Expo Go loads the app from it, so the same
 *    address reaches the API on port 8000. The API must listen on 0.0.0.0, not only 127.0.0.1.
 * 3. The Android emulator's alias for the host computer, then localhost for the web preview.
 */
function resolveApiUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL;
  if (fromEnv) return fromEnv.replace(/\/$/, "");
  if (Platform.OS === "web") return "http://127.0.0.1:8000/api/v1";
  const host = Constants.expoConfig?.hostUri?.split(":")[0];
  if (host) return `http://${host}:8000/api/v1`;
  return "http://10.0.2.2:8000/api/v1";
}

export const API_URL = resolveApiUrl();
