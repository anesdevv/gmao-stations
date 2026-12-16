from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .decorators import role_required
from .forms import (
    AdminTicketUpdateForm,
    AdminUserCreateForm,
    AdminUserUpdateForm,
    InterventionReportSubmitForm,
    StationForm,
    TechnicianAssignForm,
    TicketCreateForm,
)
from .models import InterventionReport, Station, Ticket, User


def _redirect_for_user(user: User):
    target = user.get_dashboard_url_name()
    if target:
        return redirect(target)
    if user.is_staff or user.is_superuser:
        return redirect('admin:index')
    raise PermissionDenied("Aucun rôle opérationnel n'est attribué à votre compte.")


def health_check(request):
    """Simple healthcheck endpoint returning HTTP 200."""
    return JsonResponse({'status': 'ok'})


def home_redirect(request):
    """Route authenticated users directly to their role-specific dashboard."""
    if not request.user.is_authenticated:
        return redirect('maintenance:login')
    return _redirect_for_user(request.user)


def login_view(request):
    """Single authentication page for all four GMAO roles."""
    if request.user.is_authenticated:
        return _redirect_for_user(request.user)

    error_message = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return _redirect_for_user(user)
        error_message = "Identifiant ou mot de passe incorrect."

    return render(
        request,
        'maintenance/login.html',
        {
            'error_message': error_message,
            'next': request.GET.get('next', ''),
        },
    )


@require_POST
def logout_view(request):
    """Log out the current user and return to the login page."""
    logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('maintenance:login')


@role_required(User.Role.STATION)
def station_dashboard(request):
    """Station workspace: log new breakdowns and monitor station tickets."""
    all_stations = Station.objects.all() if request.user.is_admin_user else None
    station = request.user.station
    if station is None and request.user.is_admin_user:
        selected_id = request.POST.get('station_id') or request.GET.get('station')
        if selected_id:
            station = get_object_or_404(Station, pk=selected_id)
        else:
            station = Station.objects.first()

    if station is None:
        messages.warning(request, "Aucune station n'est encore enregistrée.")
        return redirect('maintenance:admin_dashboard')

    if request.method == 'POST':
        form = TicketCreateForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.station = station
            ticket.status = Ticket.Status.DECLAREE
            ticket.save()
            messages.success(
                request,
                f"Panne {ticket.reference} enregistrée et transmise au Département Commerce.",
            )
            if request.user.is_admin_user:
                return redirect(f"{request.path}?station={station.id}")
            return redirect('maintenance:station_dashboard')
        active_tab = 'declarer'
    else:
        form = TicketCreateForm()
        tab_param = request.GET.get('tab', 'carnet')
        active_tab = tab_param if tab_param in ('carnet', 'declarer') else 'carnet'

    tickets = Ticket.objects.filter(station=station).select_related('station')
    return render(
        request,
        'maintenance/station_dashboard.html',
        {
            'station': station,
            'all_stations': all_stations,
            'form': form,
            'tickets': tickets,
            'active_tab': active_tab,
            'open_count': tickets.exclude(status=Ticket.Status.ARCHIVEE).count(),
            'archived_count': tickets.filter(status=Ticket.Status.ARCHIVEE).count(),
        },
    )


@role_required(User.Role.COMMERCE)
def commerce_dashboard(request):
    """Département Commerce dashboard: validate incoming breakdowns and archive reports."""
    declared_tickets = Ticket.objects.filter(
        status=Ticket.Status.DECLAREE
    ).select_related('station')
    submitted_reports = Ticket.objects.filter(
        status=Ticket.Status.RAPPORT_SOUMIS
    ).select_related('station', 'report')

    tab_param = request.GET.get('tab', 'valider')
    active_tab = tab_param if tab_param in ('valider', 'archiver') else 'valider'

    return render(
        request,
        'maintenance/commerce_dashboard.html',
        {
            'declared_tickets': declared_tickets,
            'submitted_reports': submitted_reports,
            'active_tab': active_tab,
        },
    )


