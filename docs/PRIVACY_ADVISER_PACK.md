# Questions for the legal adviser: the website and measurement

Status: **Ready to send (8 December 2026).** Send this page and the two
links below to your legal adviser. Plan items C1 to C7 and D6 in
[`MARKETING_SITE_PLAN.md`](MARKETING_SITE_PLAN.md) (section 4.3) wait for
the answers. When the answers come, Claude makes the changes.

## What to read

- The privacy policy: https://c-gate.app/privacy/, mainly section 6
  ("Cookies, browser storage and measurement") and section 7 ("Website
  enquiries").
- The contact form: https://c-gate.app/contact/

## The facts (checked on 8 December 2026)

**The public pages (the website):**

- They count visits with PostHog (EU servers). They count each page view,
  clicks on four buttons ("Ask for a demo", "Claim this offer", "Work out my
  price", "Sign in"), and a sent contact form. They record no screen, read
  no text, and use no autocapture.
- The counting runs in the page's memory only, with no cookie and no
  local storage. Each page gets a new random number.
  - One exception: the PostHog script writes two test keys
    (`__mplssupport__` and `test`) to local storage and removes them at
    once, to check that storage works.
- The IP address does not go to PostHog. Our relay (`/ingest/`) sends no
  IP address for a visitor who is not signed in. PostHog's "Discard client
  IP data" is also on.
- Nothing loads after "Do not measure me", or when the browser sends
  Global Privacy Control. "Do not measure me" keeps one cookie,
  `cgate_no_measure`, for a year, so that the site remembers the choice.
- The videos come from Cloudflare R2. The app's map pictures come from
  OpenStreetMap. Each gets the IP address of a device that loads them. The
  policy lists both.

**The contact form:**

- It collects a name, an email, a phone number (optional), the yard's name,
  the number of horses, a message, how the visitor found Cgate (optional,
  a list of choices) and, when the visitor comes from Pricing, the quote.
- It has a required consent box.
- The message is saved, then emailed to the Cgate team.
- It is deleted 2 years after it arrives, by a weekly job. The copy in the
  team's mailbox is not deleted by the job.
- To stop misuse, the server counts sends from each IP address for one
  hour. It keeps the count under a SHA-256 hash of the address (no salt), in
  the cache, and not with the message.

**The app (staff who sign in):**

- PostHog session recording is **on**. The PostHog project has recording
  on, and the app's setting (`POSTHOG_SESSION_RECORDING`) is at its default,
  on.
  - It records the screen of each signed-in user on app pages, with all
    text and form fields masked.
  - Console logs are captured, and heatmaps are on.
  - Each user is identified by user ID and role, with a PostHog cookie
    (`ph_..._posthog`) that lasts a year.

## The questions

1. **Who is the controller of website data?** Section 1 names the yard
   (`{{ business.business_name }}`) as the controller, which is right for
   the yard's own data in the app. For website enquiries and website
   measurement, the controller is the business that runs Cgate. Should the
   policy name it, in a separate part?
2. **Website measurement (C1):** does it fit the UK exception for
   statistics, so that no cookie banner is needed? Do the two test keys
   that PostHog writes and removes at once count as storing information on
   the device? If they do, Claude can replace the PostHog script with a
   small sender that writes nothing.
3. **The cookie and storage list (C3):** is "strictly necessary" right for
   each item in section 6? Should the C-vet items stay in this policy?
4. **Website enquiries (C4, C6):**
   - The policy gives "legitimate interests" as the lawful basis. Is that
     right?
   - If so, can the required consent box go, with one line of text and a
     link to the policy in its place?
5. **The rate-limit hash:** is a SHA-256 hash of an IP address, kept for
   one hour, still personal data? Is the policy's wording about it right?
6. **How long to keep enquiries (D6):** is 2 years right? What rule should
   the team follow for the copy in its mailbox?
7. **Staff session recording in the app (C7):** recording is on today (see
   the facts above).
   - Does it fit an exception, or does it need each user's consent?
   - Do the console logs and heatmaps change the answer?
   - If consent is needed, Claude can add a consent step in the app, or turn
     recording off (`POSTHOG_SESSION_RECORDING=False`).
8. **The footer line on public pages:** "We count visits to these pages to
   make the site better. We keep nothing in your browser for this." Is it
   accurate enough, given question 2?

## The answers

| # | Answer | Date | Change made |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |
| 6 | | | |
| 7 | | | |
| 8 | | | |
