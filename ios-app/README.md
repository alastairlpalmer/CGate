# C-Gate for iPhone

This folder is the iPhone app. It is a thin native shell (Capacitor 9)
that opens the C-Gate web app. The pages come from the server, so a
change to the web app reaches the app at once. Only a change in this
folder needs a new build.

The plan and the reasons are in
[`docs/TESTFLIGHT_PLAN.md`](../docs/TESTFLIGHT_PLAN.md).

## What the app adds to the web app

| Part | What it does | File |
|---|---|---|
| The address | Opens `https://c-gate.app/?source=app`, where the web app on the Home Screen starts. | `capacitor.config.js` |
| `CgateApp/<version>` | Added to the user agent, so the web app knows that it runs in the app. It shows or hides parts of a page only. It is not a security check. | `ios/App/App/CgateBridgeViewController.swift` |
| Google sign-in sheet | Google does not allow its sign-in page in an app. The app opens it in the system sheet, then gives the result back to the page. | `ios/App/App/CgateAuthPlugin.swift` |
| "No signal" page | Shows when a page cannot load because there is no connection. A form that cannot go stays on the page, with a message. | `ios/App/App/WebViewGuard.swift`, `www/no-signal.html` |
| New-tab links | A new-tab link to a page of the web app (an invoice PDF, a document) opens in the app. A link to another site opens in Safari. | `ios/App/App/WebViewGuard.swift` |
| Back swipe | A swipe from the left edge goes back one page. | `ios/App/App/CgateBridgeViewController.swift` |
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
   **iPhone 17**). Press **⌘R**. The simulator starts and C-Gate opens.

## The first build for TestFlight

### One time: make the app in App Store Connect

1. On <https://developer.apple.com/account>, open **Certificates, IDs &
   Profiles → Identifiers**. Click **+**. Choose **App IDs**, then
   **App**.
   - Description: `C-Gate`
   - Bundle ID: **Explicit**, `app.cgate.yard`
   - Capabilities: none.
   - Click **Continue**, then **Register**.
2. On <https://appstoreconnect.apple.com>, open **Apps**. Click **+**, then
   **New App**.
   - Platforms: **iOS**
   - Name: `C-Gate`. If Apple says that the name is used, add a word
     (for example `C-Gate Yard`). The name under the icon on the phone
     stays "C-Gate".
   - Primary language: **English (U.K.)**
   - Bundle ID: `app.cgate.yard`
   - SKU: `cgate-ios`
   - User access: **Full Access**
3. In Xcode, open **Xcode → Settings → Accounts**. Add your Apple
   Account.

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
2. Open **Apps → C-Gate → TestFlight**. Under **Internal Testing**, click
   **+**, make a group named `Staff`, and add the people.
3. Each person installs **TestFlight** from the App Store, then opens the
   invitation email on the iPhone.

Then do the tests in section 7 of `docs/TESTFLIGHT_PLAN.md`.

A TestFlight build stops working after 90 days. Upload a new build at
least each 80 days.

## The address

`capacitor.config.js` holds the address that the app opens:

- **Now:** `https://c-gate.app`, where our yard is today.
- **At go-live (wave 5):** change `DEFAULT_ADDRESS` to
  `https://app.c-gate.app`, then make a new build.
- **A staging build, for internal testers only:** set the address for
  one sync, then build as above with a new build number.

  ```bash
  CGATE_APP_URL=https://<staging address> npx cap sync ios
  ```

  Before the next normal build, run `npx cap sync ios` again with no
  address. Otherwise the next build also opens staging.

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

## A check on each pull request

GitHub compiles the app for the simulator when this folder changes
(`.github/workflows/ios.yml`). That check finds a mistake in the Swift
code before a build on the Mac. It does not make a TestFlight build.
