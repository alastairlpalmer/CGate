// The settings of the EquiTab iPhone app (Capacitor).
//
// `npx cap sync ios` reads this file and writes
// ios/App/App/capacitor.config.json (not in git). Run it again after each
// change here, and before each build.
//
// See ios-app/README.md and docs/TESTFLIGHT_PLAN.md, section 4.3.

// The address that the app opens.
// - Until go-live, our yard is on https://c-gate.app (the default).
// - At go-live (wave 5), change the default to https://app.c-gate.app,
//   and the host in ios/App/App/App.entitlements (email links).
// - A staging build, for internal testers only:
//       CGATE_APP_URL=https://<staging address> npx cap sync ios
const DEFAULT_ADDRESS = 'https://c-gate.app';

function appAddress() {
  const text = process.env.CGATE_APP_URL || DEFAULT_ADDRESS;
  const address = new URL(text);
  if (address.protocol !== 'https:') {
    throw new Error(`CGATE_APP_URL must start with https:// (it is ${text}).`);
  }
  if (address.pathname !== '/' || address.search || address.hash) {
    throw new Error(`CGATE_APP_URL must be an address with no path, for example https://c-gate.app (it is ${text}).`);
  }
  return address.origin;
}

module.exports = {
  appId: 'app.cgate.yard',
  appName: 'EquiTab',
  // The local pages: www/no-signal.html, and www/index.html, which
  // Capacitor needs but the app does not show.
  webDir: 'www',
  // The page colour, so the app is not white while a page loads.
  backgroundColor: '#F7F7F7',
  server: {
    // Start where the web app on the Home Screen starts
    // (horse_management/static/manifest.json, start_url).
    // Capacitor's documents describe server.url for development; see the
    // risk in docs/TESTFLIGHT_PLAN.md, section 4.3.
    url: `${appAddress()}/?source=app`,
    // No errorPath: Capacitor would show that page for every failure,
    // also when a load is only stopped. The app shows its own page for a
    // network error only (ios/App/App/WebViewGuard.swift).
  },
  ios: {
    // The page keeps its own space for the home bar
    // (env(safe-area-inset-bottom) in the CSS).
    contentInset: 'never',
  },
  plugins: {
    // Notifications through Apple (docs/TESTFLIGHT_PLAN.md, item N2;
    // static/js/native_push.js). A notification that comes while the app
    // is open shows as a banner too, as it does when the app is closed.
    PushNotifications: {
      presentationOptions: ['banner', 'list', 'sound'],
    },
  },
  // The user agent ("CgateApp/<version>"), the Google sign-in sheet and the
  // back swipe are set in Swift: ios/App/App/CgateBridgeViewController.swift.
};
