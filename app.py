import os

from loanly import create_app

if os.environ.get("VERCEL") == "1":
    if not os.environ.get("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in the Vercel project environment variables.")
    if not any(
        os.environ.get(name)
        for name in ("DATABASE_URL", "POSTGRES_URL", "DATABASE_URL_UNPOOLED")
    ):
        raise RuntimeError(
            "Connect a PostgreSQL database and set DATABASE_URL in Vercel."
        )

app = create_app()
