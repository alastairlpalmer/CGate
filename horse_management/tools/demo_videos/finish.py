"""Make the finished video from a recording (tools/demo_videos/README.md).

    python finish.py <folder> <out folder> <name>

It reads, in <folder>: raw.mkv (record.js), log.json (record.js) and art/
(art.js). For each frame it puts the recording on the background
(the whole frame since finding 29), zooms where log.json says, and shows the label of the moment.
It writes, in <out folder>:

    <name>.mp4   H.264, for every browser
    <name>.webm  VP9, a smaller copy for the browsers that play it
    <name>.jpg   the poster: the picture before the video plays
    <name>.vtt   the labels as captions

It needs Pillow and ffmpeg only.
"""

import json
import math
import subprocess  # nosec B404 - runs ffmpeg with fixed arguments
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

# record.js: 1152 x 720 CSS pixels at 2x. The app fills the whole frame
# (art.js LAYOUT), so it shows about 50% larger than in a window.
RAW_W, RAW_H = 2304, 1440
FPS = 30
ZOOM_TIME = 0.8          # seconds for a zoom in or out
LABEL_FADE = 0.3         # seconds for a label to come in or go
POSTER_AFTER = 1.6       # the poster is this long after the second label


def ease(t):
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def zoom_plan(log):
    """The crop of the recording, as (middle x, middle y, width), from time to time."""
    full = (RAW_W / 2, RAW_H / 2, RAW_W)
    plan = [(0.0, full)]
    for entry in log:
        if entry['type'] != 'zoom':
            continue
        if not entry.get('box'):
            plan.append((entry['t'] / 1000, full))
            continue
        b, scale = entry['box'], entry.get('scale', 1.5)
        width = RAW_W / scale
        height = width * RAW_H / RAW_W
        # The middle of the box, kept far enough in that the crop stays on the recording.
        x = min(max((b['x'] + b['width'] / 2) * 2, width / 2), RAW_W - width / 2)
        y = min(max((b['y'] + b['height'] / 2) * 2, height / 2), RAW_H - height / 2)
        plan.append((entry['t'] / 1000, (x, y, width)))
    return plan


def crop_at(plan, t):
    """Where to crop at time t: each change eases over ZOOM_TIME."""
    current = plan[0][1]
    for start, target in plan[1:]:
        if t < start:
            break
        k = ease((t - start) / ZOOM_TIME)
        # The width changes on a log scale, so a zoom feels even.
        width = math.exp(math.log(current[2]) + (math.log(target[2]) - math.log(current[2])) * k)
        current = (current[0] + (target[0] - current[0]) * k, current[1] + (target[1] - current[1]) * k, width)
    x, y, width = current
    width = min(width, RAW_W)
    height = width * RAW_H / RAW_W
    # Half way through a zoom out, the middle can still be near an edge:
    # keep the crop on the recording.
    x = min(max(x, width / 2), RAW_W - width / 2)
    y = min(max(y, height / 2), RAW_H - height / 2)
    return (x - width / 2, y - height / 2, x + width / 2, y + height / 2)


def label_at(labels, t, end):
    """The label at time t, and how much of it shows (0 to 1)."""
    for number, label in enumerate(labels):
        start = label['t'] / 1000
        stop = labels[number + 1]['t'] / 1000 if number + 1 < len(labels) else end
        if start <= t < stop:
            fade = min(1.0, (t - start) / LABEL_FADE, (stop - t) / LABEL_FADE if number + 1 < len(labels) else 1.0)
            return number, max(0.0, fade)
    return None, 0.0


def window_mask(width, height, radius):
    """The app's part of the frame: round corners at the foot, if any."""
    mask = Image.new('L', (width, height), 255)
    if radius <= 0:
        return mask
    corner = Image.new('L', (radius * 2, radius * 2), 0)
    ImageDraw.Draw(corner).pieslice((0, 0, radius * 2 - 1, radius * 2 - 1), 0, 360, fill=255)
    for x, box in ((0, (0, radius, radius, radius * 2)), (width - radius, (radius, radius, radius * 2, radius * 2))):
        mask.paste(Image.new('L', (radius, radius), 0), (x, height - radius))
        mask.paste(corner.crop(box), (x, height - radius))
    return mask


