# EquiTab for iPhone

This folder is the iPhone app. It is a thin native shell (Capacitor 9)
that opens the EquiTab web app. The pages come from the server, so a
change to the web app reaches the app at once. Only a change in this
folder needs a new build.

The plan and the reasons are in
[`docs/TESTFLIGHT_PLAN.md`](../docs/TESTFLIGHT_PLAN.md). The review
before the first build is in
[`docs/TESTFLIGHT_READINESS_REVIEW.md`](../docs/TESTFLIGHT_READINESS_REVIEW.md).

## What the app adds to the web app

| Part | What it does | File |
|---|---|---|
| The address | Opens `https://c-gate.app/?source=app`, where the web app on the Home Screen starts. | `capacitor.config.js` |
| `CgateApp/<version>` | Added to the user agent, so the web app knows that it runs in the app. It shows or hides parts of a page only. It is not a security check. | `ios/App/App/CgateBridgeViewController.swift` |
| Google sign-in sheet | Google does not allow its sign-in page in an app. The app opens it in the system sheet, then gives the result back to the page. | `ios/App/App/CgateAuthPlugin.swift` |
| "No signal" page | Shows when a page cannot load because there is no connection. A form that cannot go stays on the page, with a message. | `ios/App/App/WebViewGuard.swift`, `www/no-signal.html` |
| New-tab links | A new-tab link to a page of the web app (an invoice PDF, a document) opens in the app. A link to another site opens in Safari. | `ios/App/App/WebViewGuard.swift` |
| Back swipe | A swipe from the left edge goes back one page. | `ios/App/App/CgateBridgeViewController.swift` |
| Files | A file that the web app sends to be saved (a CSV, a ZIP, a PDF to download) opens the share sheet: Save to Files, Mail, AirDrop. The page stays where it was. | `ios/App/App/WebViewGuard.swift` |
| Start picture | The start picture stays until the first page has loaded (8 seconds at most), so there is no empty screen between. | `ios/App/App/App.swift` (`LaunchCover`), `ios/App/App/WebViewGuard.swift` |
| Long press | A long press on a link shows no Safari preview (Safari does not have the app's sign-in). | `ios/App/App/CgateBridgeViewController.swift` |
| Notifications | Notifications through Apple, in place of the web app's notifications (web push does not work in the app). The person turns them on in **Profile → Notifications**. A tap opens the page of the notification. | `@capacitor/push-notifications`, `ios/App/App/AppDelegate.swift`, `ios/App/App/App.entitlements`; the server: `horse_management/notifications/apns.py` |
| Email links | A link to EquiTab in an email (an invitation, a password reset, a task) opens the page in the app, not in Safari. Public pages, owners' pages and the Google and Xero sign-in pages stay in Safari. | `ios/App/App/App.entitlements`, `ios/App/App/CgateBridgeViewController.swift`; the server: `/.well-known/apple-app-site-association` (`horse_management/core/views/well_known.py`) |
| Saved passwords | On the sign-in page, iOS offers the passwords saved for `c-gate.app` (Passwords, iCloud Keychain). | `ios/App/App/App.entitlements` and the same file on the server |
| Permissions | The texts that iOS shows before the camera, the photos, the location and the microphone. | `ios/App/App/Info.plist` |
| Icon and start picture | The horseshoe icon of the web app. | `scripts/make_images.py` |

The app is for iPhone only (not iPad), in light mode only.

## What you need

1. A Mac with the newest **Xcode** from the Mac App Store (Xcode 26 or
   later). Open Xcode one time and let it install its parts.
2. **Node.js 24** or later, from <https://nodejs.org> (the "LTS"
   download).
3. The **Apple Developer** account of the company, with the Account
   Holder or Admin role.
4. This repository on the Mac: `git clone`, or **Code → Download ZIP** on
   GitHub.

## Try it in the simulator (no Apple account needed)

Do this first. It shows that the project opens and runs.

1. Open the Terminal app. Go to this folder:

   ```bash
   cd path/to/CGate/ios-app
   ```

2. Install the packages and copy the settings into the Xcode project:

   ```bash
   npm ci
   ```

   ```bash
   npx cap sync ios
   ```

3. Open the project in Xcode:

   ```bash
   open ios/App/App.xcodeproj
   ```

4. At the top of Xcode, choose an iPhone simulator (for example
   **iPhone 17**). Press **⌘R**. The simulator starts and EquiTab opens.

## The first build for TestFlight

### One time: make the app in App Store Connect

1. On <https://developer.apple.com/account>, open **Certificates, IDs &
   Profiles → Identifiers**. Click **+**. Choose **App IDs**, then
   **App**.
   - Description: `EquiTab`
   - Bundle ID: **Explicit**, `app.cgate.yard`
   - Capabilities: tick **Associated Domains**, **Push
     Notifications** and **Sign in with Apple** (choose **Enable as a
     primary App ID**). Nothing more.
   - Click **Continue**, then **Register**.
   - If you made the App ID before, without one of them: click the App
     ID, tick it, and click **Save**.
