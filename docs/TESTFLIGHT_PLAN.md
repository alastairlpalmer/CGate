# iPhone app on TestFlight: review and plan

Date: 10 December 2026. Status: proposal.

**Changed on 10 December 2026.** The owner chose to build multi-tenancy
now, with the onboarding parts (import tool, setup checklist, sample
data, support login) in scope from the start, and Sign in with Google in
the app from the first build for other farms. The new order of work is
in [`MULTI_TENANCY_PLAN.md`](MULTI_TENANCY_PLAN.md), section 7. The
sections below are updated to match.

**Changed on 14 December 2026.** The owner decided (section 9):

| Decision | Answer |
|---|---|
| App name | **C-Gate** (now **EquiTab**: see [`ios-app/README.md`](../ios-app/README.md)) |
| Bundle ID | **`app.cgate.yard`**. It is also the app's own address scheme (`app.cgate.yard://`). |
| Address of the platform | **`app.c-gate.app`** |
| Testers | Our own staff first (internal testers) |

Step B of the work (the server and page part of the Google sign-in sheet,
N1) is built: see "The Google sign-in sheet: what is built" in section
4.2. Step C, the shell in `ios-app/`, is written: see "The shell: what is
built" in section 4.3, and the build guide in
[`ios-app/README.md`](../ios-app/README.md). Step A, the web app's part
(N2, N3, N4, N9), is built: see the table in section 4.2. Native push
through Apple (N2) is built too: see "Notifications: what is built" in
section 4.3. Email links that open the app (N10) are built (15 December
2026): see "Email links: what is built" in section 4.3. The Apple account
(step 0), the APNs key and the first build on a Mac are next for the
owner.

Scope: put the main Cgate app on iPhones through TestFlight, for our own
yard and for the next farm. It also answers the question: do we set up
the "organisation" now or later?

This plan follows [`MOBILE_APP_PLAN.md`](MOBILE_APP_PLAN.md). That plan
did phases 1 to 5 (the phone layout, the installed web app and web push).
This plan is its phase 6, "App stores", for the iPhone only. Android is
not in scope.

Times are estimates for one person working with AI agents. Apple's rules
change often: read them again before each step (section 11 has the
links).

## 1. Summary

1. **TestFlight needs a native app.** Cgate is a web app. The job is to
   put the web app in a thin native shell, build it on a Mac, upload it
   to App Store Connect and invite testers. No page of the app is
   written again.
2. **"£80 and 1 day" is true for the first build only.** The Apple
   Developer Program costs USD 99 a year (about £80). With a Mac, a
   first build that opens our own yard, for our own staff, takes 1 to 2
   days. A build that the staff of another farm can use takes about 2 to
   3 weeks, because of the items in section 4.2 and section 2.4.
3. **Organisation, now or later?** There are two different
   "organisations". Both start now:
   - **Apple account: now.** Enrol as an organisation (the company),
     not as an individual. This is the longest wait in the plan.
   - **Cgate organisation (multi-tenancy): now** (changed on 10
     December 2026). One platform for every yard, with the import tool
     and the other onboarding parts in scope from the start
     (`MULTI_TENANCY_PLAN.md`, section 7).
4. **Staging first.** Make a staging environment with made-up data.
   Staging is the largest gap in
   [`LAUNCH_READINESS_PLAN.md`](LAUNCH_READINESS_PLAN.md), and the move
   of live data is rehearsed there. The code is built (15 December
   2026); the steps are in [`STAGING.md`](STAGING.md). **Correction:**
   Apple's reviewer signs in on the live platform, not on staging
   (section 3.2).
5. **One address for the app.** With one platform, the app opens one
   address, and the sign-in finds the person's yard. A person who works
   at two yards picks one. There is no yard code.
6. **Do not make the farm wait for Apple.** The installed web app works
   on an iPhone today ("Add to Home Screen"). The farm can start with it
   on day 1 and move to the TestFlight app when it is ready.

## 2. The "organisation" question

### 2.1 Two different organisations

| Name | What it is | When |
|---|---|---|
| Apple organisation | The type of Apple Developer account. It sets the seller name that people see in TestFlight and the App Store. | **Now.** It can take 1 to 3 weeks. |
| Cgate `Organisation` | The yard key on each row in [`MULTI_TENANCY_PLAN.md`](MULTI_TENANCY_PLAN.md). One database for many yards. | **Now** (changed on 10 December 2026). |

### 2.2 The Apple account

| Type | Seller name shown | What Apple needs | Time to enrol |
|---|---|---|---|
| Individual | Your own name | Your Apple Account with two-factor sign-in, and identity checks | Often 1 day. This is probably what your contact did. |
| **Organisation (recommended)** | The company's legal name | A legal entity (for example a limited company), a free D-U-N-S number, a website on the company's domain, and the authority to sign for the company | Days to weeks. A new D-U-N-S number takes some days, then Apple needs up to 2 more working days to receive it. Some enrolments wait 2 weeks or more for checks. |