@role_required(User.Role.COMMERCE)
@require_POST
def commerce_forward_ticket(request, ticket_id: int):
    """Validate a DECLAREE breakdown and forward it to Département Technique."""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    if ticket.status != Ticket.Status.DECLAREE:
        messages.error(
            request,
            f"Le ticket {ticket.reference} n'est plus au statut « Déclarée ».",
        )
        return redirect('maintenance:commerce_dashboard')

    ticket.status = Ticket.Status.TRANSMISE_TECHNIQUE
    ticket.forwarded_at = timezone.now()
    ticket.save(update_fields=['status', 'forwarded_at'])
    messages.success(
        request,
        f"Ticket {ticket.reference} validé et transmis au Département Technique.",
    )
    return redirect('maintenance:commerce_dashboard')


@role_required(User.Role.COMMERCE)
@require_POST
def commerce_archive_ticket(request, ticket_id: int):
    """Forward a completed RAPPORT_SOUMIS ticket to permanent archive."""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    if ticket.status != Ticket.Status.RAPPORT_SOUMIS:
        messages.error(
            request,
            f"Le ticket {ticket.reference} n'est pas en attente d'archivage.",
        )
        return redirect('maintenance:commerce_dashboard')

    ticket.status = Ticket.Status.ARCHIVEE
    ticket.archived_at = timezone.now()
    ticket.save(update_fields=['status', 'archived_at'])
    messages.success(
        request,
        f"Rapport {ticket.reference} archivé définitivement dans l'historique Technique.",
    )
    if request.POST.get('next_tab') == 'archiver':
        return redirect(f"{reverse('maintenance:commerce_dashboard')}?tab=archiver")
    return redirect('maintenance:commerce_dashboard')


def _technique_context(request, invalid_ticket_id=None, invalid_form=None):
    pending_tickets = Ticket.objects.filter(
        status=Ticket.Status.TRANSMISE_TECHNIQUE
    ).select_related('station')

    query = request.GET.get('q', '').strip()
    station_filter = request.GET.get('station', '').strip()

    archived_tickets = Ticket.objects.filter(
        status=Ticket.Status.ARCHIVEE
    ).select_related('station', 'report')

    if query:
        archived_tickets = archived_tickets.filter(
            Q(reference__icontains=query)
            | Q(station__name__icontains=query)
            | Q(station__code__icontains=query)
            | Q(equipment__icontains=query)
        )
    if station_filter:
        archived_tickets = archived_tickets.filter(station_id=station_filter)

    if invalid_ticket_id is not None:
        active_tab = 'affecter'
    elif query or station_filter or request.GET.get('tab') == 'archives':
        active_tab = 'archives'
    else:
        active_tab = 'affecter'

    return {
        'pending_tickets': pending_tickets,
        'archived_tickets': archived_tickets,
        'stations': Station.objects.all(),
        'query': query,
        'station_filter': station_filter,
        'active_tab': active_tab,
        'default_assign_form': TechnicianAssignForm(),
        'invalid_ticket_id': invalid_ticket_id,
        'invalid_form': invalid_form,
    }


@role_required(User.Role.TECHNIQUE)
def technique_dashboard(request):
    """Département Technique dashboard: dispatch field crews and search archived reports."""
    return render(request, 'maintenance/technique_dashboard.html', _technique_context(request))


