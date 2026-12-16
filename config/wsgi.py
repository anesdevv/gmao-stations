"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
app = application


def _ensure_vercel_sqlite_initialized() -> None:
    """Run migrations and demo seeding on ephemeral /tmp/db.sqlite3 if needed."""
    is_vercel = os.environ.get('VERCEL') == '1' or bool(os.environ.get('VERCEL_URL'))
    if not is_vercel or os.environ.get('DATABASE_URL'):
        return

    from django.core.management import call_command
    from django.db import connection

    existing_tables = set(connection.introspection.table_names())
    if 'maintenance_user' not in existing_tables:
        call_command('migrate', interactive=False, verbosity=0)
        call_command('seed_demo', verbosity=0)


_ensure_vercel_sqlite_initialized()