Why organisation:

- Yards buy from a business. The seller name in the App Store must be
  the business, not a person.
- Later, a developer joins. An organisation account can add other
  developers to the team, with roles. An individual account cannot. (It
  can still add App Store Connect users, for example internal testers.)
- A move from individual to organisation later is possible, but it is a
  request to Apple and it takes time.

Do this today (30 minutes):

1. Look up the company in Apple's D-U-N-S tool (link in section 11). Use
   the **registered legal name**. Apple does not accept a trading name.
2. If there is no number, ask for one in the same tool. It is free.
3. Make sure the company website and a company email address work.
   Apple can call or email to check.
4. Enrol at developer.apple.com/programs/enroll. Pay the fee.

If there is no company yet, enrol as an individual now so that the work
can start, and ask Apple to move the account when the company exists.

### 2.3 The Cgate organisation: multi-tenancy now

The first version of this plan said: a separate install for each new
yard now, multi-tenancy later, as the board decided
(`market/board-review/BOARD.md`, section 2). On 10 December 2026 the
owner chose to build multi-tenancy now. The reasons:

1. **The work grows each week.** On 18 November the code had 69 models,
   890 queries outside the tests, 30 unique rules and 20 background
   tasks. On 10 December it had 111, 1,534, 55 and 26. Each model and
   query must learn about the yard, so each week of delay adds work.
2. **Each separate install is a merge job later.** The board plan
   allowed up to 10.
3. **One platform is easier to run:** one deploy, one backup, one restore
   test, one set of secrets, one monitor.
4. **The iPhone app is simpler:** one address, no yard code (section
   2.4).

The conditions, the risks and the order of work are in
`MULTI_TENANCY_PLAN.md`, section 7.

**Staging comes first, with made-up data.** Use the steps in
[`STAGING.md`](STAGING.md). Staging is where the move of our live data
is rehearsed and where a change is tested first. Apple's reviewer does
not sign in there: the reviewed build opens the live address
(`STAGING.md`, part 7).

**The next farm.** If it can wait until the platform is live (about
March 2027), it joins the platform directly, through the import tool.
If it wants to start before then, it gets a temporary install of its
own (1 to 2 days, about £40 to £70 a month), and moves onto the platform
at go-live with the "move one yard" tool.

### 2.4 One app for every yard

With one platform, the app opens one address. The sign-in finds the
person's yard. A person who works at more than one yard picks the yard
after the sign-in, and can change it from the menu
(`MULTI_TENANCY_PLAN.md`, section 2.2, part 3). There is no yard code
and no list of addresses in the app.

| Option | Verdict |
|---|---|
| One build for each yard | **No.** Apple's spam rule (guideline 4.3) refuses many copies of the same app from one account. |
| A yard code on the first start | Not needed with one platform. Keep it in mind only if a large customer asks for its own database later (`MULTI_TENANCY_PLAN.md`, section 5.10). |
| **One address, the sign-in finds the yard** | **Use this.** |

For staging and for a temporary install before go-live, a separate
internal test build opens another address. The address is chosen when
the build is made (`CGATE_APP_URL`, `ios-app/README.md`), so no build has
a setting that changes it. The build for other farms opens only the
platform address.

### 2.5 The address

This is decision 3 of `MULTI_TENANCY_PLAN.md`, and it is now urgent.

- **Recommended:** one address for the platform, for example
  `app.c-gate.app`. The marketing site stays on `c-gate.app`. Owners
  get their own address later (`my.c-gate.app`, roadmap item 2.4).
- Our own yard is on `c-gate.app` today, with the marketing site. It
  moves to the platform address at go-live (wave 5). These are tied to
  the address, so they change then: installed web apps and their push
  subscriptions, the Xero and Google redirect addresses, saved sign-ins
  and bookmarks. Staff sign in again one time.
- The iPhone app opens `c-gate.app` until go-live. At go-live, change
  `DEFAULT_ADDRESS` in `ios-app/capacitor.config.js` to
  `https://app.c-gate.app` and upload a new build.

## 3. TestFlight

### 3.1 The rules

| Item | Internal testers | External testers |
|---|---|---|
| How many | Up to 100 | Up to 10,000 |
| Who | People on our App Store Connect team, with a role | Anyone, by email or by a public link |
| Review by Apple | None | **Beta App Review** for the first build of each version |
| Use for | Us and our own staff | The staff of another farm |

- A build stops working after **90 days**. Upload a new build at least
  each 80 days.
- The pages come from the server, so a change to Cgate reaches the app
  at once, with no new build. Only a change to the shell needs a new
  build.
- In late 2026 some developers reported Beta App Review failures and
  invitations that did not arrive, mostly on new accounts. Apple has not
  confirmed this. Leave some days spare before a date that matters.