@role_required(User.Role.TECHNIQUE)
@require_POST
def technique_assign_ticket(request, ticket_id: int):
    """Assign Groupe Technique and planned tools to a TRANSMISE_TECHNIQUE ticket."""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    if ticket.status != Ticket.Status.TRANSMISE_TECHNIQUE:
        messages.error(
            request,
            f"Le ticket {ticket.reference} n'est plus en attente d'affectation.",
        )
        return redirect('maintenance:technique_dashboard')

    existing_report = InterventionReport.objects.filter(ticket=ticket).first()
    form = TechnicianAssignForm(request.POST, instance=existing_report)
    if form.is_valid():
        report = form.save(commit=False)
        report.ticket = ticket
        report.save()
        ticket.status = Ticket.Status.EQUIPE_ASSIGNEE
        ticket.save(update_fields=['status'])
        messages.success(
            request,
            f"Équipe et outillage affectés au ticket {ticket.reference}.",
        )
        return redirect('maintenance:technique_dashboard')

    messages.error(request, "Veuillez renseigner l'équipe technique et l'outillage prévu.")
    return render(
        request,
        'maintenance/technique_dashboard.html',
        _technique_context(request, invalid_ticket_id=ticket.id, invalid_form=form),
    )


@role_required(User.Role.GROUPE_TECHNIQUE)
def groupe_dashboard(request):
    """Groupe Technique view: list assigned interventions waiting for field repair."""
    assigned_tickets = Ticket.objects.filter(
        status=Ticket.Status.EQUIPE_ASSIGNEE
    ).select_related('station', 'report')

    return render(
        request,
        'maintenance/groupe_dashboard.html',
        {
            'assigned_tickets': assigned_tickets,
            'urgent_count': assigned_tickets.filter(urgency=Ticket.Urgency.URGENTE).count(),
        },
    )


@role_required(User.Role.GROUPE_TECHNIQUE)
def groupe_submit_report(request, ticket_id: int):
    """Groupe Technique form to fill and submit the InterventionReport."""
    ticket = get_object_or_404(
        Ticket.objects.select_related('station', 'report'),
        pk=ticket_id,
    )
    if ticket.status != Ticket.Status.EQUIPE_ASSIGNEE:
        messages.error(
            request,
            f"Le ticket {ticket.reference} n'est pas en cours d'intervention.",
        )
        return redirect('maintenance:groupe_dashboard')

    report = getattr(ticket, 'report', None)
    if report is None:
        raise Http404("Aucune fiche d'affectation associée à ce ticket.")

    if request.method == 'POST':
        form = InterventionReportSubmitForm(request.POST, instance=report)
        if form.is_valid():
            saved_report = form.save(commit=False)
            saved_report.submitted_at = timezone.now()
            saved_report.save()
            ticket.status = Ticket.Status.RAPPORT_SOUMIS
            ticket.save(update_fields=['status'])
            messages.success(
                request,
                f"Rapport d'intervention pour {ticket.reference} soumis au Département Commerce.",
            )
            return redirect('maintenance:groupe_dashboard')
    else:
        form = InterventionReportSubmitForm(instance=report)

    return render(
        request,
        'maintenance/groupe_report_form.html',
        {
            'ticket': ticket,
            'report': report,
            'form': form,
        },
    )


@login_required
def report_detail(request, ticket_id: int):
    """Formal A4 printable Rapport d'intervention view with strict role checks."""
    ticket = get_object_or_404(
        Ticket.objects.select_related('station', 'report'),
        pk=ticket_id,
    )
    user = request.user

    if user.is_admin_user:
        pass
    elif user.role == User.Role.STATION:
        if ticket.station_id != user.station_id or ticket.status != Ticket.Status.ARCHIVEE:
            raise PermissionDenied(
                "Vous ne pouvez consulter que les rapports archivés de votre station."
            )
    elif user.role not in (User.Role.COMMERCE, User.Role.TECHNIQUE):
        raise PermissionDenied("Vous n'avez pas l'autorisation de consulter ce rapport.")

    report = getattr(ticket, 'report', None)
    if report is None or (
        not user.is_admin_user
        and ticket.status not in (Ticket.Status.RAPPORT_SOUMIS, Ticket.Status.ARCHIVEE)
    ):
        raise Http404("Le rapport d'intervention n'a pas encore été soumis.")

    back_url_name = user.get_dashboard_url_name() or 'maintenance:home'
    return render(
        request,
        'maintenance/report_print.html',
        {
            'ticket': ticket,
            'report': report,
            'back_url_name': back_url_name,
        },
    )