def ffmpeg(arguments, **kwargs):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', *arguments], **kwargs)  # nosec B603 - fixed program


def main(folder, out, name):
    folder, out = Path(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log = json.loads((folder / 'log.json').read_text())['log']
    art = json.loads((folder / 'art' / 'art.json').read_text())
    layout, w = art['layout'], art['layout']['window']
    background = Image.open(folder / 'art' / 'background.png').convert('RGB')
    labels = [{**label, 'image': Image.open(folder / 'art' / label['file']).convert('RGBA')} for label in art['labels']]
    end = next(e['t'] for e in log if e['type'] == 'end') / 1000
    plan = zoom_plan(log)
    size = (w['width'], w['content'])
    place = (w['x'], w['y'] + w['bar'])
    mask = window_mask(*size, w['radius'])
    poster_time = (labels[1]['t'] / 1000 if len(labels) > 1 else 0) + POSTER_AFTER

    reader = ffmpeg(['-i', str(folder / 'raw.mkv'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    mp4 = out / f'{name}.mp4'
    total = None
    # The first pass makes a near-lossless master; the files come from it.
    master = folder / 'master.mkv'
    writer = ffmpeg(['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f"{layout['width']}x{layout['height']}", '-r', str(FPS),
                     '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-pix_fmt', 'yuv444p', str(master)],
                    stdin=subprocess.PIPE)
    frame_bytes = RAW_W * RAW_H * 3
    number = 0
    while True:
        chunk = reader.stdout.read(frame_bytes)
        if len(chunk) < frame_bytes:
            break
        t = number / FPS
        raw = Image.frombuffer('RGB', (RAW_W, RAW_H), chunk, 'raw', 'RGB', 0, 1)
        canvas = background.copy()
        app = raw.resize(size, Image.Resampling.LANCZOS, box=crop_at(plan, t), reducing_gap=2.0)
        canvas.paste(app, place, mask)
        which, shown = label_at(labels, t, end)
        if which is not None and shown > 0:
            pill = labels[which]['image']
            if shown < 1:
                pill = pill.copy()
                pill.putalpha(ImageChops.multiply(pill.getchannel('A'), Image.new('L', pill.size, round(255 * shown))))
            canvas.paste(pill, (round(layout['width'] / 2 - pill.width / 2), round(layout['labelY'] - pill.height / 2)), pill)
        if abs(t - poster_time) < 0.5 / FPS:
            canvas.save(out / f'{name}.jpg', quality=86, optimize=True, progressive=True)
        writer.stdin.write(canvas.tobytes())
        number += 1
        if number % 150 == 0:
            print(f'  {name}: {number / FPS:.0f} s', flush=True)
    writer.stdin.close()
    writer.wait()
    reader.wait()
    total = number / FPS

    fades = f'fade=t=in:st=0:d=0.4,fade=t=out:st={max(0.0, total - 0.6):.2f}:d=0.6'
    ffmpeg(['-i', str(master), '-vf', fades, '-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-tune', 'animation',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', str(mp4)]).wait()
    ffmpeg(['-i', str(master), '-vf', fades, '-c:v', 'libvpx-vp9', '-crf', '38', '-b:v', '0', '-row-mt', '1',
            '-deadline', 'good', '-cpu-used', '2', '-pix_fmt', 'yuv420p', '-an', str(out / f'{name}.webm')]).wait()

    def stamp(seconds):
        return f'{int(seconds // 3600):02d}:{int(seconds % 3600 // 60):02d}:{seconds % 60:06.3f}'

    cues = ['WEBVTT', '']
    for index, label in enumerate(labels):
        start = label['t'] / 1000
        stop = labels[index + 1]['t'] / 1000 if index + 1 < len(labels) else total
        cues += [str(index + 1), f'{stamp(start)} --> {stamp(stop)}', label['text'], '']
    (out / f'{name}.vtt').write_text('\n'.join(cues))
    master.unlink()
    sizes = ', '.join(f"{p.suffix[1:]} {p.stat().st_size / 1e6:.1f} MB" for p in (mp4, out / f'{name}.webm'))
    print(f'{name}: {total:.1f} s, {sizes}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
