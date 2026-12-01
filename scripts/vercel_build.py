"""Prepare the production database before Vercel activates the deployment."""
import os
import subprocess
import sys


def main():
    # Preview builds must never alter the live Supabase schema or seed data.
    if os.environ.get("VERCEL_ENV") != "production":
        print("Skipping production database preparation outside production.")
        return

    if not os.environ.get("POSTGRES_URL_NON_POOLING", "").strip():
        raise SystemExit(
            "Production deploy requires POSTGRES_URL_NON_POOLING from the "
            "Supabase integration."
        )

    subprocess.run(
        [
            sys.executable,
            "backend/manage.py",
            "prepare_new_database",
            "--settings=config.settings.release",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
