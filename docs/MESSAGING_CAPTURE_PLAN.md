# Photos and notes from a messaging app

Date: 11 December 2026. Stage 1 is built. It is off until the variables in
section 5 are set.

## 1. The aim

Yard staff have a phone in their hand, not a computer. They already send
photos and short notes in a messaging app. This feature lets them send a
photo or a note to Cgate from that app, with no Cgate page to open.

Telegram is first, as a test. It costs nothing, needs no approval from a
company, and takes one day to set up. If the yard uses it, WhatsApp is the
next messaging app (see section 7).

## 2. Stage 1: what a person does

1. In Cgate: open your profile, select the **Security** tab, select
   **Set up Telegram**, then **Get a link**.
2. Select **Open Telegram**, then **Start** in Telegram. The chat is now
   linked to the user. The link works one time, for 10 minutes.
3. Send the bot a photo, or type a note.
4. The bot asks **Which horse?** It shows buttons: horses named in the text,
   then the last 5 horses of this person. Or type part of a name.
5. For a photo, the bot asks the type: Condition, Injury, Markings,
   Arrival / check-in, Foaling, Other.
6. Cgate saves the record with the name of the person. The bot shows
   **Undo** (it works for 24 hours).

More:

- After a photo is saved, the next photo in 10 minutes has a **Same
  again** button (same horse, same type). This is for a set of photos.
- `/cancel` stops a photo or note that is not saved. `/stop` removes the
  link. `/help` says what to send.
- A person removes the link on the same page in Cgate too.

## 3. Rules

| Rule | Why |
|---|---|
| Only a linked account is heard. | Any person can find a bot in Telegram. |
| A photo or a note needs Full on Horses. | The same as the Photos card and the Diary card of the horse page. |
| The role is read again when the record is saved, and at Undo. | A role can change after the message. |
| A user who is not active has no link. | Stops a person who left the yard. |
| The person selects the horse. Nothing is guessed. | A photo on the wrong horse is worse than one more tap. |
| A horse that has left is not offered. | |
| The bot works in a direct chat only, not in a group. | A group shows horse names to each member. |
| No AI in stage 1. | Find out first if the yard uses it. |

Where the records go:

- **A photo** is a `core.HorsePhoto`: the Photos card of the horse. The
  caption of the message is the caption of the photo. The file goes through
  the same checks as an upload in the app (`core.photos.check_upload`: type,
  size, HEIC to JPEG, location data removed). Undo is the soft delete of the
  app, so the photo is in **Recently deleted**.
- **A note** is a `core.HorseNote`: the **Diary** card on the page of the
  horse. Each note has the date, the time and the name of the person. A
  person with Full on Horses can add a note on the card too, and delete one.
  Until 12 Dec 2026 a note was a training note. That was wrong for a yard:
  the Training card shows only for a horse with a training record, so a note
  about a different horse was saved but not seen. Notes sent before that
  date are still on the training profile of the horse.

## 4. How it is built

Two layers, so that a second messaging app is a small job.

- `messaging/capture.py`: the rules. It knows nothing about Telegram. It
  has three entry points (`new_photo`, `new_text`, `press`) and gives back a
  `Reply` (text and buttons).
- `messaging/telegram.py`: reads a Telegram update, calls `capture`, sends
  the reply with the Bot API.
- `messaging/views.py`: the webhook (`/messaging/telegram/webhook/`) and the
  account page (`/accounts/telegram/`).

Tables (`messaging/models.py`), each with the yard key:

- `ChatLink`: a messaging account and its Cgate user.
- `LinkCode`: a link code. Only its SHA-256 hash is kept.
- `Capture`: one photo or note, from arrival to the saved record. A photo
  file is fetched from Telegram only when the record is saved, so a capture
  that is not completed keeps no file.

Security:

