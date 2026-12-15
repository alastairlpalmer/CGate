# Sign in with Apple

Status: built. It is off until the variables in part 3 are set.

## 1. Why

App Review Guideline 4.8: an app that lets people sign in with Google
must also offer a sign-in that keeps their data private. Sign in with
Apple meets that rule. The C-Gate iPhone app has "Sign in with Google", so
it gets "Sign in with Apple" next to it, as large as the Google button.

The website gets the same button, so that a person can use one way to
sign in on all their devices.

## 2. What it does

| | |
|---|---|
| **Who can use it** | Only a person who already has a C-Gate account. As with Google, Apple never makes an account: an Administrator still invites each person. |
| **How a person links their Apple ID** | (a) On the invitation page: **Continue with Apple**, in place of a password. (b) Later, on **Account Security → Sign In with Apple**, after "Confirm it is you". |
| **What Apple gives us** | Only Apple's ID for the person in C-Gate (`sub`, a code of letters and numbers). We ask for no name and no email address. |
| **What we keep** | `core.AppleIdentity`: the user, the `sub`, the date of the last use, and Apple's refresh token (encrypted, `core/encryption.py`). |
| **Why the refresh token** | Only to tell Apple to end the link (`revoke`) when the person disconnects Apple or deletes their account. Apple asks apps to do this. Nothing signs in with it. |
| **Two-step sign-in** | Apple asks for two-factor authentication on every Apple ID that uses Sign in with Apple. So a sign-in with Apple counts as the second step, as Google's does. `APPLE_SIGN_IN_SKIPS_TWO_STEP=False` asks for the C-Gate code too. |
| **Disconnect** | The person, on Account Security. An Administrator, on the person's user page (**Disconnect Apple**, which also signs the person out everywhere). A person whose only way in is Apple cannot disconnect it. |
| **Account deletion** | Deletes the link, and tells Apple once the deletion is saved. |

### No email match

Google sign-in checks that the Google address is the invited address.
Apple can hide the address ("Hide My Email"), and we ask for none. So:

- On the invitation page, the person who holds the invitation link chooses
  the Apple ID, as they would choose a password. The link proves the
  mailbox.
- On Account Security, the person is signed in and has just confirmed
  that it is them.

### In a browser and in the app

| | In a browser | In the iPhone app |
|---|---|---|
| The button opens | Apple's page (`appleid.apple.com`) | Apple's own sheet (Face ID or the Apple ID password) |
| The code comes back to | `/accounts/apple/callback/` (a GET) | the app, which posts it to `/accounts/apple/app/finish/` |
| Client ID | the Services ID (`APPLE_SIGN_IN_SERVICES_ID`) | the bundle ID (`APPLE_BUNDLE_ID`, `app.cgate.yard`) |
| Needs | the key, the Services ID | the key, and an app build with this change |

In both, the server swaps the code at Apple's token endpoint. Apple makes
each code for one client ID. Only this server can make the client secret
for that client ID (a short token signed with our Apple key), so a copied
code is of no use to anybody else. The session's `state` and `nonce` tie
the answer to the attempt.

An app build from before this change has no Apple sheet. In that build,
the Apple button is hidden (`static/js/apple_app.js`).

### The parts

| Part | File |
|---|---|
| The protocol (client secret, code swap, checks, revoke) | `core/apple_sign_in.py` |
| The pages (start, callback, app start and finish, disconnect) | `core/views/apple.py` |
| The button | `templates/account/_apple_sign_in.html` |
| The app's sheet | `ios-app/ios/App/App/CgateAuthPlugin.swift` (`appleSignIn`), `App.entitlements` |
| The page script in the app | `static/js/apple_app.js` |
| Tests | `core/tests/test_apple_sign_in.py`, `static/js/tests/apple_app.test.js` |

## 3. Set it up (you do this, about 30 minutes)

Do this yourself. The key is a secret: do not put it in GitHub, in an
email or in a chat (Claude included).

### Step 3.1: the App ID

1. On <https://developer.apple.com/account>, open **Certificates, IDs &
   Profiles → Identifiers**. Click the App ID `app.cgate.yard`.
2. Tick **Sign in with Apple**. Choose **Enable as a primary App ID**.
3. Click **Save**. If Apple warns that this changes the profiles, click
   **Confirm**. Xcode makes new profiles at the next build.

### Step 3.2: the key

1. Open **Keys**. Click **+**.
   - Key name: `C-Gate sign in`
   - Tick **Sign in with Apple**. Click **Configure** next to it. Primary
     App ID: `app.cgate.yard`. Click **Save**.
   - Click **Continue**, then **Register**.
