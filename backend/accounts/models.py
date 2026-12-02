from django.contrib.auth.models import AbstractUser
from django.db import models

from .validators import phone_validator


class User(AbstractUser):
    class Role(models.TextChoices):
        COMPLAINANT = "complainant", "Complainant"
        OFFICER = "officer", "Commission Officer"
        INVESTIGATOR = "investigator", "Investigator"
        TRIBUNAL = "tribunal", "Tribunal Member"

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=12, blank=True, validators=[phone_validator])  # 2547XXXXXXXX, used by M-Pesa
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COMPLAINANT)