### 3.2 What we need

| Item | Detail | Cost |
|---|---|---|
| Apple Developer Program | Organisation account (section 2.2) | USD 99 a year, about £80 |
| A Mac | Xcode 26 or later. Apple refuses uploads built with older Xcode since 28 April 2026. | We own one, or borrow one for the first set-up |
| No Mac? | A cloud Mac build service: Xcode Cloud (Apple), GitHub Actions macOS runners or Codemagic. The first set-up is much easier on a real Mac. | Free tiers exist; check the current prices |
| A real iPhone | For the tests in section 7 | — |
| App name | Must be free in the App Store. Choose one name first (decision D8 in `MOBILE_APP_PLAN.md`: the code says "Yardway" 420 times, "Cgate" 404 times and "C-gate" 12 times). | — |
| Bundle ID | For example `app.cgate.yard`. **It cannot change after the first upload.** | — |
| Privacy policy address | App Store Connect asks for one for external testing. `templates/core/privacy.html` is written for one yard as the data controller. The app needs a page from Cgate, the publisher. | Text from the solicitor |
| Support email and feedback email | Shown to testers | — |
| Demo login for the reviewer | On the **live platform**, in the Sample Yard (made-up data), after wave 3. Not on staging: the reviewer uses the same build as the testers, and it opens the live address (`STAGING.md`, part 7). Its role is **not** Administrator: Administrators must use a two-step code (`MFA_REQUIRED_FOR_ADMINS`), and the reviewer cannot. Built: `setup_review_login` (`MULTI_YARD_GO_LIVE.md`, part 8). | — |
| Export compliance | The app uses HTTPS only. Set `ITSAppUsesNonExemptEncryption` to `NO`, so that each upload does not ask. | — |

### 3.3 Why "£80 and 1 day" is not the full answer for Cgate

The 1-day route is: one Apple account, one Mac, a shell with one fixed
address, internal testers only. We can do that for our own yard. The
other work is for three reasons:

1. A second farm's staff are external testers, so Apple reviews the
   build, and the reviewer needs a demo login (on the live platform,
   after wave 3).
2. The app must serve more than one yard (multi-tenancy,
   `MULTI_TENANCY_PLAN.md`, section 7).
3. Some parts of Cgate work in Safari and do not work inside an app
   (section 4.2).

## 4. Code review

### 4.1 Ready now

Phases 1 to 5 of `MOBILE_APP_PLAN.md` did most of the work that a store
app needs:

- The phone layout: tab bar, bottom sheets, one top bar, short rows,
  16 px inputs, 44 px controls.
- The edges of the screen: `viewport-fit=cover` in `templates/base.html`.
- A failed tap or save shows a message and keeps the form
  (`static/js/connection.js`, `static/js/popup.js`).
- Short pages for a tap (`slim_page`), photos made smaller before upload,
  an app version check after a deploy (`AppVersionMiddleware`).
- Icons, start images for each iPhone size, three screenshots
  (`static/manifest.json`, `core/start_images.py`).
- Usage events from phones (`app_display`), with no names in them.

### 4.2 What a native shell changes

The shell shows the pages in Apple's `WKWebView`, not in Safari. These
parts of Cgate act differently there. "For TestFlight" is the least work
to make the first build correct. "For the App Store" is the full fix.

