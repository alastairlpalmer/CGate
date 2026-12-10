# iPhone app on TestFlight: review and plan

Date: 10 December 2026. Status: proposal.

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
   "organisations". Do both parts of the answer now:
   - **Apple account: now.** Enrol as an organisation (the company),
     not as an individual. This is the longest wait in the plan.
   - **Cgate organisation (multi-tenancy): later.** Give the next farm
     its **own install** now: its own database, bucket and address. Do
     the multi-tenancy build when the board plan says (about 10
     installs, from April 2027).
4. **Set up a new environment now, but staging first.** Make a staging
   install with made-up data. Then make the farm's install with the same
   steps. Staging is the largest gap in
   [`LAUNCH_READINESS_PLAN.md`](LAUNCH_READINESS_PLAN.md), and Apple's
   reviewer needs a demo login on it.
5. **The app does not need multi-tenancy.** On the first start, the app
   asks for a **yard code** and opens that yard's address. One app then
   serves every install, now and after multi-tenancy.
6. **Do not make the farm wait for Apple.** The installed web app works
   on an iPhone today ("Add to Home Screen"). The farm can start with it
   on day 1 and move to the TestFlight app when it is ready.

## 2. The "organisation" question

### 2.1 Two different organisations

| Name | What it is | When |
|---|---|---|
| Apple organisation | The type of Apple Developer account. It sets the seller name that people see in TestFlight and the App Store. | **Now.** It can take 1 to 3 weeks. |
| Cgate `Organisation` | The yard key on each row in [`MULTI_TENANCY_PLAN.md`](MULTI_TENANCY_PLAN.md). One database for many yards. | **Later.** One install per yard until about 10 installs. |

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

### 2.3 The Cgate organisation: a second install now, multi-tenancy later

Today one install serves one yard. `BusinessSettings` is a single row,
and there is no `Organisation` model in the code. The board decision
(`market/board-review/BOARD.md`, section 2) is:

- Hosted installs for the first customers, with a limit of **10**.
- Multi-tenancy in April to July 2027 (about 12 person-weeks, or 7 to 10
  weeks elapsed with parallel agents).

This plan keeps that decision. Reasons:

1. A second install takes 1 to 2 days. Multi-tenancy takes months and a
   human review of security code.
2. A separate install cannot show one farm's data to another farm. With
   two customers and no reviewer, that is the safest design.
3. The iPhone app works the same with both designs (section 2.4).
4. Wave 0 of `MULTI_TENANCY_PLAN.md` (the organisation key, about 1
   week) does not help the second farm. It can wait until after the
   farm is live.

Order of the new environments:

1. **Staging, with made-up data.** Use the steps in
   [`CUTOVER.md`](CUTOVER.md). It is the place to test each release
   first, the login for Apple's reviewer, and the practice run for the
   farm. Write down every step as you go: that list becomes the
   "one-command install" of the board plan.
2. **The farm's install.** Do the same steps again. Then import its
   data (`manage.py import_data`, `manage.py load_csv_data --dry-run`
   first).

Cost: about £40 to £70 a month for each install (the CTO's estimate in
`market/board-review/CTO.md`): Railway web, worker, beat and Redis,
Supabase, and R2. Each upgrade runs once for each install.

### 2.4 One app for many installs: the yard code

A store app has one start address. Cgate has one address for each
install. The app must know which one to open.

| Option | How it works | Work | Verdict |
|---|---|---|---|
| A. One build for each yard | Each build has its own address | A new app record for each yard | **No.** Apple's spam rule (guideline 4.3) refuses many copies of the same app from one account. |
| **B. Yard code on the first start** | The person types a short code, for example `greenacres`. The app opens `https://greenacres.c-gate.app`, keeps the code and has **Change yard** in its menu. | 1 to 2 days | **Use this.** No central service. No personal data in a new place. |
| C. Find the yard from the email address | A central page asks for the email address and sends the person to the right install. | 1 to 2 weeks. A central list of email addresses. | Later, with multi-tenancy. |

For option B, each install answers one small public address:
`/.well-known/cgate-yard.json`, with the yard's name, its logo and the
lowest app version that it supports. The app reads it to check the code
before it opens the yard. It holds no personal data.

