# ClientConnect backend (core)
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py test core
    python manage.py runserver
SQLite is used unless DB_NAME (and DB_USER, DB_PASSWORD, DB_HOST) select PostgreSQL.
Send `Authorization: Token <token>` using the token from POST /api/login.
Endpoints are listed in cc/urls.py.
Not built yet: web app, mobile app, invoices/payments, notifications, feedback, reports,
platform admin, availability hours, Row-Level Security, rate limiting.