| # | Part | What happens in the shell | For TestFlight | For the App Store |
|---|---|---|---|---|
| N1 | **Sign in with Google** (`core/google_oidc.py`) | Google blocks its sign-in page inside an embedded web view (error 403 `disallowed_useragent`, since 2021). | **Built now, not later** (changed on 10 December 2026): Google opens in the system sign-in sheet (`ASWebAuthenticationSession`) and comes back to the app with a one-time code. 2 to 3 days. The server part needs no Mac. Until it is in a build, the app hides the Google button, and **a person who signs in with Google only has no password and cannot get in** (see the note under the table). | The same. Also guideline 4.8 (section 5). |
| N2 | **Notifications to the phone** (`notifications/push.py`, `static/js/push.js`) | Web push works only for a web app on the Home Screen. In the shell, `push.js` says "add the app to the Home Screen", which is wrong. | **Built (native push, 14 December 2026):** the app gets notifications through Apple (APNs), with the same topics and choices as web push. See "Notifications: what is built" in section 4.3. Until the APNs key is set on the server, the app shows step A's text: phone notifications do not work in the app yet, and a save keeps the person's Phone choices for their other devices (`keep_push`, `notifications/centre.py`). | The same. |
| N3 | **Service worker** (`static/js/app_worker.js`) | `WKWebView` runs a service worker only for "app-bound domains", and that setting can stop the shell's plugins. | **Built:** the app gets no worker address (`core/context_processors.py`), and the shell shows its own "No signal" screen (step C). | The same. |
| N4 | **"Installed app" checks** (`app_install.js`, `connection.js`, `push.js`) | They test `display-mode: standalone`, which is false in the shell. So the "Use Cgate as an app" card shows inside the app, the refresh after 5 minutes in the background (A4) does not run, and usage events say `browser`. | **Built (step A):** the shell adds `CgateApp/<version>` to its user agent. The server reads it (`core/native_app.py`, the template value `native_app`): no install card in the app. The usage events say `app_display: native` (`templates/includes/posthog.html`). The refresh after 5 minutes in the background already runs on every phone. It only changes what shows. It is not a security check. | The same, plus `app_display: native` in the usage events. |
| N5 | **Files** (`core/downloads.py`: PDF, CSV, ZIP; `static/js/share_file.js`) | `WKWebView` does not handle a download as Safari does. The share sheet for a PDF may not open. | Test on a phone (section 7). The yard staff seldom download files; the office uses a computer. | If it fails: the shell's share and file plugins. 1 to 2 days. |
| N6 | **Links out**: 31 `target="_blank"` links and 26 `tel:` and `mailto:` links in `templates/` | **Call** and **Email** on an owner must open the phone and the mail app. A link to another site must open in Safari and not trap the person in the app. | **Built in the shell** (`WebViewGuard.swift`): `tel:`, `mailto:` and links to other sites open the phone, the mail app or Safari. A new-tab link to a page of the web app (invoice PDF, document, certificate, photo) opens in the app, because Safari does not have the app's sign-in. One case is not covered: a form that opens a new tab (`formtarget="_blank"`, "Save and open PDF" on a racing door tag) goes to Safari. Test each kind (section 7). | The same. |
| N7 | **Permissions** | iOS needs one line of text for each: camera (photos), photo library, location (maps, "Near you") and microphone (C-vet voice notes). With no text, the app stops when the feature is used. | Write the 4 lines in the shell. | The same. |
| N8 | **How long a sign-in lasts** (`SESSION_COOKIE_AGE` 7 days, `SESSION_ABSOLUTE_AGE` 30 days) | The same as now, but it feels worse in an app. The app keeps its own sign-in, apart from Safari's, so each person signs in one more time. | No change. | Decision D1 of `MOBILE_APP_PLAN.md`: longer for a phone, then Face ID or passkeys. |
| N9 | **Xero connection and other set-up** | Xero's sign-in inside the app may not work. | **Built (step A):** in the app, Settings says "Connect on a computer" in place of **Connect**, and the connect address sends the person back with the same words. | The same. |
| N10 | **Links in emails** (invitations, invoices) | They open in Safari, not in the app. | **Built (15 December 2026):** universal links. A link to the web app in an email opens the page in the app, when the app is on the phone. See "Email links: what is built" in section 4.3. | The same. |

Note on N1, people with no password. A person who was invited to sign
in with Google, and never chose a password, has no password. That person
cannot help themselves today:

- **Forgot password** sends no email. Django's `PasswordResetForm`
  skips an account with no password, and the page says nothing
  (`core/views/account.py`, `RateLimitedPasswordResetView`).
- **Account Security** has no "Set a password" for that person
  (`templates/account/security.html`, `core/views/profile.py`).
- Only an Administrator can help: **Resend invitation** (the person
  chooses a password) or a password set on Settings → Users.

Before the first build: look at Settings → Users for people with Google
and no password, and give each one a password. A small change (half a
day) lets a signed-in person set a password on Account Security, after
the re-check of `core/reauth.py`.

How the system sign-in sheet works (built before the first build for
other farms):

1. The person taps **Sign in with Google** in the app.
2. iOS asks one time: "C-Gate wants to use c-gate.app to sign in" (the
   address that the sheet opens first). **Continue** or **Cancel**.
3. A sheet slides up over the app with Google's page. It is Safari, so
   a person who is signed in to Google in Safari taps their account.
4. The sheet closes by itself. The app is signed in.

The sheet does not share cookies with the app. So the server finishes
the Google steps in the sheet (`core/views/google.py`, as now), then
gives the sheet a one-time code that expires after about 1 minute. The
sheet gives the code to the app, and the app gives it to the server,
which signs the app in. At the start the app makes a secret and sends
only its hash, and the code works only with that secret, so a copied
code is of no use. The Google redirect address does not change.

#### The Google sign-in sheet: what is built (14 December 2026)

The server and the page part, with tests. No Mac was needed.

