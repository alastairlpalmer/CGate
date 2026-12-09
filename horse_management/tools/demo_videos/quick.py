"""Make the short films for the Home page (README.md).

    python quick.py <out folder>

For each film in marketing/content.py HOME_FILMS, it reads the full films
it is cut from, <out folder>/<name>.mp4 and <name>.vtt (from make.py),
keeps only the steps named there, in order, joins them with a short
cross-fade, plays them faster, and writes:

    <out folder>/home/<key>.mp4    H.264
    <out folder>/home/<key>.webm   VP9

One Home film can take steps from more than one full film (Locations and
arrivals, Charges and invoices). Each is 10 to 16 seconds. The steps are
found by their labels in the captions files, so a new render keeps the
same cuts. The Home page uses the first full film's poster
(static/marketing/videos/<name>.jpg).
"""

import re
import subprocess  # nosec B404 - runs ffmpeg with fixed arguments
import sys
from pathlib import Path

# The cuts are in the site's own list (marketing/content.py, HOME_FILMS),
# next to the words the Home page shows with them.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from marketing.content import HOME_FILMS  # noqa: E402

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


def make(out, key, speed, parts):
    """One Home film: the steps of "parts" ([(full film, [labels])]) joined in order."""
    inputs, steps = [], []
    for name, labels in parts:
        found = cues(out / f'{name}.vtt')
        missing = [label for label in labels if label not in found]
        if missing:
            sys.exit(f'{key}: no step called {missing} in {name}.vtt')
        if name not in inputs:
            inputs.append(name)
        # Each step: the input it is cut from (-i, in order), with its start and end.
        steps += [(inputs.index(name), found[label]) for label in labels]
    graph_parts, lengths = [], []
    for index, (source, (start, end)) in enumerate(steps):
        graph_parts.append(f'[{source}:v]trim=start={start:.3f}:end={end:.3f},setpts=(PTS-STARTPTS)/{speed},'
                           f'fps={FPS},settb=1/{FPS}[v{index}]')
        lengths.append((end - start) / speed)
    # Join the steps: each cross-fade starts FADE seconds before the end of
    # what is joined so far.
    last, total = 'v0', lengths[0]
    for index in range(1, len(steps)):
        graph_parts.append(f'[{last}][v{index}]xfade=transition=fade:duration={FADE}:offset={total - FADE:.3f}[x{index}]')
        last, total = f'x{index}', total + lengths[index] - FADE
    graph = ';'.join(graph_parts)
    folder = out / 'home'
    folder.mkdir(exist_ok=True)
    sources = [arg for name in inputs for arg in ('-i', str(out / f'{name}.mp4'))]
    common = ['ffmpeg', '-v', 'error', '-y', *sources, '-filter_complex', graph, '-map', f'[{last}]', '-an']
    subprocess.run(common + ['-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-pix_fmt', 'yuv420p',  # nosec B603
                             '-movflags', '+faststart', str(folder / f'{key}.mp4')], check=True)
    # yuv420p for both: the cross-fade gives 4:4:4, which most phones cannot
    # decode, and a browser that picks the WebM does not try the MP4 then.
    subprocess.run(common + ['-c:v', 'libvpx-vp9', '-crf', '38', '-b:v', '0', '-row-mt', '1', '-pix_fmt', 'yuv420p',  # nosec B603
                             str(folder / f'{key}.webm')], check=True)
    sizes = ', '.join(f'{(folder / f"{key}.{kind}").stat().st_size / 1e6:.1f} MB {kind}' for kind in ('mp4', 'webm'))
    print(f'{key}: {total:.1f} s, {sizes}')


def main(out):
    for film in HOME_FILMS:
        make(out, film['key'], film['speed'], film['parts'])
    print('\nCopy out/home/ to the "home" folder under MARKETING_VIDEO_URL.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
