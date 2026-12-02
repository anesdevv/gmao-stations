from django import forms
from django.core.exceptions import ValidationError

from .models import InterventionReport, Station, Ticket, User

INPUT_CLASSES = (
    "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm "
    "text-slate-900 shadow-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
)
TEXTAREA_CLASSES = INPUT_CLASSES + " min-h-[90px]"


class TicketCreateForm(forms.ModelForm):
    """Form used by a station to declare a new technical breakdown."""

    class Meta:
        model = Ticket
        fields = ['equipment', 'urgency', 'description']
        labels = {
            'equipment': "Équipement en panne",
            'urgency': "Niveau d'urgence",
            'description': "Description de la panne",
        }
        widgets = {
            'equipment': forms.TextInput(attrs={
                'class': INPUT_CLASSES,
                'placeholder': "Ex : Volucompteur n°2, Compresseur d'air, Groupe électrogène...",
            }),
            'urgency': forms.Select(attrs={'class': INPUT_CLASSES}),
            'description': forms.Textarea(attrs={
                'class': TEXTAREA_CLASSES,
                'rows': 4,
                'placeholder': "Décrivez les symptômes observés, messages d'erreur, arrêt partiel ou total...",
            }),
        }


class TechnicianAssignForm(forms.ModelForm):
    """Form used by Département Technique to dispatch a Groupe Technique and tools."""

    class Meta:
        model = InterventionReport
        fields = ['technicians_names', 'planned_tools']
        labels = {
            'technicians_names': "Membres du Groupe Technique",
            'planned_tools': "Outils et matériel prévus",
        }
        widgets = {
            'technicians_names': forms.Textarea(attrs={
                'class': INPUT_CLASSES,
                'rows': 2,
                'placeholder': "Ex : Karim Benali, Yacine Mansouri",
                'required': True,
            }),
            'planned_tools': forms.Textarea(attrs={
                'class': INPUT_CLASSES,
                'rows': 2,
                'placeholder': "Ex : Multimètre, jeu de clés dynamométriques, kit joints...",
                'required': True,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['technicians_names'].required = True
        self.fields['planned_tools'].required = True


class InterventionReportSubmitForm(forms.ModelForm):
    """Form used by Groupe Technique to submit the completed InterventionReport."""

    started_at = forms.DateTimeField(
        label="Début de l'intervention",
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local', 'class': INPUT_CLASSES, 'required': True},
        ),
    )
    ended_at = forms.DateTimeField(
        label="Fin de l'intervention",
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local', 'class': INPUT_CLASSES, 'required': True},
        ),
    )

    class Meta:
        model = InterventionReport
        fields = [
            'technicians_names',
            'chef_station_name',
            'started_at',
            'ended_at',
            'parts_and_tools_used',
            'notes',
        ]
        labels = {
            'technicians_names': "Membres du Groupe Technique",
            'chef_station_name': "Nom du Chef de station",
            'parts_and_tools_used': "Pièces de rechange et outils utilisés",
            'notes': "Résumé de la réparation / Observations",
        }
        widgets = {
            'technicians_names': forms.Textarea(attrs={
                'class': INPUT_CLASSES,
                'rows': 2,
                'required': True,
            }),
            'chef_station_name': forms.TextInput(attrs={
                'class': INPUT_CLASSES,
                'placeholder': "Ex : M. Ahmed Khelifi",
                'required': True,
            }),
            'parts_and_tools_used': forms.Textarea(attrs={
                'class': TEXTAREA_CLASSES,
                'rows': 3,
                'placeholder': "Listez les pièces remplacées et les outils effectivement utilisés...",
                'required': True,
            }),
            'notes': forms.Textarea(attrs={
                'class': TEXTAREA_CLASSES,
                'rows': 3,
                'placeholder': "Détails de l'intervention, essais effectués, recommandations (optionnel)...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['technicians_names'].required = True
        self.fields['chef_station_name'].required = True
        self.fields['parts_and_tools_used'].required = True
        self.fields['notes'].required = False

    def clean(self):
        cleaned = super().clean()
        started = cleaned.get('started_at')
        ended = cleaned.get('ended_at')
        if started and ended and ended < started:
            raise ValidationError(
                "La date et l'heure de fin d'intervention doivent être postérieures au début."
            )
        return cleaned


class AdminUserCreateForm(forms.ModelForm):
    """Form used by Admin to create any operational or admin user account."""

    password = forms.CharField(
        label="Mot de passe",
        min_length=4,
        widget=forms.PasswordInput(attrs={
            'class': INPUT_CLASSES,
            'placeholder': "Minimum 4 caractères",
        }),
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role', 'station', 'is_active']
        labels = {
            'username': "Nom d'utilisateur",
            'first_name': "Prénom",
            'last_name': "Nom",
            'email': "Adresse e-mail",
            'role': "Rôle",
            'station': "Station (si rôle Station)",
            'is_active': "Compte actif",
        }
        widgets = {
            'username': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': "Ex : station_est"}),
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
            'role': forms.Select(attrs={'class': INPUT_CLASSES}),
            'station': forms.Select(attrs={'class': INPUT_CLASSES}),
            'is_active': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-slate-300 text-slate-900'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].required = True
        self.fields['role'].choices = [c for c in User.Role.choices]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        is_admin = user.role == User.Role.ADMIN
        user.is_staff = is_admin
        user.is_superuser = is_admin
        if commit:
            user.save()
        return user


class AdminUserUpdateForm(forms.ModelForm):
    """Form used by Admin to update an existing user account and optionally reset password."""

    new_password = forms.CharField(
        label="Nouveau mot de passe (optionnel)",
        required=False,
        min_length=4,
        widget=forms.PasswordInput(attrs={
            'class': INPUT_CLASSES,
            'placeholder': "Laisser vide pour ne pas modifier",
        }),
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role', 'station', 'is_active']
        labels = {
            'username': "Nom d'utilisateur",
            'first_name': "Prénom",
            'last_name': "Nom",
            'email': "Adresse e-mail",
            'role': "Rôle",
            'station': "Station (si rôle Station)",
            'is_active': "Compte actif",
        }
        widgets = {
            'username': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
            'role': forms.Select(attrs={'class': INPUT_CLASSES}),
            'station': forms.Select(attrs={'class': INPUT_CLASSES}),
            'is_active': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-slate-300 text-slate-900'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].required = True

    def save(self, commit=True):
        user = super().save(commit=False)
        new_pwd = self.cleaned_data.get('new_password')
        if new_pwd:
            user.set_password(new_pwd)
        is_admin = user.role == User.Role.ADMIN
        user.is_staff = is_admin
        user.is_superuser = is_admin
        if commit:
            user.save()
        return user


class StationForm(forms.ModelForm):
    """Form used by Admin to create or edit a station."""

    class Meta:
        model = Station
        fields = ['code', 'name', 'location']
        labels = {
            'code': "Code station",
            'name': "Nom de la station",
            'location': "Localisation",
        }
        widgets = {
            'code': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': "Ex : ST-04"}),
            'name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': "Ex : Station Est"}),
            'location': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': "Ex : Route de l'Est — Constantine"}),
        }


class AdminTicketUpdateForm(forms.ModelForm):
    """Form used by Admin to edit any ticket field or override status."""

    class Meta:
        model = Ticket
        fields = ['station', 'equipment', 'urgency', 'status', 'description']
        labels = {
            'station': "Station",
            'equipment': "Équipement en panne",
            'urgency': "Urgence",
            'status': "Statut",
            'description': "Description de la panne",
        }
        widgets = {
            'station': forms.Select(attrs={'class': INPUT_CLASSES}),
            'equipment': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'urgency': forms.Select(attrs={'class': INPUT_CLASSES}),
            'status': forms.Select(attrs={'class': INPUT_CLASSES}),
            'description': forms.Textarea(attrs={'class': TEXTAREA_CLASSES, 'rows': 4}),
        }
