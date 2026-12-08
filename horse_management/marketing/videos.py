"""The short films of the app on the feature pages (content.VIDEOS).

tools/demo_videos/ makes each film. These files of each go in
static/marketing/videos/:

    <key>.jpg   the poster: the picture before the film plays
    <key>.vtt   the captions: the words at the foot of the film, with times

The films themselves (<key>.mp4 and <key>.webm, and their quick versions
for Home in quick/) are big, so they are not in the repository. They are at MARKETING_VIDEO_URL (a storage bucket or a
CDN). While it is not set, each page shows the poster only.

The steps beside each film come from its captions file, so the words and
times are always those of the film.
"""

import functools
import re
from pathlib import Path

from django.conf import settings
from django.templatetags.static import static

FOLDER = 'marketing/videos'
_CUE_TIME = re.compile(r'^(\d+):(\d\d):(\d\d)\.(\d{3}) --> (\d+):(\d\d):(\d\d)\.(\d{3})$')


def base_url():
    """Where the films are, without a trailing slash, or '' when they are not on line."""
    return (getattr(settings, 'MARKETING_VIDEO_URL', '') or '').strip().rstrip('/')


def _seconds(hours, minutes, seconds, thousandths):
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(thousandths) / 1000


@functools.lru_cache(maxsize=None)
def chapters(key):
    """The captions of a film: ([(start in seconds, words)], length in seconds).

    A film with no captions file has no steps and no length.
    """
    path = Path(settings.BASE_DIR) / 'static' / FOLDER / f'{key}.vtt'
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except FileNotFoundError:
        return [], 0
    steps, end = [], 0
    for number, line in enumerate(lines):
        times = _CUE_TIME.match(line.strip())
        if times and number + 1 < len(lines):
            steps.append((_seconds(*times.groups()[:4]), lines[number + 1].strip()))
            end = _seconds(*times.groups()[4:])
    return steps, end


def iso_length(seconds):
    """A length as ISO 8601 (PT47S), as search engines read it."""
    whole = max(1, round(seconds))
    minutes, rest = divmod(whole, 60)
    return f'PT{minutes}M{rest}S' if minutes else f'PT{rest}S'


# The codec in the WebM type: a browser that cannot play VP9 then takes the
# MP4. A browser that picks a source and cannot decode it does not try the
# next one, so it must know before it picks.
WEBM_TYPE = 'video/webm; codecs="vp9"'


def film(video):
    """A film of content.VIDEOS with its poster, steps and sources.

    A film marked "soon" (its features are not out) has its poster only:
    no steps, no sources and no search data.
    """
    steps, length = chapters(video['key'])
    url = base_url()
    if video.get('soon'):
        steps, length, url = [], 0, ''
    return {
        **video,
        'poster': static(f'{FOLDER}/{video["key"]}.jpg'),
        # Each step with its time in the film (0:04), shown beside it and used to jump there.
        'steps': [{'start': round(start, 2), 'time': f'{int(start) // 60}:{int(start) % 60:02d}', 'text': text}
                  for start, text in steps],
        'length': length,
        'iso_length': iso_length(length) if length else '',
        'sources': [
            {'src': f'{url}/{video["key"]}.webm', 'type': WEBM_TYPE},
            {'src': f'{url}/{video["key"]}.mp4', 'type': 'video/mp4'},
        ] if url else [],
        # The quick version for Home (tools/demo_videos/quick.py), in quick/.
        'quick_sources': [
            {'src': f'{url}/quick/{video["key"]}.webm', 'type': WEBM_TYPE},
            {'src': f'{url}/quick/{video["key"]}.mp4', 'type': 'video/mp4'},
        ] if url else [],
        'quick_steps': video['quick'][1],
    }


def home_films():
    """The films of "See it working" on Home, in the order of its tabs."""
    from . import content

    by_key = {video['key']: video for video in content.VIDEOS}
    return [film(by_key[key]) for key in content.HOME_VIDEOS]
