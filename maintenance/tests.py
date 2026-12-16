from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from maintenance.models import InterventionReport, Station, Ticket, User


class GmaoWorkflowAndPermissionsTests(TestCase):
    def setUp(self):
        self.station_nord = Station.objects.create(
            code='ST-01',
            name='Station Nord',
            location='Chetouane — Tlemcen',
        )
        self.station_sud = Station.objects.create(
            code='ST-02',
            name='Station Sud',
            location='Mansourah — Tlemcen',
        )

        self.user_nord = User.objects.create_user(
            username='station_nord',
            password='demo1234',
            role=User.Role.STATION,
            station=self.station_nord,
        )
        self.user_sud = User.objects.create_user(
            username='station_sud',
            password='demo1234',
            role=User.Role.STATION,
            station=self.station_sud,
        )
        self.user_commerce = User.objects.create_user(
            username='commerce_mounia',
            password='demo1234',
            role=User.Role.COMMERCE,
        )
        self.user_technique = User.objects.create_user(
            username='technique',
            password='demo1234',
            role=User.Role.TECHNIQUE,
        )
        self.user_groupe = User.objects.create_user(
            username='groupe_tech',
            password='demo1234',
            role=User.Role.GROUPE_TECHNIQUE,
        )

    def test_health_endpoint(self):
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_role_redirects_from_root(self):
        cases = [
            (self.user_nord, '/station/'),
            (self.user_commerce, '/commerce/'),
            (self.user_technique, '/technique/'),
            (self.user_groupe, '/groupe/'),
        ]
        for user, expected_url in cases:
            self.client.force_login(user)
            response = self.client.get(reverse('maintenance:home'))
            self.assertRedirects(response, expected_url)

    def test_cross_role_access_blocked(self):
        self.client.force_login(self.user_nord)
        self.assertEqual(self.client.get('/commerce/').status_code, 403)
        self.assertEqual(self.client.get('/technique/').status_code, 403)
        self.assertEqual(self.client.get('/groupe/').status_code, 403)

        self.client.force_login(self.user_commerce)
        self.assertEqual(self.client.get('/station/').status_code, 403)
        self.assertEqual(self.client.get('/technique/').status_code, 403)
        self.assertEqual(self.client.get('/groupe/').status_code, 403)

        self.client.force_login(self.user_technique)
        self.assertEqual(self.client.get('/station/').status_code, 403)
        self.assertEqual(self.client.get('/commerce/').status_code, 403)
        self.assertEqual(self.client.get('/groupe/').status_code, 403)

        self.client.force_login(self.user_groupe)
        self.assertEqual(self.client.get('/station/').status_code, 403)
        self.assertEqual(self.client.get('/commerce/').status_code, 403)
        self.assertEqual(self.client.get('/technique/').status_code, 403)

    def test_end_to_end_ticket_lifecycle_and_report_permissions(self):
        # 1. STATION declares breakdown -> DECLAREE
        self.client.force_login(self.user_nord)
        resp = self.client.post(
            reverse('maintenance:station_dashboard'),
            {
                'equipment': 'Pompe Gasoil n°1',
                'urgency': Ticket.Urgency.URGENTE,
                'description': 'Fuite détectée sur le raccord haute pression.',
            },
        )
        self.assertRedirects(resp, reverse('maintenance:station_dashboard'))
        ticket = Ticket.objects.get()
        self.assertEqual(ticket.reference, 'PAN-001')
        self.assertEqual(ticket.status, Ticket.Status.DECLAREE)
        self.assertEqual(ticket.station, self.station_nord)

        # 2. COMMERCE forwards to Technique -> TRANSMISE_TECHNIQUE
        self.client.force_login(self.user_commerce)
        resp = self.client.post(reverse('maintenance:commerce_forward', args=[ticket.id]))
        self.assertRedirects(resp, reverse('maintenance:commerce_dashboard'))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.TRANSMISE_TECHNIQUE)
        self.assertIsNotNone(ticket.forwarded_at)

        # Cannot forward twice
        resp_repeat = self.client.post(reverse('maintenance:commerce_forward', args=[ticket.id]))
        self.assertRedirects(resp_repeat, reverse('maintenance:commerce_dashboard'))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.TRANSMISE_TECHNIQUE)

        # 3. TECHNIQUE assigns Groupe Technique & tools -> EQUIPE_ASSIGNEE
        self.client.force_login(self.user_technique)
        resp = self.client.post(
            reverse('maintenance:technique_assign', args=[ticket.id]),
            {
                'technicians_names': 'Karim Benali, Sofiane Haddad',
                'planned_tools': 'Clé dynamométrique, kit de joints',
            },
        )
        self.assertRedirects(resp, reverse('maintenance:technique_dashboard'))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.EQUIPE_ASSIGNEE)
        self.assertEqual(ticket.report.technicians_names, 'Karim Benali, Sofiane Haddad')

        # 4. GROUPE_TECHNIQUE fills & submits report -> RAPPORT_SOUMIS
        self.client.force_login(self.user_groupe)
        resp = self.client.post(
            reverse('maintenance:groupe_submit_report', args=[ticket.id]),
            {
                'technicians_names': 'Karim Benali, Sofiane Haddad',
                'chef_station_name': 'M. Ahmed Khelifi',
                'started_at': '2026-12-01T10:00',
                'ended_at': '2026-12-01T12:15',
                'parts_and_tools_used': 'Joint torique haute pression x2, clé dynamométrique',
                'notes': 'Remplacement effectué et test d\'étanchéité conforme.',
            },
        )
        self.assertRedirects(resp, reverse('maintenance:groupe_dashboard'))
        ticket.refresh_from_db()
        report = ticket.report
        self.assertEqual(ticket.status, Ticket.Status.RAPPORT_SOUMIS)
        self.assertIsNotNone(report.submitted_at)
        self.assertEqual(report.chef_station_name, 'M. Ahmed Khelifi')

        # Before archiving: Commerce can preview, Station cannot yet, Groupe cannot
        self.assertEqual(self.client.get(reverse('maintenance:report_detail', args=[ticket.id])).status_code, 403)
        self.client.force_login(self.user_nord)
        self.assertEqual(self.client.get(reverse('maintenance:report_detail', args=[ticket.id])).status_code, 403)
        self.client.force_login(self.user_commerce)
        self.assertEqual(self.client.get(reverse('maintenance:report_detail', args=[ticket.id])).status_code, 200)

        # 5. COMMERCE archives report -> ARCHIVEE
        resp = self.client.post(reverse('maintenance:commerce_archive', args=[ticket.id]))
        self.assertRedirects(resp, reverse('maintenance:commerce_dashboard'))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.ARCHIVEE)
        self.assertIsNotNone(ticket.archived_at)

        # Station Nord can view its own archived report; Station Sud cannot
        self.client.force_login(self.user_nord)
        station_report_resp = self.client.get(reverse('maintenance:report_detail', args=[ticket.id]))
        self.assertEqual(station_report_resp.status_code, 200)
        self.assertContains(station_report_resp, 'PAN-001')
        self.assertContains(station_report_resp, 'M. Ahmed Khelifi')
        self.assertContains(station_report_resp, 'window.print()')

        self.client.force_login(self.user_sud)
        self.assertEqual(self.client.get(reverse('maintenance:report_detail', args=[ticket.id])).status_code, 403)

        # Technique can search & filter archived reports
        self.client.force_login(self.user_technique)
        search_resp = self.client.get(reverse('maintenance:technique_dashboard'), {'q': 'PAN-001'})
        self.assertEqual(search_resp.status_code, 200)
        self.assertEqual(list(search_resp.context['archived_tickets']), [ticket])
        self.assertContains(search_resp, 'PAN-001')

        station_filter_resp = self.client.get(
            reverse('maintenance:technique_dashboard'),
            {'station': str(self.station_nord.id)},
        )
        self.assertEqual(list(station_filter_resp.context['archived_tickets']), [ticket])

        miss_resp = self.client.get(reverse('maintenance:technique_dashboard'), {'q': 'INEXISTANT'})
        self.assertEqual(list(miss_resp.context['archived_tickets']), [])
        self.assertContains(miss_resp, "Aucun rapport archivé ne correspond à votre recherche.")


