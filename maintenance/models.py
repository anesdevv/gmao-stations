import re

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models, transaction


class Station(models.Model):
    """Represents a fuel/service station reporting technical breakdowns."""

    code = models.CharField("Code station", max_length=20, unique=True)
    name = models.CharField("Nom de la station", max_length=100)
    location = models.CharField("Localisation", max_length=150)

    class Meta:
        ordering = ['code']
        verbose_name = "Station"
        verbose_name_plural = "Stations"

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class User(AbstractUser):
    """Custom user model with operational GMAO role and optional station binding."""

    class Role(models.TextChoices):
        STATION = 'STATION', 'Station'
        COMMERCE = 'COMMERCE', 'Département Commerce'
        TECHNIQUE = 'TECHNIQUE', 'Département Technique'
        GROUPE_TECHNIQUE = 'GROUPE_TECHNIQUE', 'Groupe Technique'
        ADMIN = 'ADMIN', 'Administrateur'

    role = models.CharField(
        "Rôle",
        max_length=20,
        choices=Role.choices,
        blank=True,
        default='',
    )
    station = models.ForeignKey(
        Station,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="Station rattachée",
    )

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def clean(self) -> None:
        super().clean()
        if self.role == self.Role.STATION and not self.station:
            raise ValidationError({
                'station': "Une station est obligatoire pour un utilisateur de rôle Station."
            })
        if self.role and self.role != self.Role.STATION and self.station:
            raise ValidationError({
                'station': "Seuls les utilisateurs de rôle Station peuvent être rattachés à une station."
            })

    @property
    def is_admin_user(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    def get_dashboard_url_name(self) -> str | None:
        if self.is_admin_user:
            return 'maintenance:admin_dashboard'
        mapping = {
            self.Role.STATION: 'maintenance:station_dashboard',
            self.Role.COMMERCE: 'maintenance:commerce_dashboard',
            self.Role.TECHNIQUE: 'maintenance:technique_dashboard',
            self.Role.GROUPE_TECHNIQUE: 'maintenance:groupe_dashboard',
        }
        return mapping.get(self.role)


class Ticket(models.Model):
    """Technical breakdown ticket progressing through the 5-stage GMAO lifecycle."""

    class Urgency(models.TextChoices):
        NORMALE = 'NORMALE', 'Normale'
        URGENTE = 'URGENTE', 'Urgente'

    class Status(models.TextChoices):
        DECLAREE = 'DECLAREE', 'Déclarée'
        TRANSMISE_TECHNIQUE = 'TRANSMISE_TECHNIQUE', 'Transmise au Technique'
        EQUIPE_ASSIGNEE = 'EQUIPE_ASSIGNEE', 'Équipe assignée'
        RAPPORT_SOUMIS = 'RAPPORT_SOUMIS', 'Rapport soumis'
        ARCHIVEE = 'ARCHIVEE', 'Archivée'

    reference = models.CharField(
        "Référence",
        max_length=20,
        unique=True,
        editable=False,
    )
    station = models.ForeignKey(
        Station,
        on_delete=models.CASCADE,
        related_name='tickets',
        verbose_name="Station",
    )
    equipment = models.CharField("Équipement", max_length=150)
    description = models.TextField("Description de la panne")
    urgency = models.CharField(
        "Urgence",
        max_length=20,
        choices=Urgency.choices,
        default=Urgency.NORMALE,
    )
    status = models.CharField(
        "Statut",
        max_length=25,
        choices=Status.choices,
        default=Status.DECLAREE,
    )
    created_at = models.DateTimeField("Déclarée le", auto_now_add=True)
    forwarded_at = models.DateTimeField("Transmise au Technique le", null=True, blank=True)
    archived_at = models.DateTimeField("Archivée le", null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = "Ticket de panne"
        verbose_name_plural = "Tickets de panne"

    def __str__(self) -> str:
        return f"{self.reference} — {self.station.name} ({self.equipment})"

    @classmethod
    def generate_next_reference(cls) -> str:
        """Compute the next sequential PAN-XXX reference safely."""
        max_num = 0
        for ref in cls.objects.values_list('reference', flat=True):
            match = re.fullmatch(r'PAN-(\d+)', ref or '')
            if match:
                max_num = max(max_num, int(match.group(1)))
        return f"PAN-{max_num + 1:03d}"

    def save(self, *args, **kwargs) -> None:
        if not self.reference:
            with transaction.atomic():
                self.reference = self.generate_next_reference()
                super().save(*args, **kwargs)
            return
        super().save(*args, **kwargs)


class InterventionReport(models.Model):
    """Structured intervention report tied 1-to-1 to a breakdown ticket."""

    ticket = models.OneToOneField(
        Ticket,
        on_delete=models.CASCADE,
        related_name='report',
        verbose_name="Ticket",
    )
    technicians_names = models.TextField("Membres du Groupe Technique")
    planned_tools = models.TextField("Outils / matériel prévus")
    chef_station_name = models.CharField(
        "Nom du Chef de station",
        max_length=100,
        blank=True,
        default='',
    )
    started_at = models.DateTimeField("Début de l'intervention", null=True, blank=True)
    ended_at = models.DateTimeField("Fin de l'intervention", null=True, blank=True)
    parts_and_tools_used = models.TextField(
        "Pièces de rechange et outils utilisés",
        blank=True,
        default='',
    )
    notes = models.TextField("Notes d'intervention", blank=True, default='')
    submitted_at = models.DateTimeField("Soumis le", null=True, blank=True)

    class Meta:
        verbose_name = "Rapport d'intervention"
        verbose_name_plural = "Rapports d'intervention"

    def __str__(self) -> str:
        return f"Rapport {self.ticket.reference}"
