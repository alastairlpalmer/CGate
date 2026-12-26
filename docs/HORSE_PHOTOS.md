# Photos of horses: which copy shows where

A crop to a fixed shape cut off heads and legs. The rule now: **show the
whole photo wherever there is space for it.** Only small pictures are cropped,
and a person can choose the crop.

| Copy | Shape | Where it shows |
|---|---|---|
| `Horse.photo` | As uploaded | The full-screen viewer, the side panel |
| `Horse.photo_display` | The whole photo, 1280 px at most | The horse page, the door tag page for visitors |
| `Horse.photo_thumb` | A square, 320 px | The round picture beside a name |
| `HorsePhoto.thumb` | The whole photo, 640 px at most | The Timeline, photo grids, owner updates and their emails |

- **Adjust small picture** (under the photo on the horse page, and on the
  message after a new profile picture) moves and zooms the photo in the round
  picture. It saves `photo_frame_x`, `photo_frame_y` and `photo_frame_zoom`
  and makes `photo_thumb` again. `frame_box` in `core/images.py` and
  `frameBox` in `static/js/photo_frame.js` are the same sum: change both.
- A new photo starts with the middle of the photo in the round picture.
- `save()` makes the copies. For photos that came before the copies,
  `core.tasks.refresh_photo_copies` makes them each night. Until then a page
  shows the original photo. `python manage.py generate_thumbnails` makes a
  horse's missing copies at once.
- Photo grids stay square: the tiles line up, and a tap shows the whole photo.