| Part | Where |
|---|---|
| `GET /accounts/google/app/start/?challenge=<S256 hash>`: the sheet opens this. It keeps the challenge in the sheet's session and goes to Google. | `core/views/google.py`, `google_app_start` |
| The callback: for an app attempt it does not sign the sheet in. It sends the sheet to `app.cgate.yard://google-sign-in?code=...`, or `?error=cancelled`, `refused`, `busy` or `failed`. | `google_callback`, `_finish_login` |
| `POST /accounts/google/app/finish/` (code, verifier, error, next, CSRF token): signs the app's web view in, or shows the message. | `google_app_finish` |
| The code: signed with `SECRET_KEY`, good for 2 minutes, for one sign-in (it holds the last sign-in time), and only with the verifier. No table. | `_app_code`, `_user_of_app_code` |
| The page: in the app, the Google button calls the plugin, then posts the answer. A Google button that cannot work in the app is hidden: invite, connect, and every button in a build with no plugin. | `static/js/google_app.js` |
| Tests | `core/tests/test_google_app_sign_in.py`, `static/js/tests/google_app.test.js` |

**What the shell must give (step C).** A Capacitor plugin named
`CgateAuth`, with one method:

```
CgateAuth.signIn({ url, callbackScheme }) -> Promise<{ url }>
```

- It opens `url` in an `ASWebAuthenticationSession` with
  `callbackScheme` (`app.cgate.yard`), not ephemeral (so a person who is
  signed in to Google in Safari taps their account).
- It resolves with `{ url }`: the full `app.cgate.yard://google-sign-in?...`
  address that closed the sheet.
- It rejects with the code `cancelled` when the person closes the sheet.
  Any other failure rejects with another code.
- The app does not register `app.cgate.yard` as a URL scheme: the sheet
  catches the address itself, and no other app can open it. (Changed in
  step C.)

**Google Cloud console.** No change for the app: the sheet uses the web
redirect address. When the platform moves to `app.c-gate.app`, add
`https://app.c-gate.app/accounts/google/callback/` to the authorised
redirect URIs.

### 4.3 The shell

- **Tool: Capacitor**, the open-source native shell from Ionic. It has
  plugins for push, share, files, the system browser and Face ID. The
  other choice is a small Swift app with a `WKWebView`: full control,
  but every part is our own code.
- **Risk:** Capacitor's own documents describe its `server.url`
  setting (load a remote site) for live reload in development. Many
  apps use it for production, but it is not the main use. Test it in
  the first build. If it causes problems, a small local start page can
  open the remote address instead.
- **Place:** a new folder `ios-app/` at the top of the repository, apart
  from `horse_management/`, so that the Railway builds do not see it.
- **Contents:** the "No signal" screen, the user agent
  `CgateApp/<version>`, the 4 permission texts, the Google sign-in sheet
  (N1), the list of addresses the app may open (the platform address,
  and staging in internal builds only), and the links out (N6).
- **What can be written here and what needs a Mac:** the shell code and
  every change to the web app can be written and tested in this
  repository. The build, the signing and the upload need Xcode on a Mac.

#### The shell: what is built (14 December 2026)

Capacitor 9.2, in `ios-app/`. The build guide is
[`ios-app/README.md`](../ios-app/README.md).

| Part | Where |
|---|---|
| The address: `https://c-gate.app/?source=app` until go-live, the same start as the web app on the Home Screen. A staging build sets `CGATE_APP_URL` when it is made. | `capacitor.config.js` |
| `CgateApp/<version>` at the end of the user agent (N4). The version is the app's version in Xcode. | `ios/App/App/CgateBridgeViewController.swift` |
| The `CgateAuth` plugin: the Google sign-in sheet (N1), with the contract in section 4.2. It opens only an `https` address on the app's own host, and only with the app's own scheme. | `ios/App/App/CgateAuthPlugin.swift` |
| "No signal" (N3): a page that cannot load for lack of a connection shows the app's own page, which opens the page again when the signal comes back. A form that cannot go stays on the page, with a message. Other failures (a stopped load) show nothing. Capacitor's `errorPath` is not used: it shows its page for every failure. | `ios/App/App/WebViewGuard.swift`, `www/no-signal.html` |
| New-tab links (N6), see the table in section 4.2. | `ios/App/App/WebViewGuard.swift` |
| The back swipe (test 11). | `CgateBridgeViewController.swift` |
| The 4 permission texts (N7), `ITSAppUsesNonExemptEncryption` = NO, iPhone only, light mode only. | `ios/App/App/Info.plist`, `project.pbxproj` |
| The page starts under the status bar, as in the web app on the Home Screen. At the bottom it goes to the edge, and the CSS keeps the space for the home bar. | `ios/App/App/App.swift` |
| Icon and start picture, from the web app's icons. | `scripts/make_images.py` |
| A GitHub check compiles the app for the simulator when `ios-app/` changes. It runs on a macOS runner, which uses the Actions minutes of a private repository 10 times faster. | `.github/workflows/ios.yml` |

Step A (the web app, 14 December 2026) is built too: see N2, N3, N4 and N9
in the table in section 4.2. In the app, "Save and open PDF" on a racing
door tag opens the PDF in the app, not in a new tab.

#### Notifications: what is built (14 December 2026)

