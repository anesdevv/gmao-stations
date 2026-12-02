from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import InterventionReport, Station, Ticket, User


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'location')
    search_fields = ('code', 'name', 'location')
    ordering = ('code',)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'station', 'is_staff', 'is_active')
    list_filter = ('role', 'station', 'is_staff', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Rôle GMAO & Station', {'fields': ('role', 'station')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Rôle GMAO & Station', {'fields': ('role', 'station')}),
    )


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        'reference',
        'station',
        'equipment',
        'urgency',
        'status',
        'created_at',
        'forwarded_at',
        'archived_at',
    )
    list_filter = ('status', 'urgency', 'station')
    search_fields = ('reference', 'equipment', 'description', 'station__name', 'station__code')
    readonly_fields = ('reference', 'created_at')
    ordering = ('-created_at',)


@admin.register(InterventionReport)
class InterventionReportAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'chef_station_name', 'started_at', 'ended_at', 'submitted_at')
    search_fields = ('ticket__reference', 'technicians_names', 'chef_station_name')
    list_filter = ('submitted_at',)
