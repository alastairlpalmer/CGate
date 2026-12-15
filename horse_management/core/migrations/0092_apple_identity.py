"""Sign in with Apple (docs/APPLE_SIGN_IN.md).

A new table, core_appleidentity, for the link from a user to an Apple ID,
and three new choices for the account events. No row of another table
changes.
"""

import core.fields
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0091_account_deleted_event"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="auditevent",
            name="action",
            field=models.CharField(
                choices=[
                    ("signed_in", "Signed in"),
                    ("signed_out", "Signed out"),
                    ("user_created", "User created"),
                    ("user_invited", "User invited"),
                    ("user_updated", "User details changed"),
                    ("user_activated", "User reactivated"),
                    ("user_deactivated", "User deactivated"),
                    ("password_set_by_admin", "Password set by an administrator"),
                    ("password_changed", "Password changed"),
                    ("password_reset", "Password reset by email"),
                    ("invite_accepted", "Invitation accepted"),
                    ("lockout_cleared", "Sign-in lockout cleared"),
                    ("signed_out_everywhere", "Signed out everywhere"),
                    ("mfa_enabled", "Two-step sign-in turned on"),
                    ("mfa_disabled", "Two-step sign-in turned off"),
                    ("mfa_reset", "Two-step sign-in turned off for someone else"),
                    ("mfa_recovery_code_used", "Recovery code used"),
                    ("mfa_recovery_codes_renewed", "New recovery codes made"),
                    ("mfa_device_remembered", "Device remembered for two-step sign-in"),
                    (
                        "mfa_code_skipped",
                        "Signed in without a code on a remembered device",
                    ),
                    ("mfa_exempted", "Excused from two-step sign-in"),
                    (
                        "mfa_exemption_removed",
                        "No longer excused from two-step sign-in",
                    ),
                    ("google_linked", "Google account connected"),
                    ("google_unlinked", "Google account disconnected"),
                    ("google_sign_in_refused", "Google sign-in refused"),
                    ("apple_linked", "Apple ID connected"),
                    ("apple_unlinked", "Apple ID disconnected"),
                    ("apple_sign_in_refused", "Sign in with Apple refused"),
                    ("owner_exported", "Owner's personal data exported"),
                    ("owner_erased", "Owner's contact details erased"),
                    ("owner_anonymised", "Owner anonymised"),
                    ("records_imported", "Horse records imported"),
                    ("owners_imported", "Owners imported"),
                    ("owner_import_undone", "Owner import undone"),
                    ("support_started", "Cgate support opened this yard"),
                    ("support_ended", "Cgate support closed this yard"),
                    ("account_deleted", "Account deleted by its owner"),
                ],
                max_length=40,
            ),
        ),
        migrations.CreateModel(
            name="AppleIdentity",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("sub", models.CharField(max_length=255, unique=True)),
                ("client_id", models.CharField(blank=True, max_length=255)),
                (
                    "refresh_token",
                    core.fields.EncryptedTextField(blank=True, default=""),
                ),
                ("linked_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("last_used_at", models.DateTimeField(blank=True, null=True)),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="apple_identity",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
    ]