def _admin_dashboard_context(request, user_form=None, station_form=None, active_tab=None):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    station_filter = request.GET.get('station', '').strip()

    tickets = Ticket.objects.select_related('station', 'report').all()
    if query:
        tickets = tickets.filter(
            Q(reference__icontains=query)
            | Q(equipment__icontains=query)
            | Q(station__name__icontains=query)
            | Q(station__code__icontains=query)
        )
    if status_filter:
        tickets = tickets.filter(status=status_filter)
    if station_filter:
        tickets = tickets.filter(station_id=station_filter)

    if active_tab is None:
        if query or status_filter or station_filter:
            active_tab = 'tickets'
        else:
            tab_param = request.GET.get('tab', 'apercu')
            active_tab = (
                tab_param
                if tab_param in ('apercu', 'utilisateurs', 'stations', 'tickets')
                else 'apercu'
            )

    users = User.objects.select_related('station').order_by('role', 'username')
    stations = Station.objects.annotate(
        ticket_count=Count('tickets', distinct=True),
        user_count=Count('users', distinct=True),
    ).order_by('code')

    return {
        'users': users,
        'stations': stations,
        'tickets': tickets,
        'recent_tickets': Ticket.objects.select_related('station').all()[:5],
        'user_form': user_form or AdminUserCreateForm(),
        'station_form': station_form or StationForm(),
        'query': query,
        'status_filter': status_filter,
        'station_filter': station_filter,
        'active_tab': active_tab,
        'status_choices': Ticket.Status.choices,
        'stats': {
            'total_users': users.count(),
            'active_users': users.filter(is_active=True).count(),
            'total_stations': stations.count(),
            'total_tickets': Ticket.objects.count(),
            'open_tickets': Ticket.objects.exclude(status=Ticket.Status.ARCHIVEE).count(),
            'archived_tickets': Ticket.objects.filter(status=Ticket.Status.ARCHIVEE).count(),
        },
    }


def _redirect_admin_tab(request, default_tab: str = ''):
    next_tab = request.POST.get('next_tab', '').strip()
    if next_tab in ('utilisateurs', 'stations', 'tickets'):
        return redirect(f"{reverse('maintenance:admin_dashboard')}?tab={next_tab}")
    if default_tab in ('utilisateurs', 'stations', 'tickets'):
        return redirect(f"{reverse('maintenance:admin_dashboard')}?tab={default_tab}")
    return redirect('maintenance:admin_dashboard')


@role_required(User.Role.ADMIN)
def admin_dashboard(request):
    """Full administrative control center for accounts, stations, and tickets."""
    return render(request, 'maintenance/admin_dashboard.html', _admin_dashboard_context(request))


@role_required(User.Role.ADMIN)
@require_POST
def admin_user_create(request):
    """Create a new user account from the Admin control center."""
    form = AdminUserCreateForm(request.POST)
    if form.is_valid():
        new_user = form.save()
        messages.success(
            request,
            f"Compte « {new_user.username} » ({new_user.get_role_display()}) créé avec succès.",
        )
        return _redirect_admin_tab(request)

    messages.error(request, "Impossible de créer le compte : vérifiez les champs saisis.")
    return render(
        request,
        'maintenance/admin_dashboard.html',
        _admin_dashboard_context(request, user_form=form, active_tab='utilisateurs'),
    )


@role_required(User.Role.ADMIN)
def admin_user_edit(request, user_id: int):
    """Edit an existing user's role, station, active status, or password."""
    target_user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        form = AdminUserUpdateForm(request.POST, instance=target_user)
        if form.is_valid():
            updated_user = form.save(commit=False)
            if target_user.pk == request.user.pk and not updated_user.is_active:
                messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
            elif target_user.pk == request.user.pk and not updated_user.is_admin_user:
                messages.error(request, "Vous ne pouvez pas retirer votre propre rôle Administrateur.")
            else:
                updated_user.save()
                messages.success(request, f"Compte « {updated_user.username} » mis à jour.")
                return redirect('maintenance:admin_dashboard')
    else:
        form = AdminUserUpdateForm(instance=target_user)

    return render(
        request,
        'maintenance/admin_user_edit.html',
        {'form': form, 'target_user': target_user},
    )