- Telegram sends the secret (`TELEGRAM_WEBHOOK_SECRET`) in a header with
  each update. The webhook compares it in constant time and answers 403
  without it. The webhook has no CSRF check, because Telegram cannot send
  one: the secret is the check.
- After the secret check the webhook always answers 200. On an error
  answer Telegram sends the same update again and holds back the next.
- The same message two times makes one record (`Capture` has one row for
  each message; a button press locks the row).
- A link code is 144 random bits, works one time, for 10 minutes, and an
  account has 5 tries in 10 minutes.
- The bot token is part of each Bot API URL. No URL is logged.
- One account can send 40 messages in a minute. More are ignored.
- Multi-tenancy: a link belongs to one yard. The webhook finds the link,
  then does the work inside `organisation_context` of that yard.

Limits of stage 1:

- The work is done in the web request, not in a Celery task. A large photo
  takes some seconds. This is acceptable for a test with one yard.
- No voice notes, videos or files that are not images.
- No test with a real Telegram account was possible in the build session.
  The tests replace the Telegram calls. Do the check in section 6 first.

Privacy: photos, notes and the names of horses go through Telegram
(Telegram FZ-LLC), and stay in the chat on the person's phone. Add Telegram
to the list of processors in the privacy documents before staff outside the
test group use it. Telegram chats with a bot are not end-to-end encrypted.

## 5. Set-up (one time)

1. In Telegram, open **@BotFather**. Send `/newbot`. Give the bot a name
   and a username (it must end in `bot`). BotFather gives a **token**.
   The token is a password: do not put it in a chat, an email or the code.
2. Still in BotFather: `/setjoingroups`, select the bot, **Disable**. The
   bot then cannot be put in a group.
3. Make a secret: 40 or more random letters and digits (`-` and `_` are
   permitted, no other characters).
4. In Railway, on the **web** service, add the variables:

   | Variable | Value |
   |---|---|
   | `TELEGRAM_BOT_TOKEN` | The token from BotFather |
   | `TELEGRAM_BOT_USERNAME` | The username of the bot, with no `@` |
   | `TELEGRAM_WEBHOOK_SECRET` | The secret from step 3 |

5. After the deploy, connect the bot to the app. An administrator does
   this one time: sign in to Cgate, open your profile, select the
   **Security** tab, **Set up Telegram**, then **Connect the bot**. The page
   then shows **Connected**. It uses the address of the app that you are
   signed in to.

The same from a shell, if you prefer (it uses `SITE_URL`, or
`--base-url https://<the address of the app>`):

```bash
python manage.py telegram_webhook set
```

To see the state, or to stop the bot:

```bash
python manage.py telegram_webhook info
```

```bash
python manage.py telegram_webhook delete
```

If the address of the app changes, select **Connect the bot** again.

To turn the feature off: delete the webhook, then remove
`TELEGRAM_BOT_TOKEN`. The page and the webhook then answer 404. The saved
photos and notes stay.

## 6. First check with a real phone

1. Link your own account (section 2).
2. Send a photo with the name of a horse as the caption. Select the horse
   and a type. Look at the Photos card of the horse in Cgate.
3. Select **Undo**. The photo goes from the card, and is in Recently
   deleted.
4. Type a note. Select the horse. Look at the Diary card of the horse.
5. Send a photo "as a file" from an iPhone (HEIC). It must show in Cgate.
6. From a Telegram account that is not linked, send a message. The bot
   must give the steps only.

## 6a. Feed from a message (13 Dec 2026, built)

The owner asked to record feed from the bot: "1 large bale fed to
[a field]". It is a fixed format, with no AI.

    fed <how much> <unit> [of <feed>] [to] <field>

Examples: `fed 1 large bale top field`, `fed 2 small bales of haylage to
top field`, `fed 3 bags of hard feed top field`.

