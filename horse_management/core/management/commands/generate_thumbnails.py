"""Make the copies of each horse's photo that are missing: the small square
picture (photo_thumb) and the whole photo for the horse page
(photo_display). Safe to re-run; use --force to make all of them again (e.g.
after changing THUMB_SIZE). core.tasks.refresh_photo_copies does the same
each night for photos that were in the app before photo_display.

    python manage.py generate_thumbnails [--force]
"""

from django.core.management.base import BaseCommand

from core.models import Horse
from organisations.commands import YardCommandMixin


class Command(YardCommandMixin, BaseCommand):
    help = "Make the small copies of horse photos that lack one."

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help="Regenerate thumbnails even where one already exists.",
        )

    def handle(self, *args, **options):
        horses = Horse.objects.exclude(photo='').exclude(photo__isnull=True)
        if not options['force']:
            from django.db.models import Q
            horses = horses.filter(
                Q(photo_thumb='') | Q(photo_thumb__isnull=True)
                | Q(photo_display='') | Q(photo_display__isnull=True))

        done = failed = 0
        for horse in horses:
            if options['force']:
                for name in ('photo_thumb', 'photo_display'):
                    if getattr(horse, name):
                        getattr(horse, name).delete(save=False)
                        setattr(horse, name, None)
            # save() runs _sync_photo_copies; a generation failure leaves the
            # thumb empty and the avatar falls back to the original photo.
            horse.save(update_fields=None)
            horse.refresh_from_db()
            if horse.photo_thumb and horse.photo_display:
                done += 1
            else:
                failed += 1
                self.stderr.write(
                    f"Could not generate thumbnail for {horse.name} "
                    f"({horse.photo.name}) — source missing or unreadable."
                )

        self.stdout.write(self.style.SUCCESS(
            f"Thumbnails generated: {done}; skipped/unreadable: {failed}."
        ))
