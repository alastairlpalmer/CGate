# A vet visit can be for an injury or a condition
# (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.9).

import django.db.models.deletion
from django.db import migrations, models

# The labels of MedicalCondition.BodyPart when this was written. A copy:
# a migration does not read the model's code.
BODY_PARTS = {
    'near_fore': 'Near fore', 'off_fore': 'Off fore', 'near_hind': 'Near hind', 'off_hind': 'Off hind',
    'back': 'Back', 'neck': 'Neck', 'head': 'Head', 'body': 'Body', 'other': 'Other',
}


def join_visits_of_the_injury_form(apps, schema_editor):
    """Join the vet visits that the injury form made to their injuries.

    The injury form (health/injury.py) made a vet visit on the date of
    the injury, with the name of the injury as its reason: "Tendon strain
    (near fore)". Only that exact visit is joined, and only when one
    injury of the horse fits it. Every other visit stays as it is: a
    person joins it in the app.
    """
    Condition = apps.get_model('health', 'MedicalCondition')
    Visit = apps.get_model('health', 'VetVisit')
    fits = {}
    for condition in Condition.objects.filter(kind='injury', diagnosed_date__isnull=False).iterator():
        where = f" ({BODY_PARTS[condition.body_part].lower()})" if condition.body_part in BODY_PARTS else ''
        key = (condition.horse_id, condition.diagnosed_date, f"{condition.name}{where}"[:500])
        fits.setdefault(key, []).append(condition.pk)
    for (horse_id, day, reason), condition_ids in fits.items():
        if len(condition_ids) == 1:
            Visit.objects.filter(
                horse_id=horse_id, date=day, reason=reason, condition__isnull=True,
            ).update(condition_id=condition_ids[0])


class Migration(migrations.Migration):

    dependencies = [
        ("health", "0018_condition_photo"),
    ]

    operations = [
        migrations.AddField(
            model_name="vetvisit",
            name="condition",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="vet_visits",
                to="health.medicalcondition",
                verbose_name="For an injury or condition",
            ),
        ),
        migrations.RunPython(join_visits_of_the_injury_form, migrations.RunPython.noop),
    ]
