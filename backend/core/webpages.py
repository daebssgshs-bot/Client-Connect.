from pathlib import Path

from django.http import HttpResponse

WEB = Path(__file__).parent / "web"
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}


def page(request, name):
    """Serve one of the web app's files. `name` comes from urls.py, never from the request."""
    file = WEB / name
    response = HttpResponse(file.read_bytes(), content_type=f"{TYPES[file.suffix]}; charset=utf-8")
    response["Cache-Control"] = "no-cache"
    response["Content-Security-Policy"] = "default-src 'self'; frame-ancestors *"
    return response