After multi-tenancy, the code is the organisation's slug
(`MULTI_TENANCY_PLAN.md`, section 2.2, part 3). The app does not change.

### 2.5 One address for each yard

The yard code needs a rule for the addresses. This is decision 3 of
`MULTI_TENANCY_PLAN.md`, and it is now urgent.

- **Recommended:** each install is `<yard>.c-gate.app`. The marketing
  site stays on `c-gate.app`.
- Our own yard is on `c-gate.app` today, with the marketing site. It can
  stay there: the yard code for it can point to `c-gate.app`. Or it can
  move to its own subdomain before staff install the iPhone app. A move
  later costs more, because these are tied to the address: installed web
  apps and their push subscriptions, the Xero and Google redirect
  addresses, saved sign-ins and bookmarks.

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
| Demo login for the reviewer | On **staging**, with made-up data. Give it a role that is **not** Administrator: Administrators must use a two-step code (`MFA_REQUIRED_FOR_ADMINS`), and the reviewer cannot. | — |
| Export compliance | The app uses HTTPS only. Set `ITSAppUsesNonExemptEncryption` to `NO`, so that each upload does not ask. | — |

### 3.3 Why "£80 and 1 day" is not the full answer for Cgate

The 1-day route is: one Apple account, one Mac, a shell with one fixed
address, internal testers only. We can do that for our own yard. The
other work is for three reasons:

1. A second farm's staff are external testers, so Apple reviews the
   build, and the reviewer needs a demo login (staging).
2. The app must open more than one install (the yard code).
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
| N1 | **Sign in with Google** (`core/google_oidc.py`) | Google blocks its sign-in page inside an embedded web view (error 403 `disallowed_useragent`, since 2021). | Hide the Google button in the app. Email and password, with the two-step code, work. **But a person who signs in with Google only has no password, and cannot get into the app** (see the note under the table). | Open Google in the system sign-in sheet (`ASWebAuthenticationSession`) and come back to the app with a one-time code. 2 to 3 days. |
| N2 | **Notifications to the phone** (`notifications/push.py`, `static/js/push.js`) | Web push works only for a web app on the Home Screen. In the shell, `push.js` says "add the app to the Home Screen", which is wrong. | Hide the Phone column in the app. Email and the notifications in the app still work. | Native push through Apple (APNs): a push plugin in the shell, an APNs key, and a second sender next to `push.py` that uses the same topics. About 1 week. |
| N3 | **Service worker** (`static/js/app_worker.js`) | `WKWebView` runs a service worker only for "app-bound domains", and that setting can stop the shell's plugins. | Do not register the worker in the app. The shell shows its own "No signal" screen. | The same. |
| N4 | **"Installed app" checks** (`app_install.js`, `connection.js`, `push.js`) | They test `display-mode: standalone`, which is false in the shell. So the "Use Cgate as an app" card shows inside the app, the refresh after 5 minutes in the background (A4) does not run, and usage events say `browser`. | One check, `isNativeApp()`. The shell adds `CgateApp/<version>` to its user agent; the server and the scripts read it. It only changes what shows. It is not a security check. Half a day. | The same, plus `app_display: native` in the usage events. |
| N5 | **Files** (`core/downloads.py`: PDF, CSV, ZIP; `static/js/share_file.js`) | `WKWebView` does not handle a download as Safari does. The share sheet for a PDF may not open. | Test on a phone (section 7). The yard staff seldom download files; the office uses a computer. | If it fails: the shell's share and file plugins. 1 to 2 days. |
| N6 | **Links out**: 31 `target="_blank"` links and 26 `tel:` and `mailto:` links in `templates/` | **Call** and **Email** on an owner must open the phone and the mail app. A link to another site must open in Safari and not trap the person in the app. | A shell setting, then test each kind. | The same. |
| N7 | **Permissions** | iOS needs one line of text for each: camera (photos), photo library, location (maps, "Near you") and microphone (C-vet voice notes). With no text, the app stops when the feature is used. | Write the 4 lines in the shell. | The same. |
| N8 | **How long a sign-in lasts** (`SESSION_COOKIE_AGE` 7 days, `SESSION_ABSOLUTE_AGE` 30 days) | The same as now, but it feels worse in an app. The app keeps its own sign-in, apart from Safari's, so each person signs in one more time. | No change. | Decision D1 of `MOBILE_APP_PLAN.md`: longer for a phone, then Face ID or passkeys. |
| N9 | **Xero connection and other set-up** | Xero's sign-in inside the app may not work. | Do the set-up on a computer. Hide **Connect Xero** in the app. | The same. |
| N10 | **Links in emails** (invitations, invoices) | They open in Safari, not in the app. | No change: a new person sets a password in Safari, then signs in to the app. | Universal links (`apple-app-site-association` on each install). 1 to 2 days. |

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