Native push through Apple (APNs), N2. The owner's steps (the key and the
Railway variables) are in [`ios-app/README.md`](../ios-app/README.md),
"One time: the key for notifications".

| Part | Where |
|---|---|
| The push plugin (`@capacitor/push-notifications` 9.0.2). A notification shows as a banner when the app is open too. | `ios-app/package.json`, `capacitor.config.js` |
| The "Push Notifications" capability, and the device token that goes to the plugin. | `ios/App/App/App.entitlements`, `AppDelegate.swift` |
| A device of the app: one row for each phone (`AppPushDevice`). It belongs to the person, not to a yard. | `notifications/models.py` |
| The second sender, next to `push.py`. It uses HTTP/2 (`httpx`) and a key that Apple gives (`.p8`). It uses the same topics, the same choices and the same daily summary as web push. A phone that Apple says is gone is deleted. | `notifications/apns.py`, `notifications/tasks.py` |
| "Notifications on this device" in the profile: **Turn on**, **Send a test**, **Turn off**. The list of devices shows the person's phones with the app and their browsers. | `static/js/native_push.js`, `notifications/push_views.py`, `templates/account/_profile_body.html` |
| A tap on a notification opens its page in the app. Only a page of the web app opens. | `static/js/native_push.js` |
| **Sign out** stops the notifications to that phone. | `static/js/native_push.js`, `notifications/signals.py` |
| The privacy page says that Apple's service delivers the notification and can read its text. | `templates/core/privacy.html` |

Not built: a number on the app icon (a badge). The settings: `APNS_KEY_ID`,
`APPLE_TEAM_ID` (its first name `APNS_TEAM_ID` is still read),
`APNS_PRIVATE_KEY`, `APPLE_BUNDLE_ID` (default `app.cgate.yard`) and
`APNS_SANDBOX` (for a build from Xcode only), on the **web** and
**worker** services. With no key, the app works as in step A.

#### Email links: what is built (15 December 2026)

Universal links, N10. The owner's steps are in
[`ios-app/README.md`](../ios-app/README.md), "One time: email links".

| Part | Where |
|---|---|
| The server's file for Apple, `/.well-known/apple-app-site-association`. It names the app (`<APPLE_TEAM_ID>.app.cgate.yard`) and the paths that open it. Only on the host of `SITE_URL`, the address in the emails. No `APPLE_TEAM_ID`: no file, and links open Safari. | `core/views/well_known.py` |
| Paths that stay in Safari: the public pages (made from `marketing/urls.py`, so a new page is in the list), owners' pages (`/o/`), the return from Google sign-in, Xero, email unsubscribe, files. Every other path opens the app, Home (`/`, the dashboard) too. The admin address is not in the file: it is meant to be hard to guess. | `core/views/well_known.py` |
| The app names the site: `applinks:c-gate.app`. A test checks that this host is the host of `DEFAULT_ADDRESS`, so that the two change together at go-live. | `ios/App/App/App.entitlements`, `core/tests/test_app_links.py` |
| The app opens the page of the link, also when the link starts the app. A link to another host (a staging build) changes nothing. | `ios/App/App/CgateBridgeViewController.swift` |
| Saved passwords: the same file and `webcredentials:c-gate.app` let iOS offer the passwords saved for the site on the app's sign-in page. | `App.entitlements`, `core/views/well_known.py` |

Not covered: a link that the email service changes for link tracking
opens Safari (turn link tracking off). A staging build does not open
staging's email links.

## 5. Only for the App Store (later)

TestFlight for internal testers has no review. These items matter for
Beta App Review (external testers) and for the full App Store review.

