"""Make the archives and put them off-site.

The failure rule for everything here: a backup that fails must say so
loudly. A backup that silently does nothing is worse than having none,
because you stop worrying about it.
"""

import logging
import os
import posixpath
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.utils import timezone

from . import crypto, retention, storage

logger = logging.getLogger(__name__)

DB_PREFIX = 'backups/database/'
MEDIA_PREFIX = 'backups/media/'


class BackupError(RuntimeError):
    """A backup did not complete. Always raised, never swallowed."""


def stamp(now=None):
    """The timestamp used in every backup name: 2026-09-08T0300."""
    now = now or timezone.now()
    return now.strftime('%Y-%m-%dT%H%M')


def dump_database(destination_dir, now=None):
    """pg_dump the database into ``destination_dir``. Returns the path.

    Custom format (-Fc): compressed, and pg_restore can read a single table
    out of it, which plain SQL cannot.
    """
    url = settings.DATABASES['default'].get('NAME')
    engine = settings.DATABASES['default'].get('ENGINE', '')
    if 'postgresql' not in engine:
        raise BackupError(
            f'Database backup needs PostgreSQL, but ENGINE is {engine!r}. '
            'On a local SQLite run there is nothing here worth backing up.'
        )

    if shutil.which('pg_dump') is None:
        raise BackupError(
            'pg_dump is not installed on this host. Add the PostgreSQL '
            'client to the image (see horse_management/railpack.json).'
        )
    too_old = version_problem()
    if too_old:
        raise BackupError(too_old)

    path = Path(destination_dir) / f'yardway-db-{stamp(now)}.dump'
    # The password goes to pg_dump in PGPASSWORD, never on its command
    # line, where it could show in a process list or an error report.
    if settings.BACKUP_DATABASE_URL:
        dsn, password = _split_password(settings.BACKUP_DATABASE_URL)
    else:
        dsn = _dsn_from_settings()
        password = settings.DATABASES['default'].get('PASSWORD') or ''
    env = dict(os.environ)
    if password:
        env['PGPASSWORD'] = password

    logger.info('Backup: running pg_dump for %s', url)
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [
            'pg_dump',
            '--format=custom',
            '--no-owner',
            '--no-privileges',
            f'--file={path}',
            dsn,
        ],
        capture_output=True,
        text=True,
        timeout=settings.BACKUP_PG_DUMP_TIMEOUT,
        check=False,
        env=env,
    )
    if result.returncode != 0:
        # stderr can name the host and user but never the password, which
        # pg_dump keeps out of its messages.
        raise BackupError(f'pg_dump failed ({result.returncode}): {result.stderr.strip()[:500]}')
    if not path.exists() or path.stat().st_size == 0:
        raise BackupError('pg_dump produced no output.')
    return path


_pg_dump_major = None     # read once: the program does not change while this process runs