How the system sign-in sheet works (the App Store fix):

1. The person taps **Sign in with Google** in the app.
2. iOS asks one time: "Cgate wants to use google.com to sign in".
   **Continue** or **Cancel**.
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

### 4.3 The shell

- **Tool: Capacitor**, the open-source native shell from Ionic. It has
  plugins for push, share, files, the system browser and Face ID. The
  other choice is a small Swift app with a `WKWebView`: full control,
  but every part is our own code.
- **Risk:** Capacitor's own documents describe its `server.url`
  setting (load a remote site) for live reload in development. Many
  apps use it for production, but it is not the main use. Test it in
  the first build. If it causes problems, a small local start page (the
  yard code screen) can open the remote yard instead.
- **Place:** a new folder `ios-app/` at the top of the repository, apart
  from `horse_management/`, so that the Railway builds do not see it.
- **Contents:** the yard code screen, the "No signal" screen, the user
  agent `CgateApp/<version>`, the 4 permission texts, the list of
  addresses the app may open (`*.c-gate.app`), and the links out (N6).
- **What can be written here and what needs a Mac:** the shell code and
  every change to the web app can be written and tested in this
  repository. The build, the signing and the upload need Xcode on a Mac.

## 5. Only for the App Store (later)

TestFlight for internal testers has no review. These items matter for
Beta App Review (external testers) and for the full App Store review.

| Item | Rule | What to do |
|---|---|---|
| **Minimum functionality** (guideline 4.2) | Apple refuses an app that is only a website in a frame. Developers report this rejection for Capacitor apps. Beta App Review uses the same guidelines; reports say that it is often less strict, but do not depend on it. | Add native parts that help the person: native push (N2), the native "No signal" screen (N3), the share sheet (N5), Face ID, and the QR scan of roadmap item 1.4. |
| **Login services** (guideline 4.8) | An app that uses a third-party sign-in, for example Google, may also have to offer a sign-in with privacy features such as Sign in with Apple. | Keep Google hidden in the app (N1), or add Sign in with Apple. Read the current text of 4.8 first. |
| **Account deletion** (guideline 5.1.1(v)) | An app that lets people make an account must let them delete it in the app. In Cgate, an Administrator invites each person. | Read the current text before the App Store review. Ask Apple if it is not clear. |
| **App privacy details** | A form in App Store Connect: what data the app collects and why. | List PostHog, Sentry and the other sub-processors (`LAUNCH_READINESS_PLAN.md`, section 4). |
| **Legal pages** | A privacy policy and terms from Cgate as the publisher. | `MOBILE_APP_PLAN.md`, item D9. |
| **Store listing** | Screenshots in Apple's sizes, an age rating, a description. | `tools/qa/app_shots.js` and `app_shots_seed.py` make screenshots of a yard with made-up names. |

## 6. Order of work