| Item | Rule | What to do |
|---|---|---|
| **Minimum functionality** (guideline 4.2) | Apple refuses an app that is only a website in a frame. Developers report this rejection for Capacitor apps. Beta App Review uses the same guidelines; reports say that it is often less strict, but do not depend on it. | Add native parts that help the person: native push (N2, built), the native "No signal" screen (N3, built), the share sheet (N5), Face ID, and the QR scan of roadmap item 1.4. |
| **Login services** (guideline 4.8) | An app that uses a third-party sign-in, for example Google, may also have to offer a sign-in with privacy features such as Sign in with Apple. | **Built:** Sign in with Apple, in the app (Apple's own sheet) and on the website (`APPLE_SIGN_IN.md`). Set it up (part 3 of that page) before the first upload for review: without the variables, the app shows no Apple button. |
| **Account deletion** (guideline 5.1.1(v)) | An app that lets people make an account must let them delete it in the app. In Cgate, an Administrator invites each person. | **Built:** Account Security → Delete Your Account (`core/account_deletion.py`, `DATA_RETENTION.md`). The sign-in and the personal data go at once; the yard's own records stay. Tell the reviewer where it is in the review notes. |
| **App privacy details** | A form in App Store Connect: what data the app collects and why. | List PostHog, Sentry and the other sub-processors (`LAUNCH_READINESS_PLAN.md`, section 4). |
| **Legal pages** | A privacy policy and terms from Cgate as the publisher. | `MOBILE_APP_PLAN.md`, item D9. |
| **Store listing** | Screenshots in Apple's sizes, an age rating, a description. | `tools/qa/app_shots.js` and `app_shots_seed.py` make screenshots of a yard with made-up names. |

## 6. Order of work

This is the app's part of the order in `MULTI_TENANCY_PLAN.md`,
section 7. The app work runs beside the multi-tenancy waves: it touches
the shell, the sign-in and a few scripts, not the models.

| Step | Work | Who | Time |
|---|---|---|---|
| 0 | D-U-N-S check and Apple enrolment (section 2.2). Choose the name, the bundle ID and the address (section 9). | You | 30 minutes, then 1 day to 3 weeks of waiting |
| 1 | **Staging** with made-up data. The code and the demo login command are built (`STAGING.md`). You make the copy on Railway and a second database. | You | 1 to 2 hours |
| 2 | **Web changes:** `isNativeApp()`, N2 to N4, and the server part of the Google sign-in sheet (N1), with tests. | Claude | 3 to 4 days |
| 3 | **Shell and first build:** `ios-app/`, N1, N6, N7. Build on a Mac, upload, invite our own staff as internal testers. It opens our yard's current address until go-live. | Claude writes; you build | 2 to 3 days |
| 4 | **Tests on a real iPhone** (section 7). Correct what fails (N5, N6). | You test; Claude corrects | 2 to 3 days |
| 5 | **The farm:** on the platform at go-live (about March 2027), or on a temporary install before then (section 2.3). It can use the installed web app from day 1. | You and Claude | — |
| 6 | **External TestFlight** for the farm: send the build to Beta App Review with a demo login on the **live** platform (the Sample Yard, not Administrator; after wave 3: `MULTI_YARD_GO_LIVE.md`, part 8), then send the public link. | You (the command is built) | Review: often 1 to 2 days, can be longer |
| 7 | **Before the App Store:** section 5. Native push (N2) and email links (N10) are built: set `APPLE_TEAM_ID` and the APNs key first (`ios-app/README.md`). | Claude, then you | 1 to 2 weeks |

Steps 1 and 2 can start before Apple says yes. Step 3 needs the Apple
account. Our own staff can use the app from TestFlight about **2 weeks**
after the Apple account is ready.

## 7. Tests on a real iPhone

Do these with the first internal build. They replace tests 1 to 16 of
section 8 in `MOBILE_APP_PLAN.md` for the app, and they are the first
time that those tests run on a real phone.

1. Install from TestFlight. Does our yard's sign-in page open?
2. Tap **Sign in with Google**. Does the sheet slide up, and does the
   app sign in when it closes? Tap **Cancel** in the sheet. Does the app
   stay on the sign-in page with no error?
3. Sign in with a password and the two-step code. Close the app and open
   it again. Are you still signed in? After 1 day? After 8 days?
4. A build without the Google sheet: is the Google button hidden?
5. Look at the top and bottom edges: the notch, the status bar and the
   home bar.
6. Take a photo with the camera on 4G and save it. Choose a photo from
   the library.
7. Open each Record sheet. Does the keyboard cover Save?
8. On an owner, tap **Call** and **Email**. Do the phone and the mail
   app open?
9. Tap a link to another site. Does it open in Safari? Can you come back?
10. Open an invoice and tap **Download PDF**. Does the share sheet open?
    Open a document and a certificate. Do they open in the app (not in
    Safari with the sign-in page)? Does a swipe from the left edge come
    back?
11. Swipe from the left edge. Does it go back one page? If not, turn on
    the back swipe in the shell.
12. Turn on flight mode and open the app. Does "No signal" show? Turn it
    off. Does the page load? With flight mode on, tap a link: does
    "No signal" show? Fill in a form and tap Save: does the message
    "No signal" show, with your typing still on the page?
13. Leave the app in the background for more than 5 minutes. Does the
    page load again when you come back?
14. Set the phone's text size to large. Does the layout hold?
15. Open the Locations map. Does the app ask for the location one time,
    with our text?
16. Notifications (after the APNs key is set on the server): in the
    profile, open **Notifications**. Tap **Turn on notifications**. Does
    iOS ask one time? Tap **Send a test**. Does the test come, with the
    app open and with the app closed? Tap the notification. Does the app
    open the dashboard? With no APNs key on the server: is the Phone column
    hidden, with the text that phone notifications do not work in the app?
17. Is the "Use Cgate as an app" card hidden on the dashboard?
18. A staging build (`CGATE_APP_URL`, `ios-app/README.md`): does staging
    open, signed out? (After go-live: sign in as a
    person at two yards. Does the app ask which yard?)
19. Notifications from the yard: ask a person to make a task for you. Does
    the notification come? Tap it. Does the app open the task? Does the
    daily summary come at its time?
20. Sign out of the app. Ask a person to make a task for you. Does no
    notification come to that phone?
21. Turn off notifications for C-Gate in the iPhone's Settings. Open the
    profile again. Does it say that notifications are blocked?
22. Email links (after `APPLE_TEAM_ID` is set): in Mail, tap a link to
    C-Gate in an email from C-Gate (a notification email, or ask for a
    password reset). Does the app open at that page? Do it again with the
    app closed. Tap a link to `https://c-gate.app/pricing/`. Does it open
    in Safari?
23. Sign out of the app. Tap a link in an email. Does the sign-in page
    show, and after the sign-in, the page of the link?
24. On the app's sign-in page, tap the email box. Does iOS offer a
    password saved for `c-gate.app`?
25. Close the app (swipe it away) and open it. Does the start picture
    stay until the first page shows, with no empty grey screen between?
    With flight mode on: does "No signal" show (not the start picture
    for ever)?
26. Open Owners and tap **Export all owners (CSV)**. Does the share
    sheet open with the file? Save it to Files, and open it there.
    Does the app stay on the Owners page?
27. Touch and hold a link on a page. Is there no preview with "Open in
    Safari"? Touch and hold a tab of the tab bar. Is no text selected?

Tests 25 to 27 are from the review before the first build
([`TESTFLIGHT_READINESS_REVIEW.md`](TESTFLIGHT_READINESS_REVIEW.md)).

## 8. Costs

| Item | Cost |
|---|---|
| Apple Developer Program | USD 99 a year (about £80). Apple shows the price in pounds when you enrol. |
| D-U-N-S number | Free |
| A Mac | £0 if we own or borrow one. A cloud Mac service has free tiers; above them it is paid by the minute. |
| Staging, and a temporary install for the farm if it starts before go-live | About £40 to £70 a month each (CTO estimate) |
| Developer time for the app | About 2 weeks to our own staff on TestFlight, after the Apple account (section 6). The farm follows the platform (`MULTI_TENANCY_PLAN.md`, section 7). |

## 9. Decisions needed from you

1. **Apple account type.** Organisation (recommended, if the company
   exists) or individual? *Open: the owner enrols.*
2. **The name** in the App Store, and the bundle ID. The bundle ID
   cannot change after the first upload (`MOBILE_APP_PLAN.md`, D8).
   *Decided on 14 December 2026: **C-Gate**, `app.cgate.yard`.*
3. **The address.** One address for the platform, for example
   `app.c-gate.app`, with the marketing site on `c-gate.app`?
   Recommended: yes (section 2.5). *Decided: `app.c-gate.app`.*
4. **Testers.** Internal testers (our staff) first, then external
   testers for the farm? Recommended: yes. *Decided: our own staff first.*
5. **The earlier decision.** On 23 November 2026 the decision was "the
   installed web app first, the stores later" (`MOBILE_APP_PLAN.md`,
   section 9, decision 6), and the CTO review said "no native app store
   apps". This plan changes that for the iPhone. The web app stays for
   Android and computers. Recommended: keep the shell thin, so that one
   set of pages serves all three.

