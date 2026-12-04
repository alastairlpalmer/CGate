"""Make the files that the browser tests upload.

    python e2e/make_assets.py <folder>

The files are not in the repository: the two large ones are 7 MB and 14 MB.
Each file is made from a fixed seed, so each run gives the same picture.

A picture is one colour with noise on it. Noise gives a file with the size
of a photo from a phone, and it gets smaller when the browser makes the
photo smaller, as a real photo does. Flat noise (each value as likely as
each other) does not: a 12 megapixel photo of flat noise is still more
than 2 MB at half the size, and a test of "the browser made it smaller"
fails for the wrong reason.

| File | What the tests use it for |
|---|---|
| ``big.jpg`` | A photo from a phone camera: 12 megapixels, more than the 5 MB limit of the server. The browser must make it smaller. |
| ``huge.png`` | A PNG of 14 MB. |
| ``small.jpg``, ``day2.jpg``, ``day5.jpg`` | Photos that need no change. |
| ``many1.jpg`` to ``many8.jpg`` | Eight different photos for one upload. |
| ``shot.png`` | A small PNG, like a screenshot. |
| ``notphoto.jpg`` | Text with the name of a photo. The server must refuse it. |
"""

import random
import sys
from pathlib import Path

from PIL import Image, ImageChops

MB = 1024 * 1024


def bell(seed, size):
    """One channel of noise around the middle grey. It is the mean of four
    images of flat noise, so most values are near the middle."""
    numbers = random.Random(seed)

    def flat():
        return Image.frombytes('L', size, numbers.randbytes(size[0] * size[1]))

    return ImageChops.add(ImageChops.add(flat(), flat(), scale=2), ImageChops.add(flat(), flat(), scale=2), scale=2)


def around(noise, level):
    """Move the noise to ``level`` and make it a little weaker."""
    return noise.point(lambda value: max(0, min(255, round((value - 128) * 0.87) + level)))


def colour(seed, size, base):
    """A picture of the colour ``base`` with noise in each channel."""
    return Image.merge('RGB', [around(bell(seed * 10 + channel, size), level) for channel, level in enumerate(base)])


def grey(seed, size, level):
    """A grey picture with noise."""
    return around(bell(seed, size), level).convert('RGB')


def make(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    colour(1, (4000, 3000), (137, 96, 92)).save(folder / 'big.jpg', quality=90)
    grey(2, (2600, 2600), 110).save(folder / 'huge.png')
    colour(3, (800, 600), (98, 124, 97)).save(folder / 'small.jpg', quality=81)
    colour(4, (1600, 1200), (98, 97, 137)).save(folder / 'day2.jpg', quality=84)
    colour(5, (1600, 1200), (137, 98, 97)).save(folder / 'day5.jpg', quality=84)
    for number in range(1, 9):
        colour(10 + number, (1200, 900), (83, 171, 110)).save(folder / f'many{number}.jpg', quality=81)
    Image.new('RGB', (1200, 800), (58, 90, 64)).save(folder / 'shot.png')
    (folder / 'notphoto.jpg').write_bytes(b'this is not a photo\n' * 50)

    # The tests are about these sizes. A change of the image library that
    # changes them must fail here, and not as a test that passes or fails
    # for the wrong reason.
    sizes = {path.name: path.stat().st_size for path in folder.iterdir()}
    assert 6 * MB < sizes['big.jpg'] < 9 * MB, sizes['big.jpg']
    assert 12 * MB < sizes['huge.png'] < 16 * MB, sizes['huge.png']
    for name in ('small.jpg', 'day2.jpg', 'day5.jpg', 'shot.png', *(f'many{number}.jpg' for number in range(1, 9))):
        assert sizes[name] < 1.5 * MB, (name, sizes[name])
    return sizes


if __name__ == '__main__':
    for name, size in sorted(make(sys.argv[1]).items()):
        print(f'{size:>10,}  {name}')
