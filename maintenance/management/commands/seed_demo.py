from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from maintenance.models import InterventionReport, Station, Ticket, User


class Command(BaseCommand):
    help = "Initialise de manière idempotente les données de démonstration GMAO."

    @transaction.atomic
    def handle(self, *args, **options):
        old_locations = {
            'Zone Industrielle Nord — Alger',
            'Route Nationale 1 — Blida',
            'Boulevard Central — Boumerdès',
        }
        stations_spec = [
            ('ST-01', 'Station Nord', 'Zone Industrielle Chetouane — Tlemcen'),
            ('ST-02', 'Station Sud', 'Route de Mansourah — Tlemcen'),
            ('ST-03', 'Station Centre', "Boulevard de l'Indépendance — Tlemcen"),
        ]
        stations = {}
        for code, name, location in stations_spec:
            station, created = Station.objects.get_or_create(
                code=code,
                defaults={'name': name, 'location': location},
            )
            if not created and station.location in old_locations:
                station.location = location
                station.save(update_fields=['location'])
            stations[code] = station

        users_spec = [
            ('station_nord', User.Role.STATION, stations['ST-01'], False),
            ('station_sud', User.Role.STATION, stations['ST-02'], False),
            ('station_centre', User.Role.STATION, stations['ST-03'], False),
            ('commerce_mounia', User.Role.COMMERCE, None, False),
            ('technique', User.Role.TECHNIQUE, None, False),
            ('groupe_tech', User.Role.GROUPE_TECHNIQUE, None, False),
            ('admin', User.Role.ADMIN, None, True),
        ]
        for username, role, station, is_admin in users_spec:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'role': role,
                    'station': station,
                    'is_staff': is_admin,
                    'is_superuser': is_admin,
                },
            )
            updated = False
            if user.role != role:
                user.role = role
                updated = True
            if user.station != station:
                user.station = station
                updated = True
            if user.is_staff != is_admin or user.is_superuser != is_admin:
                user.is_staff = is_admin
                user.is_superuser = is_admin
                updated = True
            if created or not user.has_usable_password():
                user.set_password('demo1234')
                updated = True
            if updated:
                user.save()

        # Sample Ticket 1: Newly declared by Station Nord (visible to Commerce)
        Ticket.objects.get_or_create(
            reference='PAN-001',
            defaults={
                'station': stations['ST-01'],
                'equipment': 'Volucompteur Sans-Plomb n°2',
                'description': (
                    "Affichage bloqué et arrêt de distribution sur le pistolet droit "
                    "après coupure électrique brève."
                ),
                'urgency': Ticket.Urgency.URGENTE,
                'status': Ticket.Status.DECLAREE,
            },
        )

        # Sample Ticket 2: Already assigned to Groupe Technique (ready for field report)
        ticket_2, _ = Ticket.objects.get_or_create(
            reference='PAN-002',
            defaults={
                'station': stations['ST-02'],
                'equipment': "Compresseur d'air atelier",
                'description': (
                    "Baisse de pression continue sous 4 bars et vibration anormale au démarrage."
                ),
                'urgency': Ticket.Urgency.NORMALE,
                'status': Ticket.Status.EQUIPE_ASSIGNEE,
                'forwarded_at': timezone.now() - timedelta(hours=3),
            },
        )
        InterventionReport.objects.get_or_create(
            ticket=ticket_2,
            defaults={
                'technicians_names': 'Karim Benali, Yacine Mansouri',
                'planned_tools': 'Manomètre étalon, jeu de clés mixtes, courroie de rechange',
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Données de démonstration GMAO prêtes "
                f"({Station.objects.count()} stations, {User.objects.count()} utilisateurs, "
                f"{Ticket.objects.count()} tickets)."
            )
        )
