import os

from backend.main import app

if os.getenv("VERCEL"):
    app.frontend("/", directory="dist")
