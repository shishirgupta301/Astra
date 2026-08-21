# Seed demo users from a JSON file so the app is usable immediately after
# first startup. Idempotent — existing users are left untouched, so it is
# safe to run on every boot (the entrypoint does this when SEED_DEMO_DATA
# is truthy).
#
# Default data file: accounts/seed_data/demo_users.json
# Override with:     python manage.py seed_demo_data --file path/to/users.json
import json
import os
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

DEFAULT_SEED_FILE = Path(__file__).resolve().parents[2] / "seed_data" / "demo_users.json"

REQUIRED_FIELDS = ("username", "email", "password")


class Command(BaseCommand):
    help = "Create demo users (idempotent) from a JSON seed file."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=str(DEFAULT_SEED_FILE),
            help=f"Path to the seed JSON file (default: {DEFAULT_SEED_FILE}).",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Seed even if SEED_DEMO_DATA is not enabled.",
        )

    def handle(self, *args, **options):
        enabled = os.getenv("SEED_DEMO_DATA", "").strip().lower() in (
            "1", "true", "yes", "on",
        )
        if not enabled and not options["force"]:
            self.stdout.write(self.style.WARNING(
                "SEED_DEMO_DATA is not enabled — skipping. "
                "Use --force to override."
            ))
            return

        specs = self._load_specs(options["file"])

        created_count = 0
        with transaction.atomic():
            for spec in specs:
                for field in REQUIRED_FIELDS:
                    if not spec.get(field):
                        raise CommandError(
                            f"Seed entry {spec!r} is missing required field '{field}'."
                        )

                user, created = User.objects.get_or_create(
                    username=spec["username"],
                    defaults={
                        "email": spec["email"],
                        "first_name": spec.get("first_name", ""),
                        "last_name": spec.get("last_name", ""),
                    },
                )
                if not created:
                    self.stdout.write(f"  = {spec['email']} already exists")
                    continue

                user.set_password(spec["password"])
                user.save()
                # post_save signal creates the profile; fill in its fields.
                profile = user.profile
                profile.telegram_chat_id = spec.get("profile", {}).get("telegram_chat_id", "")
                profile.phone_number = spec.get("profile", {}).get("phone_number", "")
                profile.save()

                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"  + {spec['email']}"))

        self.stdout.write(self.style.SUCCESS(
            f"Seeding complete — {created_count} created, "
            f"{len(specs) - created_count} skipped."
        ))

    def _load_specs(self, file_path):
        path = Path(file_path)
        if not path.exists():
            raise CommandError(f"Seed file not found: {path}")
        try:
            with open(path, encoding="utf-8") as fh:
                specs = json.load(fh)
        except json.JSONDecodeError as exc:
            raise CommandError(f"Invalid JSON in seed file {path}: {exc}")
        if not isinstance(specs, list):
            raise CommandError(f"Seed file must contain a JSON array of users: {path}")
        return specs
