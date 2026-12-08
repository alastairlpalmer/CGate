"""Make the quick versions of the videos, for the Home page (README.md).

    python quick.py <out folder>

For each video in marketing/content.py VIDEOS, it reads <out folder>/<name>.mp4 and <name>.vtt
(from make.py), keeps only the steps named here, joins them with a short
cross-fade, plays them faster, and writes:

    <out folder>/quick/<name>.mp4    H.264
    <out folder>/quick/<name>.webm   VP9

Each is 11 to 16 seconds. The steps are found by their labels in the
captions file, so a new render keeps the same cuts. The Home page uses
the full video's poster (static/marketing/videos/<name>.jpg).
"""

import re
import subprocess  # nosec B404 - runs ffmpeg with fixed arguments
import sys
from pathlib import Path

# The cuts are in the site's own list of videos (marketing/content.py,
# VIDEOS "quick"), next to the words the Home page shows with them.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from marketing.content import VIDEOS  # noqa: E402

FPS = 30
FADE = 0.3  # seconds of cross-fade between two steps

_CUE = re.compile(r'^(\d+):(\d\d):(\d\d)\.(\d{3}) --> (\d+):(\d\d):(\d\d)\.(\d{3})$')


def cues(path):
    """{label: (start, end)} from a captions file, in seconds."""
    lines = path.read_text(encoding='utf-8').splitlines()
    found = {}
    for number, line in enumerate(lines):
        times = _CUE.match(line.strip())
        if times and number + 1 < len(lines):
            h1, m1, s1, ms1, h2, m2, s2, ms2 = (int(part) for part in times.groups())
            found[lines[number + 1].strip()] = (h1 * 3600 + m1 * 60 + s1 + ms1 / 1000,
                                                h2 * 3600 + m2 * 60 + s2 + ms2 / 1000)
    return found


def make(out, name, speed, labels):
    steps = cues(out / f'{name}.vtt')
    missing = [label for label in labels if label not in steps]
    if missing:
        sys.exit(f'{name}: no step called {missing} in {name}.vtt')
    parts, lengths = [], []
    for index, label in enumerate(labels):
        start, end = steps[label]
        parts.append(f'[0:v]trim=start={start:.3f}:end={end:.3f},setpts=(PTS-STARTPTS)/{speed},fps={FPS}[v{index}]')
        lengths.append((end - start) / speed)
    # Join the steps: each cross-fade starts FADE seconds before the end of
    # what is joined so far.
    last, total = 'v0', lengths[0]
    for index in range(1, len(labels)):
        parts.append(f'[{last}][v{index}]xfade=transition=fade:duration={FADE}:offset={total - FADE:.3f}[x{index}]')
        last, total = f'x{index}', total + lengths[index] - FADE
    graph = ';'.join(parts)
    folder = out / 'quick'
    folder.mkdir(exist_ok=True)
    common = ['ffmpeg', '-v', 'error', '-y', '-i', str(out / f'{name}.mp4'), '-filter_complex', graph,
              '-map', f'[{last}]', '-an']
    subprocess.run(common + ['-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-pix_fmt', 'yuv420p',  # nosec B603
                             '-movflags', '+faststart', str(folder / f'{name}.mp4')], check=True)
    # yuv420p for both: the cross-fade gives 4:4:4, which most phones cannot
    # decode, and a browser that picks the WebM does not try the MP4 then.
    subprocess.run(common + ['-c:v', 'libvpx-vp9', '-crf', '38', '-b:v', '0', '-row-mt', '1', '-pix_fmt', 'yuv420p',  # nosec B603
                             str(folder / f'{name}.webm')], check=True)
    sizes = ', '.join(f'{(folder / f"{name}.{kind}").stat().st_size / 1e6:.1f} MB {kind}' for kind in ('mp4', 'webm'))
    print(f'{name}: {total:.1f} s, {sizes}')


def main(out):
    for video in VIDEOS:
        speed, labels = video['quick']
        make(out, video['key'], speed, labels)
    print('\nCopy out/quick/ to the "quick" folder under MARKETING_VIDEO_URL.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
