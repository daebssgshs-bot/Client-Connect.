# ClientConnect

ClientConnect is a multi-tenant client relationship and service management system
for small service businesses in Ghana.

## Run locally

Docker Compose starts PostgreSQL and the Django API:

```sh
docker compose up --build
```

The API is available at `http://localhost:8000`. Health: `/health/`.

To run tests without Docker, install `requirements.txt`, then from `backend/` run:

```sh
DEBUG=1 python manage.py test core
```

SQLite is used when PostgreSQL settings are absent. In production, set `SECRET_KEY`
and configure `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` (or
Railway's corresponding `PG*` variables). `DEBUG` defaults to off.

Authentication currently uses DRF token authentication. Send
`Authorization: Token <token>` with the token returned by `POST /api/login`.

## Railway

`railway.json` and `Dockerfile` configure the API service and its health check.
Create a Railway PostgreSQL service, link it to the API service, and set a strong
`SECRET_KEY` and an `ALLOWED_HOSTS` value for the deployed domain. The application
reads Railway's `PGDATABASE`, `PGUSER`, `PGPASSWORD`, `PGHOST`, and `PGPORT`
variables. Deployment applies migrations before starting the API.

The Railway account is not linked from this workspace yet. The Railway CLI must be
installed and authenticated before a project can be linked or deployed.