class AdminControlPanelTests(TestCase):
    def setUp(self):
        self.station = Station.objects.create(
            code='ST-01',
            name='Station Nord',
            location='Chetouane — Tlemcen',
        )
        self.admin_user = User.objects.create_user(
            username='admin',
            password='demo1234',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.station_user = User.objects.create_user(
            username='station_nord',
            password='demo1234',
            role=User.Role.STATION,
            station=self.station,
        )

    def test_admin_redirect_and_non_admin_blocked(self):
        self.client.force_login(self.admin_user)
        self.assertRedirects(self.client.get(reverse('maintenance:home')), '/gestion/')
        self.assertEqual(self.client.get('/gestion/').status_code, 200)
        # Admin can also access all operational dashboards
        for url in ('/station/', '/commerce/', '/technique/', '/groupe/'):
            self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.station_user)
        self.assertEqual(self.client.get('/gestion/').status_code, 403)
        self.assertEqual(
            self.client.post(reverse('maintenance:admin_user_create'), {}).status_code,
            403,
        )

    def test_admin_can_manage_users_stations_and_tickets(self):
        self.client.force_login(self.admin_user)

        # Create station
        resp = self.client.post(
            reverse('maintenance:admin_station_create'),
            {'code': 'ST-04', 'name': 'Station Est', 'location': 'Constantine'},
        )
        self.assertRedirects(resp, reverse('maintenance:admin_dashboard'))
        station_est = Station.objects.get(code='ST-04')

        # Create station user
        resp = self.client.post(
            reverse('maintenance:admin_user_create'),
            {
                'username': 'station_est',
                'password': 'secret123',
                'role': User.Role.STATION,
                'station': station_est.id,
                'is_active': 'on',
            },
        )
        self.assertRedirects(resp, reverse('maintenance:admin_dashboard'))
        created_user = User.objects.get(username='station_est')
        self.assertTrue(created_user.check_password('secret123'))
        self.assertEqual(created_user.station, station_est)

        # Edit user role and reset password
        resp = self.client.post(
            reverse('maintenance:admin_user_edit', args=[created_user.id]),
            {
                'username': 'station_est',
                'role': User.Role.COMMERCE,
                'station': '',
                'is_active': 'on',
                'new_password': 'newpass123',
            },
        )
        self.assertRedirects(resp, reverse('maintenance:admin_dashboard'))
        created_user.refresh_from_db()
        self.assertEqual(created_user.role, User.Role.COMMERCE)
        self.assertIsNone(created_user.station)
        self.assertTrue(created_user.check_password('newpass123'))

        # Toggle active state
        self.client.post(reverse('maintenance:admin_user_toggle', args=[created_user.id]))
        created_user.refresh_from_db()
        self.assertFalse(created_user.is_active)

        # Admin cannot delete self
        self.client.post(reverse('maintenance:admin_user_delete', args=[self.admin_user.id]))
        self.assertTrue(User.objects.filter(pk=self.admin_user.id).exists())

        # Admin deletes created user
        self.client.post(reverse('maintenance:admin_user_delete', args=[created_user.id]))
        self.assertFalse(User.objects.filter(pk=created_user.id).exists())

        # Create ticket via admin-enabled station view, edit status, then delete
        ticket = Ticket.objects.create(
            station=station_est,
            equipment='Groupe électrogène',
            description='Panne démarrage',
            urgency=Ticket.Urgency.URGENTE,
        )
        resp = self.client.post(
            reverse('maintenance:admin_ticket_edit', args=[ticket.id]),
            {
                'station': station_est.id,
                'equipment': 'Groupe électrogène 50kVA',
                'urgency': Ticket.Urgency.NORMALE,
                'status': Ticket.Status.ARCHIVEE,
                'description': 'Corrigé et archivé',
            },
        )
        self.assertRedirects(resp, reverse('maintenance:admin_dashboard'))
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.ARCHIVEE)
        self.assertIsNotNone(ticket.archived_at)

        self.client.post(reverse('maintenance:admin_ticket_delete', args=[ticket.id]))
        self.assertFalse(Ticket.objects.filter(pk=ticket.id).exists())


class SeedDemoCommandTests(TestCase):
    def test_seed_demo_is_idempotent(self):
        call_command('seed_demo')
        call_command('seed_demo')

        self.assertEqual(Station.objects.count(), 3)
        self.assertEqual(User.objects.count(), 7)
        self.assertEqual(Ticket.objects.count(), 2)
        self.assertEqual(InterventionReport.objects.count(), 1)
        admin = User.objects.get(username='admin')
        self.assertTrue(admin.is_admin_user)
        self.assertTrue(admin.check_password('demo1234'))