| Part | Rule |
|---|---|
| Start | The message starts with "fed" or "feed". Other text is a note, as before. |
| How much | A number (2, 0.5, 1.5) or a word (a, one to ten, half). |
| Unit | Small bale, large bale, round bale, large square bale, bag, kg, tonne. "Bale" alone: the bot asks the size. |
| Feed | Hay, haylage, hard feed, supplements. A bale with no feed is hay. A bag, kg or tonne with no feed: the bot asks. |
| Field | The name of a location of the yard, or part of it. If more than one location matches, the bot shows buttons. The names come from the yard's locations. No name is in the code. |

The bot shows what it read, with **Save**, **Change the feed** and
**Cancel**. Save makes a feed out record (`billing.FeedOut`) for today,
the same record as the Feed out form. The note of the record says who
sent it. **Undo** deletes it, for 24 hours.

Rules:

- Role: Full on Feed, the same as the Feed out form. The role is read
  again at Save and at Undo.
- Cost: from the price of the latest delivery, as in the form. No yard
  cost is made.
- A message never recharges owners. To recharge, use the form in Cgate.
- Undo stops if somebody changed the record in Cgate so that it has
  charges.

Code: `messaging/feed.py`, `billing/feed.py` (the cost rule, shared with
the form), tests in `messaging/tests/test_feed.py`.

## 6b. Notifications and short commands (13 Dec 2026, built)

### Notifications in the chat

- The Telegram chat is one more place for the "On your phone" channel.
  No new topics and no new times: the same topics, the same quiet hours
  and the same hour of the daily summary as web push.
- Each person sets it on the Telegram account page: "Notifications in
  Telegram". It is off at first.
- A message has the title, the text and an "Open in Cgate" button. The
  button shows only when `SITE_URL` starts with `https://`.
- It works with web push off. A person with a phone and a chat gets both.
- Code: `messaging/notify.py`, called from `notifications/tasks.py`.

### Short commands

Fixed formats, no AI. The first word selects the command.

| Message | What it does | Role |
|---|---|---|
| `where bella` | Field, owner and last diary note. Up to 3 horses. | Horses: view |
| `due` | The work that is due, first 10 rows, as in the daily summary. | Each row by its own role |
| `field top field` | The horses in the field and the last feed. | Locations: view (horses and feed lines by their roles) |
| `weight bella 520` | A weight record. Confirm with Save. 20 to 1500 kg. | Health: full |
| `move bella to top field` | Moves the horse today. Same owner and rate. Confirm with Save. | Horses: full |
| `fed yesterday 1 large bale top field` | Feed out with the date of yesterday. | Feed: full |
| `fed today` | The list of feed given out today. | Feed: view |
| A PDF or Word file | A document for the horse (type: Other). The caption is the title. | As for a photo |

Rules:

- Weight, move and document have Undo for 24 hours. Undo of a move puts
  the horse back only if it did not move again.
- A move from the chat is made by the linked person: the history has
  their name, and they do not get the notification of their own move.
- A short message (6 words or less) that fits no format gets the list of
  formats. A longer message is a note, as before.
- The role is read again at Save and at Undo.

Code: `messaging/commands.py`, tests in `messaging/tests/test_commands.py`
and `messaging/tests/test_notify.py`.

Not built (each needs a decision): training done, farrier done and
worming done from a message (they can make charges to owners); video
(no video storage); voice notes (need speech-to-text, which is AI).

## 7. Next stages (not built, each is a decision)

| Stage | What | Note |
|---|---|---|
| 2 | AI reads free text and voice notes, and suggests the horse and the record ("Bella lame near fore" becomes a draft injury). The person confirms with a button. | Needs an AI provider and a cost decision. |
| 3 | Mark work as done (training, farrier, worming). Move and "where is Bella?" are built, see 6b. | These can make charges to owners. Each needs its own rule. |
| 4 | WhatsApp, with the same `capture` layer and a new adapter. | Needs Meta business verification (1 to 3 weeks) and has a cost for each reply after the free amount. See roadmap item 2.7. |
| - | A yard group chat. | Only after a decision on who can see what. |
