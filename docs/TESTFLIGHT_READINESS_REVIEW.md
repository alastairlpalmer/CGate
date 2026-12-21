# iPhone app: review before TestFlight

Date: 20 December 2026. Status: built (this pull request).

Scope: a full review of the iPhone app before the first TestFlight build.
The app is two parts:

1. the native shell in `ios-app/` (Capacitor 9), which needs a new build
   for each change, and
2. the web pages that the shell shows, which change at once on deploy.

The review looked for three things: parts that are slow, parts that are
not ready for TestFlight, and parts of the look and feel (UX/UI) that
need work. [`TESTFLIGHT_PLAN.md`](TESTFLIGHT_PLAN.md) is the plan for
the app itself. This file does not repeat it.

## 1. How the review was done

- Read every file in `ios-app/`, and the parts of Capacitor 9.2 that the
  shell depends on (`WebViewDelegationHandler.swift`).
- Ran the web app with the phone seeds (75 horses, `tools/qa/README.md`,
  "The phone review") and opened each main page as the app does: an
  iPhone 15 screen with `CgateApp/1.0` in the user agent.
- Ran `tools/qa/phone_review.js`: every behaviour check passed (a tap
  under 15 KB, no signal, a failed save, Back, sign-out).
- Measured each page with Django's test client: the time on the server,
  the number of queries, and the size of a full page and of a tap.

## 2. What is good

- **Speed.** On the seed data, every main page takes 10 to 40 ms on the
  server, with 8 to 23 queries. A tap (a boosted request) is 3 to 12 KB
  after compression. The CSS (48 KB) and the scripts (107 KB) are
  compressed and kept for a year (`WHITENOISE_MAX_AGE`), so only the
  first start downloads them.
- **Layout.** No page is wider than the screen. The text boxes are 16 px
  (no zoom on a tap) and the main controls are 44 px.
- **The shell.** Sign in with Google and Apple, notifications, email
  links, "No signal" and new-tab links are built and documented.

## 3. What was found

| # | Part | What is wrong | Kind | Fix |
|---|---|---|---|---|
| R1 | Files: CSV, ZIP and other downloads | Capacitor does not handle a download. A link that sends a file (`Content-Disposition: attachment`) shows the CSV as raw text in the app, or does nothing for a ZIP. There is no browser Back button to come back from the text. This is test 10 of `TESTFLIGHT_PLAN.md`, item N5. | Not ready | **Built.** The shell saves the file and opens the share sheet (Save to Files, Mail, AirDrop). A PDF that the page shows in place still opens in the app. |
| R2 | The start of the app | The start picture closes as soon as the app's window shows. The page then needs one or two seconds on 4G, and the person sees an empty grey screen. It looks as if the app is broken. | Slow (to the eye) | **Built.** The start picture stays until the first page has loaded, or the "No signal" page shows, for 8 seconds at most. |
| R3 | Permission texts (`Info.plist`) | The four texts that iOS shows before the camera, the photos, the location and the microphone still say "C-Gate". The rebrand (#633) missed them. Apple's reviewer reads them. | Not ready | **Built.** They say "EquiTab". |
| R4 | Required device (`Info.plist`) | `UIRequiredDeviceCapabilities` is `armv7`, from the old Capacitor template. The app needs iOS 16, so every phone is `arm64`. A requirement cannot be made stricter after the first App Store release. | Not ready | **Built.** `arm64`. |
| R5 | A long press on a link | iOS shows a preview of the page, with "Open in Safari". Safari does not have the app's sign-in, so the person sees the sign-in page there. A long press on a tab of the tab bar also selects its text. | UX | **Built.** No link preview in the app. The tab bar, the More sheet and the top bar do not select text or show the link menu. |
| R6 | Help, in the app | "Install EquiTab on your phone" and "Notifications" tell the person to add EquiTab to the Home Screen. In the app this is wrong, and a tester follows it. | UX | **Built.** In the app, these two articles say that the person already has the app, and how to turn on notifications in it. |
| R7 | The launch screen | Its background is white (`systemBackgroundColor`). The start picture is Paper (#F7F7F7). | UX | **Built.** Paper. |
| R8 | Dashboard, a week with nothing due | "Nothing is due today." and then "Nothing is due in the next 7 days." Two lines say one thing. | UX | **Built.** One line: "Nothing is due today or in the next 7 days." |
| R9 | The guide (`ios-app/README.md`) | It says to make the app in App Store Connect with the name "C-Gate". The app is EquiTab now. | Not ready | **Built.** EquiTab. |

## 4. Looked at, and not changed

| Part | Why not |
|---|---|
| Pull to refresh | The page turns off the bounce on purpose (`body { overscroll-behavior-y: none; }`), and the app already loads the page again after 5 minutes in the background (`connection.js`). A pull-to-refresh needs the bounce back, and it can start by mistake under a sheet or the map. Try it on a real phone first. |
| The 29 KB of script in each full page (`base.html`) | Moving it into `app.bundle.js` saves about 8 KB (compressed) on each start of the app only. The script runs for signed-in pages only, so the move needs care. Small gain, some risk. |
| A privacy manifest for the app (`PrivacyInfo.xcprivacy`) | Capacitor has its own. The app's Swift code and the push plugin use none of the APIs for which Apple asks a reason. App Store Connect still asks the "App Privacy" questions (section 6). |
| Turning the phone on its side | The app turns, as the web app does. Some lists are easier to read wide. |
| Pinch to zoom | Capacitor turns it off. The text boxes are 16 px, so iOS does not zoom on a tap. |

## 5. Tests

- Python: `core/tests/test_native_app.py` (the help articles in the app,
  the `Info.plist` texts and the device), `core/tests/test_phone_layout.py`
  (the dashboard line).
- Swift: the GitHub check compiles the shell for the simulator
  (`.github/workflows/ios.yml`).
- On a real iPhone, add these to section 7 of `TESTFLIGHT_PLAN.md`
  (done in this pull request):
  - Start the app. Does the start picture stay until the page shows,
    with no grey screen between?
  - Open Owners and tap **Export all owners (CSV)**. Does the share sheet
    open with the file? Save it to Files.
  - Touch and hold a link. Is there no preview with "Open in Safari"?

## 6. For the owner (not code)

- **App Privacy** in App Store Connect: answer the questions before the
  first external test. The data to name: the account (name, email
  address, phone number), photos (records), the location (the map and
  "Near you": check whether it goes to the server), usage data (PostHog)
  and the device token for notifications. Claude can check each item in
  the code with you before you answer.
- The other steps are in `ios-app/README.md`.
