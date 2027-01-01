#!/usr/bin/env python
"""Run the browser tests: a real browser on the real app.

    python e2e/run.py                 every test
    python e2e/run.py visit_photos    one test (and the tests it needs)
    python e2e/run.py --list          the names of the tests

Run it from the folder of manage.py, with the Python that has the app's
packages. It needs Node with Playwright (e2e/package.json). README.md in
this folder has the full steps.

What it does:

1. It makes a new SQLite database in a throwaway folder and puts the test
   data in it (the three seeds of tools/qa, then e2e/seed.py).
2. It makes the files that the tests upload (e2e/make_assets.py).
3. For each lane (see LANES) it copies that database, starts the app on a
   free port of this computer, and runs the tests of the lane in order.
   The lanes run at the same time.
4. It prints each check that failed, and one line for each test. The exit
   code is 0 only when each check passed, no test stopped early and the
   app gave no answer of 500.

A run never uses the database, the file store or the email service of the
settings on this computer: see safe_environment().
"""

import argparse
import os
import re
import shutil
import socket
import subprocess  # nosec B404 - the runner starts manage.py and node, with fixed arguments
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent

# The data for the tests, in the order to run them.
SEEDS = ('tools/qa/seed_qa.py', 'tools/qa/mobile_seed.py', 'tools/qa/phone_yard_seed.py', 'e2e/seed.py')

# A lane is a list of tests that share one copy of the database and one
# running app. The tests of a lane run in order. The lanes run at the same
# time, so a test must not need a test of another lane.
# The three lanes take about the same time (160 to 200 seconds each).
LANES = (
    ('injury', ('injury_flow', 'injury_more', 'injury_tile', 'worming_egg_count', 'timeline_links', 'horse_diary')),
    ('visits', ('injury_edge', 'visit_injury_link', 'visit_vaccinations', 'push_settings', 'popup_panel', 'photo_viewer',
                'group_links', 'invoice_livery_banner', 'departure', 'month_end', 'bulk_invoices', 'bulk_owner',
                'owner_filters', 'arrival_dates')),
    ('photos', ('visit_photos', 'record_tiles', 'phone_screens', 'locations_filters', 'horse_popup', 'planner_drag',
                'popup_all_in_panel', 'weak_signal', 'training_day')),
)

# A test that reads what another test made. The other test runs first, in
# the same lane.
NEEDS = {'injury_more': ('injury_flow',)}

# One test must not hold a run for ever. The longest test takes about
# 2 minutes on a slow computer.
TEST_TIMEOUT = 15 * 60

SUMMARY = re.compile(r'^(\d+) of (\d+) checks passed\.$', re.M)


def safe_environment(folder, port=None):
    """The environment for manage.py and for a test.

    Each setting that points at something outside this computer is given
    here, and a setting in the environment wins over the same setting in a
    .env file. So a run cannot use the database, the file store, the email
    service or the task queue of a real yard.
    """
    env = dict(os.environ)
    env.update({
        'DJANGO_SETTINGS_MODULE': 'horse_management.settings',
        'SECRET_KEY': 'browser-tests-only-not-a-real-secret-key',
        'DEBUG': 'True',
        'DATABASE_URL': f'sqlite:///{folder / "db.sqlite3"}',
        'MEDIA_ROOT': str(folder / 'media'),
        'EMAIL_BACKEND': 'django.core.mail.backends.console.EmailBackend',
        'CACHE_URL': 'locmemcache://',
        'CELERY_BROKER_URL': 'memory://',
        'BACKUP_ENABLED': 'False',
        # A notification to a phone is made and not sent: no push service.
        'WEB_PUSH_DRY_RUN': 'True',
        # No file store, no error reports, no analytics, no accounts
        # package, no sign-in with Google, no heartbeat.
        'MEDIA_S3_BUCKET': '', 'MEDIA_S3_ACCESS_KEY': '', 'MEDIA_S3_SECRET_KEY': '', 'MEDIA_S3_ENDPOINT': '',
        'SENTRY_DSN': '', 'POSTHOG_API_KEY': '', 'XERO_CLIENT_ID': '', 'XERO_CLIENT_SECRET': '',
        'GOOGLE_OAUTH_CLIENT_ID': '', 'GOOGLE_OAUTH_CLIENT_SECRET': '', 'CRON_HEARTBEAT_URL': '',
        # What the tests need from the app.
        'QA_NO_TOOLBAR': '1',
        'MFA_REQUIRED_FOR_ADMINS': 'False',
        'AXES_ENABLED': 'False',
        'TRAINING_ENABLED': 'True',
        'LOCATION_MAPS_ENABLED': 'True',
        # The app counts days in London time. The tests count them in the
        # time of the computer, so the two must be the same.
        'TZ': 'Europe/London',
        'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONUNBUFFERED': '1',
    })
    if port:
        env['E2E_BASE'] = f'http://127.0.0.1:{port}'
    return env