## 10. What this plan does not change

- The multi-tenancy design (`MULTI_TENANCY_PLAN.md`, section 2). Its
  timing changed: section 7 of that plan.
- The phone pages. The shell shows the same pages as Safari.
- Android. Google Play can follow with the same shell (about USD 25, one
  time).

## 11. Sources

Read 10 December 2026.

- Apple, TestFlight overview: https://developer.apple.com/help/app-store-connect/test-a-beta-version/overview-of-testflight/
- Apple, invite external testers: https://developer.apple.com/help/app-store-connect/test-a-beta-version/invite-external-testers
- Apple, enrolment and D-U-N-S: https://developer.apple.com/help/account/membership/program-enrollment/ and https://developer.apple.com/support/D-U-N-S/
- Apple, SDK minimum requirements (Xcode 26 from 28 April 2026): https://developer.apple.com/news/upcoming-requirements/
- Apple, App Review Guidelines (4.2, 4.8, 5.1.1): https://developer.apple.com/app-store/review/guidelines/
- Apple developer forums, late-2026 Beta App Review reports (not confirmed by Apple): https://developer.apple.com/forums/thread/857429
- Developer reports of 4.2 rejections for Capacitor apps: https://developer.apple.com/forums/thread/812889
- Google, sign-in blocked in embedded web views: https://developers.googleblog.com/2021/06/upcoming-security-changes-to-googles-oauth-2.0-authorization-endpoint.html
- Service workers in `WKWebView` need app-bound domains (forum and WebKit reports): https://developer.apple.com/forums/thread/781744 and https://bugs.webkit.org/show_bug.cgi?id=227589