2. On <https://appstoreconnect.apple.com>, open **Apps**. Click **+**, then
   **New App**.
   - Platforms: **iOS**
   - Name: `EquiTab`. If Apple says that the name is used, add a word
     (for example `EquiTab Yard`). The name under the icon on the phone
     stays "EquiTab".
   - Primary language: **English (U.K.)**
   - Bundle ID: `app.cgate.yard`
   - SKU: `cgate-ios`
   - User access: **Full Access**
3. In Xcode, open **Xcode → Settings → Accounts**. Add your Apple
   Account.

### One time: Sign in with Apple

Apple asks for "Sign in with Apple" in an app that has "Sign in with
Google" (App Review Guideline 4.8). The steps for the key, the website's
Services ID and the Railway variables are in
[`docs/APPLE_SIGN_IN.md`](../docs/APPLE_SIGN_IN.md), part 3. Do them
before the first upload for review. Without the variables, the app shows
no Apple button, and Apple's reviewer can refuse the app.

### One time: the key for notifications

The server needs a key from Apple to send notifications to the app. Do
this yourself. The key is a secret: do not put it in GitHub, in an email
or in a chat (Claude included).

1. On <https://developer.apple.com/account>, open **Certificates, IDs &
   Profiles → Keys**. Click **+**.
   - Key name: `EquiTab notifications`
   - Tick **Apple Push Notifications service (APNs)**. If Apple asks for
     an environment, choose **Sandbox & Production**.
   - Click **Continue**, then **Register**.
2. Click **Download**. You get a file `AuthKey_<key ID>.p8`. Apple lets
   you download it **one time only**. Keep it in your password manager.
3. Write down two codes:
   - the **Key ID** (10 characters, on the page of the key),
   - your **Team ID** (10 characters, at the top right of the page, or
     in **Membership details**). It is not a secret.
4. In Railway, open the web service, then **Variables**. Add:
   - `APNS_KEY_ID`: the Key ID
   - `APPLE_TEAM_ID`: the Team ID (the email links use it too)
   - `APNS_PRIVATE_KEY`: open the `.p8` file in TextEdit, and copy all
     of its text, with the `BEGIN` and `END` lines.

   Add the same three to the **worker** service: the worker sends the
   notifications. Railway restarts both services.
5. For a staging server, the same key works. But put it there only if
   nobody else can read the staging variables (`docs/STAGING.md`,
   part 4): the key is a secret. On staging, notifications go only to
   the testers in `STAGING_EMAIL_ALLOWED`.

When the three are set, **Profile → Notifications** in the app shows
**Turn on notifications**. When one is missing, it shows the note
"Notifications to the phone do not work in this app yet", and the
person's choices for the phone are kept.

`APNS_SANDBOX`: leave it out. A build from TestFlight uses Apple's
normal service. Only a build that Xcode puts on a phone with **⌘R** uses
Apple's test service: for that, set `APNS_SANDBOX=True` on the server
that the build opens (staging), and take it away after the test.

### One time: email links

A link to EquiTab in an email opens the app, when the app is on the
phone. Apple asks the site which app may open its links: the server
answers with a file that names the app.

1. In Railway, the **web** service needs `APPLE_TEAM_ID` (the Team ID,
   step 3 above). If you did "The key for notifications", it is there.
   With no `APPLE_TEAM_ID`, email links open Safari, as before.
2. Open <https://c-gate.app/.well-known/apple-app-site-association> in a
   browser. You see a short text that starts with `{` and names
   `<Team ID>.app.cgate.yard`. If you see "Not Found", step 1 is not
   done, or Railway has not restarted.
3. In your email service (Resend or Postmark), check that **link
   tracking** (click tracking) is **off**. A tracked link goes to the
   email service first, and then it opens in Safari, not in the app.
4. Apple reads the file when the app is installed, and again from time
   to time. If the app was on the phone before step 1, delete the app
   and install it again from TestFlight. After a change in the file,
   Apple can take a day to see it.

To open one link in Safari: touch and hold the link. The menu has a
choice for Safari and a choice for EquiTab. iOS can remember the choice
for the site: to change it, touch and hold a link again.

### Each build

1. Get the newest code (`git pull`), then in this folder:

   ```bash
   npm ci
   ```

   ```bash
   npx cap sync ios
   ```

   ```bash
   open ios/App/App.xcodeproj
   ```

2. In Xcode, click **App** at the top of the list on the left. Click the
   **App** target, then **Signing & Capabilities**.
   - Turn on **Automatically manage signing**.
   - Team: the company.
   - **Associated Domains** (with `applinks:c-gate.app` and
     `webcredentials:c-gate.app`), **Push Notifications** and **Sign in
     with Apple** show under the signing part. If one does not, click
     **+ Capability** and choose it.

   Xcode remembers this on your Mac. It also changes one line in
   `project.pbxproj`. You can keep that change, or send Claude the Team
   ID to add it to the repository.
3. Open **General**. Under **Identity**, the **Version** is `1.0`. Set
   **Build** to a number that is one more than the last upload (the
   first upload is `1`). Apple refuses a build number that it has seen.
