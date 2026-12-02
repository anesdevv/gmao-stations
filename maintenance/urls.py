from django.urls import path

from . import views

app_name = 'maintenance'

urlpatterns = [
    path('', views.home_redirect, name='home'),
    path('health', views.health_check, name='health'),
    path('health/', views.health_check, name='health_slash'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('station/', views.station_dashboard, name='station_dashboard'),
    path('commerce/', views.commerce_dashboard, name='commerce_dashboard'),
    path('commerce/forward/<int:ticket_id>/', views.commerce_forward_ticket, name='commerce_forward'),
    path('commerce/archive/<int:ticket_id>/', views.commerce_archive_ticket, name='commerce_archive'),
    path('technique/', views.technique_dashboard, name='technique_dashboard'),
    path('technique/assign/<int:ticket_id>/', views.technique_assign_ticket, name='technique_assign'),
    path('groupe/', views.groupe_dashboard, name='groupe_dashboard'),
    path('groupe/report/<int:ticket_id>/', views.groupe_submit_report, name='groupe_submit_report'),
    path('report/<int:ticket_id>/', views.report_detail, name='report_detail'),
    path('gestion/', views.admin_dashboard, name='admin_dashboard'),
    path('gestion/users/create/', views.admin_user_create, name='admin_user_create'),
    path('gestion/users/<int:user_id>/edit/', views.admin_user_edit, name='admin_user_edit'),
    path('gestion/users/<int:user_id>/toggle/', views.admin_user_toggle, name='admin_user_toggle'),
    path('gestion/users/<int:user_id>/delete/', views.admin_user_delete, name='admin_user_delete'),
    path('gestion/stations/create/', views.admin_station_create, name='admin_station_create'),
    path('gestion/stations/<int:station_id>/edit/', views.admin_station_edit, name='admin_station_edit'),
    path('gestion/stations/<int:station_id>/delete/', views.admin_station_delete, name='admin_station_delete'),
    path('gestion/tickets/<int:ticket_id>/edit/', views.admin_ticket_edit, name='admin_ticket_edit'),
    path('gestion/tickets/<int:ticket_id>/delete/', views.admin_ticket_delete, name='admin_ticket_delete'),
]
