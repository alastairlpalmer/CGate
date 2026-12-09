# Demo videos

The demo videos of the app, for the marketing site's feature pages
(`docs/MARKETING_SITE_PLAN.md`, section 5 and decision D7).

Each video does again the actions of a screen recording of the real app in
use. A browser does the steps in an invented demo yard, and the video is
made from that. **No real data is in any video:** every horse, owner,
field, amount and address comes from `seed_demo.py`.

## Make the videos

From the folder of `manage.py`, with the Python that has the app's
packages:

```bash
python tools/demo_videos/make.py                 # all 7, about 6 minutes each
python tools/demo_videos/make.py horses office   # some of them
python tools/demo_videos/make.py --dry locations # a quick check: a picture at each step, no video
```

The videos go to `tools/demo_videos/out/` (not in git). Use `--out` to
choose another folder, and `--work` to keep the work files.

It needs:

- ffmpeg, with libx264 and libvpx-vp9
- Xvfb (a screen that only this run uses)
- Node with Playwright and its Chromium (`e2e/package.json`)
- Pillow (in `requirements.txt`)

Make the videos again when a screen in them changes.

## Put the videos on the site

The feature pages (`/features/yard/`, `/features/manage/`,
`/features/office/`) show the videos. `marketing/content.py` (`VIDEOS`)
says which page shows which video, with its title and words.

1. Look at frames from all of each video for real data (see the rules below).
2. Write the posters and captions into `static/marketing/videos/`, and commit them:

   ```bash
   python tools/demo_videos/publish.py tools/demo_videos/out
   ```

   The page's steps, and their times, come from each `<name>.vtt`.
3. Copy each `<name>.mp4` and `<name>.webm` to the storage folder that
   `MARKETING_VIDEO_URL` names. The videos are too big for git. While
   `MARKETING_VIDEO_URL` is not set, each page shows the poster only.

   The videos are in the Cloudflare R2 bucket `cgate-videos` (decision D14
   in `docs/MARKETING_SITE_PLAN.md`). Put each new set in a new folder
   (`v1`, `v2`, `v3` and so on), because the files are cached for a year:

   ```bash
   npx wrangler r2 object put cgate-videos/v3/horses.mp4 --file out/horses.mp4 --content-type video/mp4 --cache-control "public, max-age=31536000, immutable" --remote
   ```

   Do the same for each `.mp4` and `.webm` (`--content-type video/webm`).
4. Make the short films for Home, and copy them to the `home/` folder
   under the same address (for example `cgate-videos/v3/home/`):

   ```bash
   python tools/demo_videos/quick.py tools/demo_videos/out
   ```

   Home has 4 tabs: Horses, Locations, Finances and Health. Each film keeps
   a few steps of one or more videos, joined with a short fade, and plays
   faster: 10 to 16 seconds. Locations takes in the arrival video, and
   Finances joins the charges and invoice videos. The steps and the speed
   are in `marketing/content.py` (`HOME_FILMS`). Each upload keeps its
   name for a year in browsers (`immutable`), so a changed film needs a new
   name or a new folder.
   Then set `MARKETING_VIDEO_URL` on the Railway **Web** service to
   `https://pub-241ff4861fd04d038bf6fa96c30d5fbf.r2.dev/v3` (the new folder), in the same
   deploy as the new posters and captions.

## The files

| File | What it does |
|---|---|
| `SHOTS.md` | The 7 shot lists, in words. Each comes from one recording. |
| `scenes.js` | The same shot lists, as steps for the browser. |
| `seed_demo.py` | The invented demo yard. It runs only on a new SQLite database with `DEMO_YARD=1`. |
| `make.py` | Makes the database, starts the screen and the app, and runs the next three files for each video. |
| `record.js` | The browser does one scene. ffmpeg records the screen at 2880 × 1800 with no loss. A drawn pointer shows each move and click. |
| `art.js` | Draws the background and one picture for each step label, in the site's fonts. |
| `finish.py` | Puts the recording on the background, zooms where the scene says, shows the labels, and writes the files. |
| `publish.py` | Writes the posters (1280 × 800) and captions into `static/marketing/videos/`. |
| `quick.py` | Makes the 4 short films for the Home page, from steps of the videos. |
| `tile.png` | A plain map tile in place of the real map, so no real place shows. |

## What each video is

- 1920 × 1200, 30 frames a second, no sound, 20 to 50 seconds
- The app fills the frame above the labels. The browser shows the app at
  1152 × 720 at 2x, so its text is large enough to read on a phone
  (finding 29 in `docs/DESIGN_REVIEW.md`). There is no window, bar or grid.
- `<name>.mp4` (H.264, for every browser) and `<name>.webm` (VP9)
- `<name>.jpg`: the poster, the picture before the video plays
- `<name>.vtt`: the step labels as captions

Each file is under 3 MB.

## Change a video

1. Change the steps in `scenes.js`, and the same words in `SHOTS.md`.
2. Run `make.py --dry <name>` and look at the pictures in the work folder.
3. Run `make.py <name>`.

A scene can use `s.label(words)`, `s.click(target)`, `s.point(target)`,
`s.type(target, words)`, `s.choose(select, value)`, `s.scroll(pixels)`,
`s.zoom(target, scale)` and `s.settle()`. The top of `scenes.js` says what each does.

## Rules for real data

- Never record the real app for a video. Do the steps again in the demo yard.
- A screen recording of the real app is for the shot list only. Keep it out
  of git and out of shared links. Delete it when the shot list is done.
- Before a video goes on the site, look at frames from all of it for any
  real name, amount, address or place.
