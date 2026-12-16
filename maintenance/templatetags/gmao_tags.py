from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

STATUS_STYLES = {
    'DECLAREE': ('gmao-badge--declared', 'Déclarée', 1),
    'TRANSMISE_TECHNIQUE': ('gmao-badge--transmitted', 'Transmise au Technique', 2),
    'EQUIPE_ASSIGNEE': ('gmao-badge--assigned', 'Équipe assignée', 3),
    'RAPPORT_SOUMIS': ('gmao-badge--submitted', 'Rapport soumis', 4),
    'ARCHIVEE': ('gmao-badge--archived', 'Archivée', 5),
}

URGENCY_STYLES = {
    'NORMALE': ('gmao-badge--normal', 'Normale'),
    'URGENTE': ('gmao-badge--urgent', 'Urgente'),
}


@register.simple_tag
def status_badge(status: str):
    modifier, label, _ = STATUS_STYLES.get(status, ('gmao-badge--normal', status, 1))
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


@register.simple_tag
def ticket_progress(status: str):
    _, label, step = STATUS_STYLES.get(status, ('gmao-badge--normal', status, 1))
    pips = []
    for idx in range(1, 6):
        if step == 5 or idx < step:
            cls = 'stage-pip is-done'
        elif idx == step:
            cls = 'stage-pip is-current'
        else:
            cls = 'stage-pip'
        pips.append(f'<span class="{cls}"></span>')
    return format_html(
        '<div class="stage-track" title="Étape {}/5 : {}" aria-label="Étape {} sur 5 : {}">{}</div>',
        step,
        label,
        step,
        label,
        mark_safe(''.join(pips)),
    )
