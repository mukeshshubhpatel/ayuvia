import type { useRouter } from "expo-router";

/** After signing in, go back to the screen that asked for it (for example, a booking); otherwise home. */
export function leave(router: ReturnType<typeof useRouter>) {
  if (router.canGoBack()) router.back();
  else router.replace("/");
}