4. At the top of Xcode, choose **Any iOS Device (arm64)**.
5. Click **Product → Archive**. Wait. The Organizer window opens.
6. Click **Distribute App**. Choose **TestFlight & App Store**. Click
   **Distribute**. Wait for "Uploaded". (This build can go to our own
   staff now, and to another farm later.)
7. Apple sends an email when the build is ready (often 10 to 30
   minutes).

### Invite our own staff (internal testers)

1. In App Store Connect, open **Users and Access**. Add each person with
   the **Marketing** role. Of the roles that TestFlight accepts for
   internal testers, it gives the least access. They get an email: they
   must accept it.
2. Open **Apps → EquiTab → TestFlight**. Under **Internal Testing**, click
   **+**, make a group named `Staff`, and add the people.
3. Each person installs **TestFlight** from the App Store, then opens the
   invitation email on the iPhone.

Then do the tests in section 7 of `docs/TESTFLIGHT_PLAN.md`.

A TestFlight build stops working after 90 days. Upload a new build at
least each 80 days.

### External testers (another farm): Apple's review

Before external testers can install a build, Apple reviews it (Beta App
Review). The reviewer signs in to the live platform.

1. Do wave 3 first (`docs/MULTI_YARD_GO_LIVE.md`, part 5).
2. Make the reviewer login, and put it in App Store Connect
   (`docs/MULTI_YARD_GO_LIVE.md`, part 8).
3. Open **Apps → EquiTab → TestFlight**. Under **External Testing**,
   click **+**, make a group (for example the farm's name), and add the
   build. Apple reviews it, often in 1 to 2 days.
4. When Apple says yes: add the testers' emails, or turn on the public
   link of the group and send it to them.

## The address

`capacitor.config.js` holds the address that the app opens:

- **Now:** `https://c-gate.app`, where our yard is today.
- **At go-live (wave 5):** change `DEFAULT_ADDRESS` to
  `https://app.c-gate.app`, and `c-gate.app` to `app.c-gate.app` in
  `ios/App/App/App.entitlements` (a test checks that the two agree).
  Then make a new build.
- **A staging build, for internal testers only:** set the address for
  one sync, then build as above with a new build number.

  ```bash
  CGATE_APP_URL=https://<staging address> npx cap sync ios
  ```

  Before the next normal build, run `npx cap sync ios` again with no
  address. Otherwise the next build also opens staging.

  In a staging build, email links from staging open Safari, and email
  links from the live site open the app on its own page.

## Change the icon

The icon and the start picture come from the icons of the web app
(`horse_management/static/icons/`). After a change there, run this from
the top of the repository, with the Python of the Django app:

```bash
python ios-app/scripts/make_images.py
```

## When something goes wrong

| What you see | What to do |
|---|---|
| `npm ci` says that the Node version is too old | Install Node 24 from <https://nodejs.org>. |
| Xcode says that it cannot find the package `capacitor-ios` | Run `npm ci` and `npx cap sync ios` again, then in Xcode click **File → Packages → Reset Package Caches**. |
| The app stops at once with "could not load index.html" | Run `npx cap sync ios`, then build again. |
| "No account for team" or a signing error | Step 2 of "Each build": choose the team again. |
| The upload says that the build number is used | Set a higher **Build** number (step 3). |
| Xcode says that the profile does not include the Push Notifications capability, or the `aps-environment` entitlement | Tick **Push Notifications** on the App ID (see "Make the app in App Store Connect", step 1). In Xcode, turn **Automatically manage signing** off and on again. |
| Xcode says that the profile does not include the Sign in with Apple capability, or the `com.apple.developer.applesignin` entitlement | Tick **Sign in with Apple** on the App ID (see "Make the app in App Store Connect", step 1). In Xcode, turn **Automatically manage signing** off and on again. |
| Xcode says that the profile does not include the Associated Domains capability | Tick **Associated Domains** on the App ID (see "Make the app in App Store Connect", step 1). In Xcode, turn **Automatically manage signing** off and on again. |
| A link in an email opens Safari, not the app | Do the steps of "Email links". Then: was the link tracked by the email service (its address does not start with `https://c-gate.app/`)? Did you choose Safari for the site before (touch and hold a link to change it)? A public page (for example Pricing), an owner's page and the Google and Xero sign-in pages always open Safari. |
| The app does not show **Turn on notifications** | `APNS_KEY_ID`, `APNS_PRIVATE_KEY` or `APPLE_TEAM_ID` is not on the web service in Railway, or Railway has not restarted. |
| **Send a test** says "The test did not go" | Look at the log of the web service in Railway (the test goes from there; the other notifications go from the worker). "BadDeviceToken": `APNS_SANDBOX` is wrong for this build (see "The key for notifications"). "InvalidProviderToken": the Key ID, the Team ID or the key text is wrong. |

## A check on each pull request

GitHub compiles the app for the simulator when this folder changes
(`.github/workflows/ios.yml`). That check finds a mistake in the Swift
code before a build on the Mac. It does not make a TestFlight build.
