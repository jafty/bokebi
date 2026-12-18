import base64
import getpass
import sys

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice


class Command(BaseCommand):
    help = "Inscrire un appareil TOTP depuis une console privée et interactive."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, username, **options):
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise CommandError("Une console privée et interactive est nécessaire.")
        user = get_user_model().objects.filter(username=username, is_active=True, is_staff=True).first()
        if user is None:
            raise CommandError("Compte de gestion actif introuvable.")
        device = TOTPDevice(user=user, name="Bokebi", confirmed=True)
        secret = base64.b32encode(device.bin_key).decode()
        self.stdout.write(f"Ajoute cette clé à ton application (TOTP, 6 chiffres, 30 s) : {secret}")
        code = getpass.getpass("Code à usage unique : ")
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=user.pk, is_active=True, is_staff=True)
            if not device.verify_token(code):
                raise CommandError("Code incorrect. Aucun appareil enregistré.")
            TOTPDevice.objects.filter(user=user).exclude(pk=device.pk).delete()
        self.stdout.write("Appareil enregistré. Ferme cette console et efface son historique d’affichage.")