2. Click **Download**. You get a file `AuthKey_<key ID>.p8`. Apple lets you
   download it **one time only**. Keep it in your password manager.
3. Write down the **Key ID** (10 characters, on the page of the key).

You can use the key for notifications instead, if you tick **Sign in with
Apple** on it too. Then use its Key ID and its text in step 3.4.

### Step 3.3: the Services ID (for the website)

Skip this step if you want the Apple button in the app only.

1. Open **Identifiers**. Click **+**. Choose **Services IDs**. Click
   **Continue**.
   - Description: `C-Gate website`
   - Identifier: `app.cgate.yard.web`
   - Click **Continue**, then **Register**.
2. Click the new Services ID. Tick **Sign in with Apple**. Click
   **Configure**.
   - Primary App ID: `app.cgate.yard`
   - Domains and Subdomains: the host of the site, for example
     `c-gate.app`. At go-live, add `app.c-gate.app`.
   - Return URLs: `https://c-gate.app/accounts/apple/callback/` (with the
     last `/`). At go-live, add `https://app.c-gate.app/accounts/apple/callback/`.
   - Click **Next**, then **Done**, then **Continue**, then **Save**.

### Step 3.4: the Railway variables

In Railway, open the **web** service, then **Variables**. Add:

| Variable | Value |
|---|---|
| `APPLE_SIGN_IN_KEY_ID` | the Key ID from step 3.2 |
| `APPLE_SIGN_IN_PRIVATE_KEY` | open the `.p8` file in TextEdit, and copy all of its text, with the `BEGIN` and `END` lines |
| `APPLE_SIGN_IN_SERVICES_ID` | `app.cgate.yard.web` (leave it out for the app only) |
| `APPLE_TEAM_ID` | your Team ID. It is set already if you did the notifications key. |

The worker service does not need them. Railway restarts the web service.

For staging (`docs/STAGING.md`), the same key works. Put it there only if
nobody else can read the staging variables. The Services ID needs the
staging host and its return URL too.

### Step 3.5: test

1. Open the sign-in page in a browser. **Sign in with Apple** shows under
   **Sign in with Google**.
2. Sign in with your password. Open **Account Security**. Under **Sign In
   with Apple**, click **Continue with Apple**. Confirm it is you, then
   sign in at Apple. The card says **Connected**.
3. Sign out. Click **Sign in with Apple** on the sign-in page. You are
   signed in.
4. In the app (a build with this change): the same button opens Apple's
   sheet. Sign in with Face ID.
5. If a step fails: the web service's logs have a line that starts with
   `Sign in with Apple failed:` or `Apple token request refused:`, with
   the reason. `invalid_client` means a wrong Key ID, Team ID, key or
   Services ID. A wrong return URL shows an error on Apple's page.

### Step 3.6: tell the reviewer

Nothing more is needed in the review notes: the reviewer signs in with the
review login (`MULTI_YARD_GO_LIVE.md`, part 8). Apple's reviewers know
the Apple button.

## 4. Not built

- **Apple's change notices** (server-to-server notifications): Apple can
  tell a server when a person stops using Sign in with Apple for the app,
  or deletes their Apple ID. Not needed for the review. Without them, a
  link stays here until the person or an Administrator disconnects it.
  That is safe: only the person's own Apple ID can use the link.
- **A new account from Apple**: never, as with Google.

## 5. Facts from Apple that this uses

From Apple's pages "Request an authorization to the Sign in with Apple
server", "Generate and validate tokens", "Revoke tokens", "Creating a
client secret" and "Offering account deletion in your app" (read on
15 December 2026):

- With no scope, `response_mode=query` is allowed. A scope needs
  `form_post`, which comes back as a POST from another site, without the
  session cookie (`SameSite=Lax`).
- The token request: `client_id`, `client_secret`, `code`,
  `grant_type=authorization_code`, and `redirect_uri` only if the request
  for the code had one. A code is good for five minutes, once.
- The client secret: ES256, `kid` the Key ID; `iss` the Team ID, `iat`,
  `exp` at most six months later, `aud` `https://appleid.apple.com`, `sub`
  the client ID.
- The revoke request: `client_id`, `client_secret`, `token`,
  `token_type_hint=refresh_token`. Apple answers 200.
- Apple's pages do not say that the ID token from the token endpoint always
  has the `nonce`. So the server checks the nonce when the token has one.
  The token comes from Apple over TLS, so nobody can take the nonce out.
