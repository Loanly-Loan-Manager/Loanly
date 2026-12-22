import os

from loanly import create_app

if os.environ.get("VERCEL") == "1":
    os.environ.setdefault("DATABASE_PATH", "/tmp/loanly.sqlite")
    if not os.environ.get("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in the Vercel project environment variables.")

app = create_app()