| Step | Work | Who | Time |
|---|---|---|---|
| 0 | D-U-N-S check and Apple enrolment (section 2.2). Choose the name, the bundle ID and the address rule (section 9). | You | 30 minutes, then 1 day to 3 weeks of waiting |
| 1 | **Staging install** with made-up data (`CUTOVER.md`). Write down every step. Make the reviewer login. | You and Claude | 1 to 2 days |
| 2 | **Web changes:** `isNativeApp()` and N1 to N4, the yard file `/.well-known/cgate-yard.json`, tests. | Claude | 2 days |
| 3 | **Shell and first build:** `ios-app/`, yard code screen, N6, N7. Build on a Mac, upload, invite our own staff as internal testers. | Claude writes; you build | 2 to 3 days |
| 4 | **Tests on a real iPhone** (section 7). Correct what fails (N5, N6). | You test; Claude corrects | 2 to 3 days |
| 5 | **The farm's install**, with the steps from step 1. Import its data. The farm can start on the installed web app now. | You and Claude | 1 to 2 days, plus the farm's data |
| 6 | **External TestFlight** for the farm: send the build to Beta App Review with the staging login, then send the public link. | You | Review: often 1 to 2 days, can be longer |
| 7 | **Before the App Store:** native push (N2), Google in the system sheet (N1), universal links (N10), section 5. | Claude, then you | 3 to 5 weeks |

Steps 1 and 2 can start before Apple says yes. Step 3 needs the Apple
account. If the account is ready, the farm's staff can use the app from
TestFlight about **2 to 3 weeks** from now.

## 7. Tests on a real iPhone

Do these with the first internal build. They replace tests 1 to 16 of
section 8 in `MOBILE_APP_PLAN.md` for the app, and they are the first
time that those tests run on a real phone.

1. Install from TestFlight. Type the yard code. Does our yard open?
2. Type a wrong code. Does the app say so, and stay on the code screen?
3. Sign in with a password and the two-step code. Close the app and open
   it again. Are you still signed in? After 1 day? After 8 days?
4. Is there a Google button? (There must not be one in the app.) Sign
   in as a person who used Google before and now has a password.
5. Look at the top and bottom edges: the notch, the status bar and the
   home bar.
6. Take a photo with the camera on 4G and save it. Choose a photo from
   the library.
7. Open each Record sheet. Does the keyboard cover Save?
8. On an owner, tap **Call** and **Email**. Do the phone and the mail
   app open?
9. Tap a link to another site. Does it open in Safari? Can you come back?
10. Open an invoice and tap **Download PDF**. Does the share sheet open?
11. Swipe from the left edge. Does it go back one page? If not, turn on
    the back swipe in the shell.
12. Turn on flight mode and open the app. Does "No signal" show? Turn it
    off. Does the page load?
13. Leave the app in the background for more than 5 minutes. Does the
    page load again when you come back?
14. Set the phone's text size to large. Does the layout hold?
15. Open the Locations map. Does the app ask for the location one time,
    with our text?
16. In the profile, is the Phone column of the notifications hidden?
17. Is the "Use Cgate as an app" card hidden on the dashboard?
18. **Change yard** in the menu. Type the staging code. Does staging
    open, signed out?

## 8. Costs

| Item | Cost |
|---|---|
| Apple Developer Program | USD 99 a year (about £80). Apple shows the price in pounds when you enrol. |
| D-U-N-S number | Free |
| A Mac | £0 if we own or borrow one. A cloud Mac service has free tiers; above them it is paid by the minute. |
| Each new install (staging, the farm) | About £40 to £70 a month (CTO estimate) |
| Developer time | About 2 to 3 weeks to the farm on TestFlight (section 6) |

## 9. Decisions needed from you

1. **Apple account type.** Organisation (recommended, if the company
   exists) or individual?
2. **The name** in the App Store, and the bundle ID. The bundle ID
   cannot change after the first upload (`MOBILE_APP_PLAN.md`, D8).
3. **Addresses.** Each install on `<yard>.c-gate.app`? Recommended: yes.
   Our own yard: stay on `c-gate.app`, or move before staff install the
   app?
4. **Testers.** Internal testers (our staff) first, then external
   testers for the farm? Recommended: yes.
5. **The earlier decision.** On 23 November 2026 the decision was "the
   installed web app first, the stores later" (`MOBILE_APP_PLAN.md`,
   section 9, decision 6), and the CTO review said "no native app store
   apps". This plan changes that for the iPhone. The web app stays for
   Android and computers. Recommended: keep the shell thin, so that one
   set of pages serves all three.

## 10. What this plan does not change

- The multi-tenancy plan and its timing.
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
