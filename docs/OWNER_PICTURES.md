# Owner pictures

**Status:** Built (December 2026).

Each owner has a round picture beside their name. It makes the owner list easier to read: a person finds an owner by the picture, not only by the name.

## What the picture is

The app shows the first of these that the owner has:

| Order | Picture | When |
|---|---|---|
| 1 | The picture or logo that the yard added | Always, when there is one. |
| 2 | The racing colours: the jacket and cap in a light circle | Racing is on for the yard, and the owner has colours. |
| 3 | The first letter of the name, on the colour of that letter | All other owners. |

The first letter is the first letter of the first name. The app does not use a title (Mr, Mrs, Ms, Miss, Dr and others) or "The". Examples: "Mrs Sophie Ashdown" gives **S**, "The Bramble Partnership" gives **B**.

Each letter always has the same colour. All owners whose name starts with "M" have the same circle. There are 13 colours: A and N have the first colour, B and O the second, and so on. A name that starts with a digit has grey. White text on each colour has a contrast of 4.5:1 or more.

## Where it shows

- The owner list: each row (32 px) and each card on a phone (40 px). The rows are a little taller than before.
- The preview beside the owner list, and the Owner tab of the invoice preview.
- The owner page, beside the name. A person with full access to Owners selects it to open a menu: the picture or logo, and the racing colours (when racing is on for the yard).

## Add or change a picture

1. Open the owner page.
2. Select the picture beside the name. Then select **Add a profile picture** or **Change the profile picture**. The picture form opens in the side pop-out. (The full page is at `/owners/<id>/picture/`.)
3. Select **Add a picture or logo** and select a file. The circle shows the file before you save it.
4. Select **Save picture**.

An owner with a picture and racing colours has **Show beside the name** in the menu. It chooses which one shows (`Owner.colours_as_picture`). A new picture always shows.

To go back to the colours or the letter, select **Remove**.

Files: JPEG, PNG, WebP or iPhone (HEIC) pictures, up to 5 MB.

## What the app keeps

The app does not keep the file that you upload. It keeps a square JPEG of 320 x 320 px (`core.images.make_owner_picture`):

- A photo (sides near the same length) is cut to fill the square.
- A logo of another shape (for example, a wide name) is made smaller to fit inside the circle, on white. No part of it is cut off.
- A see-through part becomes white.
- The JPEG has no EXIF data (no place, no camera).

The file is in the yard's folder: `org/<yard>/owners/pictures/`. Each new picture has a new name, and the old file is deleted.

## Access

- Full access to Owners: add, change and remove a picture.
- View access to Owners or to Invoices: see the picture. The media view (`SERVE_MEDIA`) gives the file only to these people, and only in the yard of the file.

## Personal data

A picture can be a photo of a person, so:

- **Erase** (and the retention job) deletes the picture and its file.
- Deleting an owner deletes the file.
- The export of an owner's data has the picture as `picture.jpg`.
- The record history of the owner does not keep the picture.

See [`DATA_RETENTION.md`](DATA_RETENTION.md).

## Code

| Part | File |
|---|---|
| The rules: which picture, the letter, the colour | `core/owner_pictures.py` |
| The tag `{% owner_picture owner 'sm' %}` | `core/templatetags/owner_pictures.py`, `templates/includes/_owner_picture.html` |
| The colours circle | `racing/silks.py`, `token_svg` |
| The form and the view | `core/forms.py` (`OwnerPictureForm`), `core/views/owner_picture.py`, `templates/owners/partials/_picture_form.html` |
| Styles | `static/css/input.css`, `.owner-picture` (the size and shape are Tailwind utilities in `includes/_owner_picture.html`; the letter colour is a style attribute) |
| Tests | `core/tests/test_owner_pictures.py` |

The owner list, the owner page and the preview load the racing colours with the owners (`select_related`), so the pictures ask no more database queries.
