"""Shared DATABASES helpers for Supabase / serverless PostgreSQL.

Supabase's Vercel integration exposes a pooled URL (``POSTGRES_URL``) for the
application and a direct URL (``POSTGRES_URL_NON_POOLING``) for schema work.
Both are built here so production, release and checks behave identically.
"""
import dj_database_url
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def _without_pgbouncer_flag(url):
    """Drop Supabase's client hint before passing query options to psycopg2.

    Supabase connection URLs may append ``pgbouncer=true``. That flag is not a
    libpq/psycopg2 connection option, so dj-database-url otherwise forwards it
    to the driver and every request fails with an invalid connection option.
    The pooler is selected by the URL host and port; the flag is unnecessary.
    """
    parts = urlsplit(url)
    query = urlencode([
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.lower() != "pgbouncer"
    ])
    return urlunsplit(parts._replace(query=query))


def database_config_from_url(url, *, conn_max_age=0, sslmode="require"):
    """Build one Django DATABASES entry from a DATABASE_URL-style string."""
    config = dj_database_url.parse(
        _without_pgbouncer_flag(url), conn_max_age=conn_max_age
    )
    engine = str(config.get("ENGINE", ""))

    if engine.endswith("postgresql"):
        options = config.setdefault("OPTIONS", {})
        options["sslmode"] = sslmode
        # Supabase shared pooler in transaction mode returns the connection to
        # the pool after every transaction; server-side cursors cannot survive
        # that. Django documents DISABLE_SERVER_SIDE_CURSORS for this case.
        config["DISABLE_SERVER_SIDE_CURSORS"] = True
        # requirements.txt pins psycopg2, which binds parameters client-side
        # and therefore never creates server-side prepared statements. If the
        # driver is later switched to psycopg3, turn its automatic prepares off
        # so the transaction pooler cannot return "prepared statement exists".
        try:
            import psycopg  # noqa: F401
        except ImportError:
            pass
        else:
            options.setdefault("prepare_threshold", None)

    config["CONN_HEALTH_CHECKS"] = True
    return config