def pg_dump_major():
    """The major version of the pg_dump on this host (17 for "17.5"), or
    None when there is no pg_dump or its answer cannot be read."""
    global _pg_dump_major
    if _pg_dump_major is None and shutil.which('pg_dump') is not None:
        try:
            answer = subprocess.run(  # noqa: S603, S607 - fixed argv, no shell
                ['pg_dump', '--version'], capture_output=True, text=True, timeout=10, check=False,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        found = re.search(r'(\d+)(?:\.\d+)*', answer.replace('pg_dump', ''))
        _pg_dump_major = int(found.group(1)) if found else 0
    return _pg_dump_major or None


def server_major():
    """The major version of the PostgreSQL server (17), or None when the
    database is not PostgreSQL or does not answer."""
    from django.db import connection

    if connection.vendor != 'postgresql':
        return None
    try:
        return connection.pg_version // 10000
    except Exception:
        return None


def version_problem():
    """Why the pg_dump on this host cannot dump the database, or ''.

    pg_dump refuses a server of a newer major version than itself. The
    image's pg_dump comes from the operating system's package, so it
    stays as it is when the database provider upgrades the server (one
    click in Supabase). Every backup after that fails. The cure is a
    change to the image, not a setting, so the message says what to do,
    and /_health/ shows it as soon as it is true, not at the next backup.
    (The web image and the worker image install the same package, so the
    web's answer is true for the worker that takes the backup.)
    """
    client, server = pg_dump_major(), server_major()
    if not client or not server or client >= server:
        return ''
    return (
        f'pg_dump on this host is version {client} and the database is version {server}. '
        f'pg_dump must be the same version or newer. Put postgresql-client-{server} in the '
        'image (horse_management/railpack.json and railpack.worker.json), then deploy.'
    )


def _split_password(dsn):
    """``dsn`` without its password, and the password ('' if none)."""
    from urllib.parse import unquote, urlsplit, urlunsplit

    parts = urlsplit(dsn)
    if parts.password is None:
        return dsn, ''
    host = parts.hostname or ''
    if ':' in host:
        host = f'[{host}]'  # an IPv6 address
    netloc = f'{parts.username}@{host}' if parts.username else host
    if parts.port:
        netloc += f':{parts.port}'
    return urlunsplit(parts._replace(netloc=netloc)), unquote(parts.password)


def _dsn_from_settings():
    """Rebuild a connection URL from DATABASES when no explicit one is set.

    No password in it: dump_database passes that in PGPASSWORD.
    """
    from urllib.parse import quote

    config = settings.DATABASES['default']
    user = config.get('USER') or ''
    host = config.get('HOST') or 'localhost'
    port = config.get('PORT') or 5432
    name = config.get('NAME') or ''
    credentials = f'{quote(user, safe="")}@' if user else ''
    dsn = f'postgresql://{credentials}{host}:{port}/{name}'
    sslmode = (config.get('OPTIONS') or {}).get('sslmode')
    if sslmode:
        # The backup connection is as encrypted as the app's own.
        dsn += f'?sslmode={sslmode}'
    return dsn


def archive_media(destination_dir, now=None):
    """Tar and gzip the uploaded media. Returns the path, or None if there
    is nothing to archive.

    Reads through Django's storage backend rather than the filesystem, so
    the same job works whether uploads live on a local disk or in an
    object store. That distinction is not academic: a host volume attaches
    to one service, so when uploads sit on the web service's volume this
    job — which runs on the worker — sees an empty directory and would
    report success having copied nothing.

    None rather than an error when there are no uploads: a brand-new
    deployment has none, and that is not a failure.
    """
    names = sorted(_stored_media_names())
    if not names:
        referenced = _referenced_media_count()
        if referenced:
            # The database points at uploads this process cannot see: the
            # files are on another service's volume. Reporting success here
            # meant passports were never backed up and nobody was told.
            raise BackupError(
                f'The database refers to {referenced} uploaded file(s), but '
                'none are in the media storage this job can read. Store '
                'uploads in an object store (MEDIA_S3_BUCKET) so the backup '
                'can reach them.'
            )
        logger.info('Backup: no uploaded media found, no media archive made')
        return None

    path = Path(destination_dir) / f'yardway-media-{stamp(now)}.tar.gz'
    logger.info('Backup: archiving %s media files', len(names))
    with tarfile.open(path, 'w:gz') as archive:
        for name in names:
            _add_stored_file(archive, name)
    return path


def _referenced_media_count():
    """How many rows point at an uploaded file, across every file field."""
    from django.apps import apps
    from django.db.models import FileField, Q

    total = 0
    for model in apps.get_models():
        if model.__name__.startswith('Historical'):
            continue
        manager = getattr(model, 'all_objects', model._default_manager)
        for field in model._meta.get_fields():
            if isinstance(field, FileField) and field.concrete:
                total += manager.exclude(
                    Q(**{f'{field.name}__isnull': True}) | Q(**{field.name: ''})
                ).count()
    return total


def _stored_media_names(prefix=''):
    """Every file in the media storage, as storage-relative paths.

    Walks with ``listdir`` so it works on any storage backend. A missing
    directory yields nothing — on a local disk an absent MEDIA_ROOT simply
    means no uploads yet.
    """
    try:
        directories, files = default_storage.listdir(prefix)
    except (FileNotFoundError, NotADirectoryError):
        return

    for name in files:
        # Object stores list a zero-byte marker for a "directory" key.
        # Nothing writes one here, but a bucket made by hand can carry
        # them, and tarring one would restore a file where a folder goes.
        if name:
            yield posixpath.join(prefix, name)

    for directory in directories:
        if directory:
            yield from _stored_media_names(posixpath.join(prefix, directory))


def _add_stored_file(archive, name):
    """Copy one stored file into the open tar, under ``media/``."""
    with default_storage.open(name, 'rb') as handle:
        info = tarfile.TarInfo(name=posixpath.join('media', name))
        info.size = default_storage.size(name)
        info.mtime = int(timezone.now().timestamp())
        archive.addfile(info, handle)


def prune(prefix, today=None):
    """Delete backups under ``prefix`` that the retention policy expires."""
    today = today or timezone.localdate()
    keys = storage.list_keys(prefix)
    expired = retention.select_expired(
        keys,
        today=today,
        keep_daily=settings.BACKUP_KEEP_DAILY,
        keep_weekly=settings.BACKUP_KEEP_WEEKLY,
        keep_monthly=settings.BACKUP_KEEP_MONTHLY,
    )
    return storage.delete_keys(expired)


def run(include_media=True, now=None):
    """Take a full backup and prune old ones.

    Returns a summary dict. Raises BackupError on any failure — the caller
    (the management command or the Celery task) is responsible for making
    that visible.
    """
    if not storage.is_configured():
        raise storage.BackupStorageNotConfigured(
            'Backups need BACKUP_S3_BUCKET, BACKUP_S3_ACCESS_KEY and '
            'BACKUP_S3_SECRET_KEY. See docs/BACKUP_RESTORE.md.'
        )

    now = now or timezone.now()
    summary = {'database_bytes': 0, 'media_bytes': 0, 'pruned': 0, 'keys': []}
    # Checked before the dump, so a malformed key fails fast.
    if crypto.encryption_key() is None:
        logger.warning(
            'Backup: BACKUP_ENCRYPTION_KEY is not set, so this backup is '
            'uploaded unencrypted. See docs/BACKUP_RESTORE.md.'
        )

    # A temporary directory, cleaned up whatever happens. The dump holds
    # every owner's details in plain text, so it must not be left on disk.
    with tempfile.TemporaryDirectory(prefix='yardway-backup-') as workdir:
        db_path = dump_database(workdir, now=now)
        # Encrypted here when BACKUP_ENCRYPTION_KEY is set (crypto.py).
        db_path, key = crypto.maybe_encrypt(db_path, DB_PREFIX + db_path.name)
        summary['database_bytes'] = storage.upload(db_path, key)
        summary['keys'].append(key)

        if include_media:
            media_path = archive_media(workdir, now=now)
            if media_path is not None:
                media_path, key = crypto.maybe_encrypt(media_path, MEDIA_PREFIX + media_path.name)
                summary['media_bytes'] = storage.upload(media_path, key)
                summary['keys'].append(key)

    today = timezone.localtime(now).date()
    summary['pruned'] = prune(DB_PREFIX, today=today)
    if include_media:
        summary['pruned'] += prune(MEDIA_PREFIX, today=today)

    return summary
