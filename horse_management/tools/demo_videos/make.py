#!/usr/bin/env python
"""Make the demo videos (README.md in this folder).

    python tools/demo_videos/make.py                 every video
    python tools/demo_videos/make.py horses office   some of them
    python tools/demo_videos/make.py --dry horses    a quick check: pictures, no video

Run it from the folder of manage.py, with the Python that has the app's
packages. It needs ffmpeg, Xvfb and Node with Playwright (e2e/package.json).

What it does:

1. It makes a new SQLite database in a throwaway folder and puts the demo
   yard in it (seed_demo.py). No real data is in it.
2. It starts a screen that only this run uses (Xvfb).
3. For each video it copies the database, so each video starts from the
   same yard, starts the app on a free port of this computer, records the
   scene (record.js), draws the labels (art.js) and makes the files
   (finish.py) in the out folder.

It never uses the database, file store or email service of the settings
on this computer: it uses the safe settings of the browser tests
(e2e/run.py, safe_environment).
"""

import argparse
import os
import shutil
import subprocess  # nosec B404 - starts manage.py, node, Xvfb and ffmpeg with fixed arguments
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent.parent
sys.path.insert(0, str(APP / 'e2e'))
import run as e2e  # noqa: E402  (the browser tests' runner: safe settings and the app on a port)

SCENES = ('horses', 'locations', 'arrival', 'health', 'training', 'office', 'charges')
# The screen: the page is 1440 x 900 at 2x, with the browser's bar above it
# and room below it for the bubble that shows a link's address.
SCREEN = '2880x2160x24'


def make_yard(work):
    """A new database with the demo yard. Returns its folder."""
    folder = work / 'yard'
    folder.mkdir(parents=True)
    env = e2e.safe_environment(folder)
    env['DEMO_YARD'] = '1'
    log = work / 'seed.log'
    if e2e.manage(['migrate', '--noinput'], env, log):
        raise SystemExit(f'The migrations failed. See {log}')
    with open(HERE / 'seed_demo.py', 'rb') as seed:
        if e2e.manage(['shell'], env, log, stdin=seed):
            raise SystemExit(f'The demo yard was not made. See {log}')
    return folder


def free_display():
    for number in range(99, 140):
        if not Path(f'/tmp/.X{number}-lock').exists():  # nosec B108 - Xvfb always writes its lock here; this only reads it
            return f':{number}'
    raise SystemExit('No free screen number for Xvfb.')


def node(arguments, env):
    return subprocess.run(['node', *arguments], cwd=HERE, env=env, check=False).returncode  # nosec B603 B607 - fixed program


def main():
    parser = argparse.ArgumentParser(description='Make the demo videos.')
    parser.add_argument('scenes', nargs='*', help=f'Some of: {", ".join(SCENES)}. Default: all.')
    parser.add_argument('--out', default=str(APP / 'tools' / 'demo_videos' / 'out'), help='The folder for the videos.')
    parser.add_argument('--work', help='A folder for the work files (kept). Default: a throwaway folder.')
    parser.add_argument('--dry', action='store_true', help='Take a picture at each label instead of a video.')
    args = parser.parse_args()
    scenes = args.scenes or list(SCENES)
    unknown = [s for s in scenes if s not in SCENES]
    if unknown:
        parser.error(f'Not a scene: {", ".join(unknown)}')
    for tool in ('node', 'ffmpeg') + (() if args.dry else ('Xvfb',)):
        if not shutil.which(tool):
            raise SystemExit(f'{tool} is not installed. See README.md.')

    work = Path(args.work) if args.work else Path(tempfile.mkdtemp(prefix='demo-videos-'))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f'Work folder: {work}')
    yard = make_yard(work)

    screen = None
    env = dict(os.environ)
    if not args.dry:
        display = free_display()
        screen = subprocess.Popen(['Xvfb', display, '-screen', '0', SCREEN, '-nolisten', 'tcp'],  # nosec B603 B607
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        env['DISPLAY'] = display

    failed = []
    try:
        for scene in scenes:
            folder = work / scene
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True)
            shutil.copy(yard / 'db.sqlite3', folder / 'db.sqlite3')
            print(f'── {scene}', flush=True)
            with e2e.App(folder) as app:
                url = f'http://127.0.0.1:{app.port}'
                code = node(['record.js', scene, url, str(folder)] + (['--dry'] if args.dry else []), env)
                errors = app.server_errors()
            if code or errors:
                print(f'{scene}: the recording failed' + (': ' + '; '.join(errors) if errors else '.'))
                failed.append(scene)
                continue
            if args.dry:
                print(f'{scene}: pictures in {folder / "steps"}')
                continue
            if node(['art.js', str(folder)], env):
                failed.append(scene)
                continue
            done = subprocess.run([sys.executable, str(HERE / 'finish.py'), str(folder), str(out), scene],  # nosec B603
                                  check=False)
            if done.returncode:
                failed.append(scene)
            else:
                (folder / 'raw.mkv').unlink(missing_ok=True)
    finally:
        if screen:
            screen.terminate()
            screen.wait()
        if not args.work and not failed:
            shutil.rmtree(work, ignore_errors=True)

    if failed:
        raise SystemExit(f'Failed: {", ".join(failed)}. The work files are in {work}.')
    print(f'Done: {len(scenes)} in {out}')


if __name__ == '__main__':
    main()
