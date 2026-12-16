from django import template
from django.utils.html import format_html

register = template.Library()

STATUS_STYLES = {
    'DECLAREE': ('gmao-badge--declared', 'Déclarée'),
    'TRANSMISE_TECHNIQUE': ('gmao-badge--transmitted', 'Transmise au Technique'),
    'EQUIPE_ASSIGNEE': ('gmao-badge--assigned', 'Équipe assignée'),
    'RAPPORT_SOUMIS': ('gmao-badge--submitted', 'Rapport soumis'),
    'ARCHIVEE': ('gmao-badge--archived', 'Archivée'),
}

URGENCY_STYLES = {
    'NORMALE': ('gmao-badge--normal', 'Normale'),
    'URGENTE': ('gmao-badge--urgent', 'Urgente'),
}


@register.simple_tag
def status_badge(status: str):
    modifier, label = STATUS_STYLES.get(status, ('gmao-badge--normal', status))
    return format_html(
        '<span class="gmao-badge {}"><span class="gmao-dot" aria-hidden="true"></span>{}</span>',
        modifier,
        label,
    )


@register.simple_tag
def urgency_badge(urgency: str):
    modifier, label = URGENCY_STYLES.get(urgency, ('gmao-badge--normal', urgency))
    return format_html(
        '<span class="gmao-badge {}"><span class="gmao-dot" aria-hidden="true"></span>{}</span>',
        modifier,
        label,
    )