def manage(arguments, env, log, stdin=None):
    """Run one manage.py command. Its output goes to ``log``."""
    with open(log, 'ab') as out:
        return subprocess.run(  # nosec B603 - fixed arguments, no shell
            [sys.executable, 'manage.py', *arguments], cwd=APP, env=env, stdin=stdin, stdout=out, stderr=out, check=False,
        ).returncode


def make_template(work):
    """A new database with the test data, and the files to upload.
    Returns the folder of the database."""
    folder = work / 'template'
    folder.mkdir(parents=True)
    env = safe_environment(folder)
    log = work / 'seed.log'
    if manage(['migrate', '--noinput'], env, log):
        raise SystemExit(f'The migrations failed. See {log}')
    for seed in SEEDS:
        with open(APP / seed, 'rb') as source:
            if manage(['shell'], env, log, stdin=source):
                raise SystemExit(f'The seed {seed} failed. See {log}')
    made = subprocess.run(  # nosec B603 - fixed arguments, no shell
        [sys.executable, str(HERE / 'make_assets.py'), str(work / 'assets')], cwd=APP, capture_output=True, check=False,
    )
    if made.returncode:
        raise SystemExit('The files to upload were not made:\n' + made.stderr.decode(errors='replace'))
    return folder


def free_port():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


class App:
    """The app on a port of this computer, with its own database."""

    def __init__(self, folder):
        self.folder = folder
        self.port = free_port()
        self.env = safe_environment(folder, self.port)
        self.log = folder / 'server.log'
        self.process = None

    def __enter__(self):
        self.out = open(self.log, 'wb')
        self.process = subprocess.Popen(  # nosec B603 - fixed arguments, no shell
            [sys.executable, 'manage.py', 'runserver', f'127.0.0.1:{self.port}', '--noreload'],
            cwd=APP, env=self.env, stdout=self.out, stderr=subprocess.STDOUT,
        )
        url = f'http://127.0.0.1:{self.port}/accounts/login/'
        for _ in range(120):
            if self.process.poll() is not None:
                break
            try:
                with urllib.request.urlopen(url, timeout=5) as answer:  # nosec B310 - a fixed http address of this computer
                    if answer.status == 200:
                        return self
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(0.5)
        self.__exit__(None, None, None)
        raise RuntimeError(f'The app did not start. See {self.log}')

    def __exit__(self, *exc):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.out.close()

    def server_errors(self):
        """The lines of the app's log for an answer of 500 or more."""
        text = self.log.read_text(errors='replace')
        return re.findall(r'^.*" 5\d\d \d+.*$', text, re.M)


@dataclass
class Result:
    test: str
    lane: str
    attempt: int = 1
    passed: int = 0
    total: int = 0
    seconds: float = 0.0
    exit_code: int = 0
    failures: list = field(default_factory=list)
    problem: str = ''
    log: Path = None

    @property
    def ok(self):
        return not self.problem and self.exit_code == 0 and self.total > 0 and self.passed == self.total


