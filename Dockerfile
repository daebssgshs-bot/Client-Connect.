FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
RUN useradd --create-home app && chown -R app:app /app
USER app
WORKDIR /app/backend

EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn cc.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2"]
