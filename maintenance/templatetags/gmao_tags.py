from django import template
from django.utils.html import format_html

register = template.Library()

STATUS_STYLES = {
    'DECLAREE': ('bg-amber-100 text-amber-800 border-amber-200', 'Déclarée'),
    'TRANSMISE_TECHNIQUE': ('bg-sky-100 text-sky-800 border-sky-200', 'Transmise au Technique'),
    'EQUIPE_ASSIGNEE': ('bg-indigo-100 text-indigo-800 border-indigo-200', 'Équipe assignée'),
    'RAPPORT_SOUMIS': ('bg-teal-100 text-teal-800 border-teal-200', 'Rapport soumis'),
    'ARCHIVEE': ('bg-emerald-100 text-emerald-800 border-emerald-200', 'Archivée'),
}

URGENCY_STYLES = {
    'NORMALE': ('bg-slate-100 text-slate-700 border-slate-200', 'Normale'),
    'URGENTE': ('bg-red-100 text-red-800 border-red-200', 'Urgente'),
}


@register.simple_tag
def status_badge(status: str):
    classes, label = STATUS_STYLES.get(
        status,
        ('bg-slate-100 text-slate-700 border-slate-200', status),
    )
    return format_html(
        '<span class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold {}">{}</span>',
        classes,
        label,
    )


@register.simple_tag
def urgency_badge(urgency: str):
    classes, label = URGENCY_STYLES.get(
        urgency,
        ('bg-slate-100 text-slate-700 border-slate-200', urgency),
    )
    return format_html(
        '<span class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold {}">{}</span>',
        classes,
        label,
    )