def first_error(output):
    """The line of a test's output that names the error, or its last line."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    named = next((line for line in lines if re.search(r'Error\b', line)), None)
    return (named or (lines[-1] if lines else 'no output'))[:200]


def run_test(test, lane, app, work, attempt):
    """Run one test file with Node. Returns its Result."""
    shots = work / 'shots'
    shots.mkdir(exist_ok=True)
    log = work / 'logs' / (f'{test}.log' if attempt == 1 else f'{test}.run{attempt}.log')
    log.parent.mkdir(exist_ok=True)
    env = dict(app.env, E2E_OUT=str(shots), E2E_ASSETS=str(work / 'assets'), E2E_PYTHON=sys.executable)
    result = Result(test=test, lane=lane, attempt=attempt, log=log)
    started = time.monotonic()
    try:
        done = subprocess.run(  # nosec B603 B607 - fixed arguments, no shell; node is the one on the PATH
            ['node', str(HERE / 'tests' / f'{test}.js')], cwd=HERE, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TEST_TIMEOUT, check=False,
        )
        output, result.exit_code = done.stdout.decode(errors='replace'), done.returncode
    except subprocess.TimeoutExpired as late:
        output = (late.stdout or b'').decode(errors='replace')
        result.problem = f'no end after {TEST_TIMEOUT // 60} minutes'
    result.seconds = time.monotonic() - started
    log.write_text(output)
    result.failures = [line for line in output.splitlines() if line.startswith('FAIL ')]
    counted = SUMMARY.search(output)
    if counted:
        result.passed, result.total = int(counted.group(1)), int(counted.group(2))
    if not result.problem and (not counted or result.exit_code not in (0, 1)):
        # The test stopped before its end: an error in the script, or a
        # wait for a thing that did not come.
        result.problem = 'stopped early: ' + first_error(output)
    return result


def run_lane(name, tests, template, work, retries):
    """Run the tests of one lane, on a new copy of the database. When a
    test fails, run the lane again from a new copy, ``retries`` times.
    Returns the results of each attempt: the last attempt is the last."""
    attempts = []
    for attempt in range(1, retries + 2):
        folder = work / (f'lane-{name}' if attempt == 1 else f'lane-{name}-run{attempt}')
        folder.mkdir()
        shutil.copy(template / 'db.sqlite3', folder / 'db.sqlite3')
        (folder / 'media').mkdir()
        results = []
        try:
            with App(folder) as app:
                for test in tests:
                    result = run_test(test, name, app, work, attempt)
                    results.append(result)
                    print(f'  {"ok  " if result.ok else "FAIL"} {test}: {result.passed} of {result.total} checks, '
                          f'{result.seconds:.0f} s' + (f' (run {attempt})' if attempt > 1 else ''), flush=True)
            errors = app.server_errors()
            if errors:
                results.append(Result(
                    test=f'the app of lane {name}', lane=name, attempt=attempt, log=app.log,
                    problem=f'{len(errors)} answer(s) of 500: {errors[0][:200]}',
                ))
        except RuntimeError as error:
            results.append(Result(test=f'the app of lane {name}', lane=name, attempt=attempt, problem=str(error)))
        attempts.append(results)
        if all(result.ok for result in results):
            break
    return attempts


def choose(names):
    """The lanes with only the tests that were asked for, and the tests
    that they need."""
    known = [test for _, tests in LANES for test in tests]
    for name in names:
        if name not in known:
            raise SystemExit(f'No test has the name {name}. The tests are: {", ".join(known)}')
    wanted = set(names) if names else set(known)
    for name in list(wanted):
        wanted.update(NEEDS.get(name, ()))
    return [(lane, [test for test in tests if test in wanted]) for lane, tests in LANES if wanted & set(tests)]


def write_job_summary(last, unstable, seconds):
    """In GitHub Actions, put a table on the page of the run: a test that
    was not stable shows there, and not only in the log of a job that
    passed."""
    path = os.environ.get('GITHUB_STEP_SUMMARY')
    if not path:
        return
    lines = ['### Browser tests', '', '| Test | Checks | Time | Result |', '|---|---|---|---|']
    for result in last:
        if result.ok:
            state = 'not stable: failed, then passed' if result.test in unstable else 'passed'
        else:
            state = 'FAILED' + (f': {result.problem}' if result.problem else '')
        lines.append(f'| {result.test} | {result.passed} of {result.total} | {result.seconds:.0f} s | {state} |')
    lines += ['', f'{sum(r.passed for r in last)} of {sum(r.total for r in last)} checks passed, {seconds:.0f} s.', '']
    with open(path, 'a', encoding='utf-8') as page:
        page.write('\n'.join(lines))


def main():
    parser = argparse.ArgumentParser(description='Run the browser tests.')
    parser.add_argument('tests', nargs='*', help='the tests to run (default: all)')
    parser.add_argument('--list', action='store_true', help='print the names of the tests')
    parser.add_argument('--jobs', type=int, default=len(LANES), help='how many lanes run at the same time')
    parser.add_argument('--retries', type=int, default=0,
                        help='run a lane again, on a new database, when a test of it fails (CI uses 1)')
    parser.add_argument('--out', type=Path, help='the folder for the logs, the screenshots and the databases '
                                                 '(default: a new temporary folder)')
    options = parser.parse_args()
    if options.list:
        for lane, tests in LANES:
            print(f'{lane}: {", ".join(tests)}')
        return 0
    if not (APP / 'manage.py').exists():
        raise SystemExit(f'manage.py is not in {APP}')
    if not shutil.which('node'):
        raise SystemExit('Node is not installed. The tests need Node 22 and Playwright: see e2e/README.md')

    lanes = choose(options.tests)
    if options.out:
        work = options.out.resolve()
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
    else:
        work = Path(tempfile.mkdtemp(prefix='cgate-e2e-'))
    print(f'Browser tests. The logs, the screenshots and the databases are in {work}', flush=True)

    started = time.monotonic()
    template = make_template(work)
    print(f'The test data is ready ({time.monotonic() - started:.0f} s).', flush=True)

    with ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
        futures = [pool.submit(run_lane, lane, tests, template, work, options.retries) for lane, tests in lanes]
        lane_attempts = [future.result() for future in futures]

    last = [result for attempts in lane_attempts for result in attempts[-1]]
    earlier = [result for attempts in lane_attempts for results in attempts[:-1] for result in results if not result.ok]
    failed = [result for result in last if not result.ok]

    print()
    for result in failed:
        print(f'FAILED: {result.test}' + (f' ({result.problem})' if result.problem else ''))
        for line in result.failures:
            print(f'    {line}')
        if result.log:
            print(f'    log: {result.log}')
    unstable = {result.test: result for result in earlier if result.test not in {bad.test for bad in failed}}
    for result in unstable.values():
        print(f'NOT STABLE: {result.test} failed on run {result.attempt} and passed on a later run. '
              f'First failure: {(result.failures or [result.problem])[0][:200]}')
    checks = sum(result.total for result in last)
    passed = sum(result.passed for result in last)
    seconds = time.monotonic() - started
    print(f'\n{passed} of {checks} checks passed in {len(last)} tests, {seconds:.0f} s.')
    write_job_summary(last, unstable, seconds)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
