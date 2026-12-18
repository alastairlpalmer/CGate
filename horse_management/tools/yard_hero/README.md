# Home page hero: the racing yard in 3D

This folder holds the source of the 3D scene under the headline of the home page
(`templates/marketing/home.html`). The scene is made in code with three.js. It uses no image or model files.

The scene tells one story, left to right, in a 32-second loop: a horse's costs at the yard,
the office (race plan, supplier bill, owner update), then billing (bill split, owner invoices, payment, Xero).
All names and amounts in the scene are sample data.

## Files

| File | What it is |
|---|---|
| `src/yard.js` | Entry. Finds `<canvas data-yard>` and starts the scene. Reads the options from the canvas. |
| `src/scene.js` | Camera, lights, islands, render loop, the "slow machine" stop. |
| `src/story.js` | The cards: when each one shows, where it docks, the dots that fly between sections. |
| `src/ui.js` | How each card and screen is drawn (the same tile style as the Features page). |
| `src/palette.js` | The C-Gate colours and the feature tile colours. Change colours here. |
| `src/style.js` | The clean product style: flat matte colours in place of painted textures, calmer colours (the teals stay the accent), the lawn, gallop and yard colours. `data-style="detail"` turns it off on a test page. |
| `src/brand.js` | EquiTab's horse mark and logo: the EquiTab badge on the cards and on tag 3, and the EquiTab sign on the billing island. The billing island (the part EquiTab does) also has a mint and lime glow round its edge (`sections/billing.js`). |
| `src/sections/` | The office, supplier, billing and racing islands, and the flows. |
| `build.mjs` | Builds `static/marketing/yard/yard.js`. |

## Build

From `horse_management/tools/yard_hero/`:

```bash
npm ci
```

```bash
npm run build
```

The build writes `static/marketing/yard/yard.js` (about 870 KB, 232 KB compressed). It includes three.js. Commit the result.

The deploy does not run this build. This folder has its own `package.json`, so the app's `npm install` does not install three.js or esbuild.

## How the home page uses it

- Only a screen that is at least 1024 px wide and 600 px high, with WebGL 2, gets the scene.
  A small script in the page head adds the `yard-3d` class to `<html>` (the same test is in `static/js/home_yard.js`).
  Phones and tablets do not download it and keep the "Location to horse" demo.
- The page head preloads `yard.js` on a big screen, and `static/js/home_yard.js` adds it as soon as the page is parsed (it does not wait for every image).
- The scene sends its shaders to the GPU first, draws its first frame, and then fades in (0.5 s) and plays the story from the start.
  The shaders are made for the composer's render target (`post.warm()` in `src/post.js`). Made for the screen, they are other programs,
  and the first frame then makes them again, one after the other (this cost about 0.3 to 0.7 s at the start).
  All pictures (the cards, the tags) go to the GPU before the first frame and after each new screen size (`sendTextures`),
  so a card does not make its frame stutter when it first shows.
- The page head also preloads the still picture, so the hero is not empty while the scene loads.
  Until the scene is ready, the page shows the still picture `static/marketing/yard/yard-still.webp`.
- If the scene cannot start (`yard:error`), the still picture stays.
- If the computer is too slow, the scene stops on its current frame (`yard:slow`), so the page stays quick. The Play button starts it again.
  "Too slow" is 4 frames in a row of 400 ms or more (WebGL with no graphics chip), or 90 ms a frame on average after the scene has lowered its quality.
  The first 3 s after the first frame do not count.
- Sharpness: each card is drawn again at the exact number of screen pixels it covers, and sits on whole pixels, so its text is not stretched.
  The scene draws at the screen's pixel ratio, up to 2. When frames are slow, it first turns off the soft shadows in corners (AO),
  then uses a smaller shadow map (4096 to 2048 px), and only then lowers the pixel ratio, because that makes the cards and their text soft.
  It lowers the pixel ratio only when frames stay slow (about 32 ms or more on average), and it goes back up when frames are fast again for 4 s.
- Load speed: in a band there is no AO pass, and the clean style paints no ground textures.
  This halves the work for each frame (about 1,950 draw calls in place of 3,780).
  Horses and people use fewer segments on round parts (`DETAIL` in `util.js`), and their small parts (eyes, buckles, hands) cast no shadow.
  This cuts the triangles drawn in each frame by about 30% and the draw calls to about 1,790, with no visible change. The scene sets performance marks
  `yard:boot`, `yard:build`, `yard:built`, `yard:baked`, `yard:compiled` and `yard:first-frame`, so you can measure the start in the browser's performance panel.
- People who ask for reduced motion get one still moment with cards (23.8 s: bill split and owner invoices). The Play button starts it.

Canvas options on the home page:

| Attribute | Meaning |
|---|---|
| `data-band="1"` | A short, wide canvas under a headline. The islands fill its height and the cards dock in the space at the sides. The cards take turns: on the left, the cost cards are at the top and bottom; on the right, the race plan, owner update and invoices are at the top, and the bill, split, payment and Xero cards are at the bottom, above the page's pause button. A card docks only when the side has room for it; else it stays next to its place in the scene. A clean product look: no tilt-shift blur and no film grain. |
| `data-theme="page"` | A white background with a faint teal dot grid that fades out at the canvas edges, so the canvas has no edge on the white page. |
| `data-hotspots="0"` | The section tags are not buttons. |
| `data-query="0"` | Do not read options from the page address. |

Other options for a test page: `data-t` (start time in seconds), `data-static="1"` (one frozen moment),
`data-labels="0"` (no cards), `data-speed` (story speed, 1 = one loop in 32 s), `data-theme="white"` or `"teal"`.

## The still picture

If the islands change, make the still picture again:

1. Open a test page with a 1920 × 720 canvas (CSS size too; the band shows 0.72 of a 16:9 frame, `BAND` in `src/scene.js`, and the frame keeps 4% room at each side: 1920 / 1.08 × 9/16 × 0.72 = 720) and `data-band="1" data-static="1" data-t="0" data-labels="0" data-theme="page"`, at a pixel ratio of 2.
2. Take a screenshot of the canvas (3840 × 1440).
3. Save it as WebP, quality 80, to `static/marketing/yard/yard-still.webp`. It is drawn at 2x, so it is sharp on high-density laptop screens.
   Also save copies 1920 and 2880 px wide as `yard-still-1920w.webp` and `yard-still-2880w.webp` (the page's srcset).

The still picture must line up with the live scene, because the scene fades in over it.
