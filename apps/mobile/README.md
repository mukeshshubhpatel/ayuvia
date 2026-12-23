# AYUVIA Android app

React Native app built with Expo (SDK 58) and Expo Router. It uses the same API (`/api/v1`) as the website, and patients can do the same things in it:

| Tab or screen | What it does |
| --- | --- |
| Home | Emergency bar, doctor search, health tools, specialties |
| Doctors | Search by name, city, specialty, in person or online; doctor profile with booking |
| Symptoms | The symptom checker, in English, Hindi or Hinglish, with follow-up questions and call buttons |
| Bookings | Upcoming and past appointments; cancel a request |
| More | Sign in or out, language, hospitals, condition library, medicines, interaction checker, emergency numbers |
| Profile | Personal details, SMS consent switches, request account deletion (Google Play requires deletion inside the app) |

Sign-in, registration with OTP and password reset work as on the website. The token is kept in the Android Keystore through `expo-secure-store`, not in plain storage.

## Shared code

The app does not copy the website's text or types. It imports three plain TypeScript files from `apps/web/src/lib` through the `@shared/*` path:

- `messages.ts`: all English and Hindi text (`app.*` keys are app-only)
- `types.ts`: API response types
- `format.ts`: dates, times and rupees in Indian time

`metro.config.js` lets the bundler read that folder. Keep these files free of React and browser code, or the app will break.

## Run it on your phone

You need an Android phone on the same Wi-Fi as this computer, with **Expo Go** installed from the Play Store.

1. Close the API window if it is running (it only listens on this computer).
2. Run `start-mobile.bat` from the project folder. It starts PostgreSQL, the API on your network, and the app's dev server.
3. Allow Python through Windows Firewall if asked. On a managed PC, IT may need to allow inbound connections on ports 8000 and 8081.
4. Open Expo Go and scan the QR code in the "AYUVIA App" window.

The app finds the API on the same computer that serves it (see `src/lib/config.ts`). To use another server, set `EXPO_PUBLIC_API_URL`, for example `https://api.example.in/api/v1`.

Demo patient: `9000000002` / `Patient@123`.

You can also run `npm run web` to try it in a browser. The API then has to allow `http://localhost:8081` in `AC_CORS_ORIGINS`.

## Checks

```
npm run typecheck
npx eslint src
npm run export:android     # full Android bundle, no Android SDK needed
```

## An installable APK

This PC has no Android SDK, so APKs are built in Expo's cloud (`npx eas-cli@latest build -p android --profile preview`). That needs a free Expo account and an `eas.json` file. Before a Play Store release you also need:

- a production API address over HTTPS (`EXPO_PUBLIC_API_URL`)
- a real app icon and splash screen (the template's are still in `assets/`)
- the Play Store data safety form, privacy policy link and account deletion URL
- testing on a few real phones, including a low-end one and one with Hindi as the system language

Not in the app yet: provider and admin screens (doctors and staff use the website), push notifications, health articles, and offline use.
