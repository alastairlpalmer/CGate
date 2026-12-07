"""Put the small files of the finished videos on the site (README.md).

    python publish.py <out folder>

For each video in <out folder> (from make.py), it writes into
static/marketing/videos/:

    <name>.jpg   the poster, 1280 x 800, for the feature page
    <name>.vtt   the captions: the feature page's steps come from it

The videos (<name>.mp4, <name>.webm) are too big for git. Copy them to the
folder that MARKETING_VIDEO_URL names (marketing/videos.py).
"""

import shutil
import sys
from pathlib import Path

from PIL import Image

POSTER_SIZE = (1280, 800)
STATIC = Path(__file__).resolve().parents[2] / 'static' / 'marketing' / 'videos'


def main(out):
    STATIC.mkdir(parents=True, exist_ok=True)
    names = sorted(path.stem for path in out.glob('*.mp4'))
    if not names:
        sys.exit(f'No videos in {out}')
    for name in names:
        with Image.open(out / f'{name}.jpg') as poster:
            poster.convert('RGB').resize(POSTER_SIZE, Image.LANCZOS).save(
                STATIC / f'{name}.jpg', quality=80, optimize=True, progressive=True)
        shutil.copyfile(out / f'{name}.vtt', STATIC / f'{name}.vtt')
        print(f'{name}: poster and captions written')
    print('\nNow copy these to the MARKETING_VIDEO_URL folder:')
    for name in names:
        print(f'  {out / name}.mp4\n  {out / name}.webm')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