@role_required(User.Role.ADMIN)
@require_POST
def admin_user_toggle(request, user_id: int):
    """Enable or disable a user account."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.pk == request.user.pk:
        messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
        return redirect('maintenance:admin_dashboard')

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=['is_active'])
    state_label = "activé" if target_user.is_active else "désactivé"
    messages.success(request, f"Compte « {target_user.username} » {state_label}.")
    return _redirect_admin_tab(request)


@role_required(User.Role.ADMIN)
@require_POST
def admin_user_delete(request, user_id: int):
    """Delete a user account (excluding the currently logged-in admin)."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.pk == request.user.pk:
        messages.error(request, "Vous ne pouvez pas supprimer votre propre compte.")
        return redirect('maintenance:admin_dashboard')

    username = target_user.username
    target_user.delete()
    messages.success(request, f"Compte « {username} » supprimé.")
    return _redirect_admin_tab(request)


@role_required(User.Role.ADMIN)
@require_POST
def admin_station_create(request):
    """Create a new station from the Admin control center."""
    form = StationForm(request.POST)
    if form.is_valid():
        station = form.save()
        messages.success(request, f"Station « {station.name} ({station.code}) » ajoutée.")
        return _redirect_admin_tab(request)

    messages.error(request, "Impossible d'ajouter la station : vérifiez les champs.")
    return render(
        request,
        'maintenance/admin_dashboard.html',
        _admin_dashboard_context(request, station_form=form, active_tab='stations'),
    )


@role_required(User.Role.ADMIN)
def admin_station_edit(request, station_id: int):
    """Edit an existing station's code, name, or location."""
    station = get_object_or_404(Station, pk=station_id)
    if request.method == 'POST':
        form = StationForm(request.POST, instance=station)
        if form.is_valid():
            form.save()
            messages.success(request, f"Station « {station.name} » mise à jour.")
            return redirect('maintenance:admin_dashboard')
    else:
        form = StationForm(instance=station)

    return render(
        request,
        'maintenance/admin_station_edit.html',
        {'form': form, 'station': station},
    )


@role_required(User.Role.ADMIN)
@require_POST
def admin_station_delete(request, station_id: int):
    """Delete a station."""
    station = get_object_or_404(Station, pk=station_id)
    label = str(station)
    station.delete()
    messages.success(request, f"Station « {label} » supprimée.")
    return _redirect_admin_tab(request)


@role_required(User.Role.ADMIN)
def admin_ticket_edit(request, ticket_id: int):
    """Edit any ticket's metadata or status directly."""
    ticket = get_object_or_404(Ticket.objects.select_related('station'), pk=ticket_id)
    if request.method == 'POST':
        form = AdminTicketUpdateForm(request.POST, instance=ticket)
        if form.is_valid():
            updated = form.save(commit=False)
            now = timezone.now()
            if updated.status == Ticket.Status.TRANSMISE_TECHNIQUE and not updated.forwarded_at:
                updated.forwarded_at = now
            if updated.status == Ticket.Status.ARCHIVEE and not updated.archived_at:
                updated.archived_at = now
            updated.save()
            messages.success(request, f"Ticket {updated.reference} mis à jour.")
            return redirect('maintenance:admin_dashboard')
    else:
        form = AdminTicketUpdateForm(instance=ticket)

    return render(
        request,
        'maintenance/admin_ticket_edit.html',
        {'form': form, 'ticket': ticket},
    )


@role_required(User.Role.ADMIN)
@require_POST
def admin_ticket_delete(request, ticket_id: int):
    """Delete a ticket."""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    ref = ticket.reference
    ticket.delete()
    messages.success(request, f"Ticket {ref} supprimé.")
    return _redirect_admin_tab(request)
