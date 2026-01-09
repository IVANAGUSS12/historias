# HISTORIAS-CLINICAS — Gestor Documental CEMIC (Django)

Plataforma de auditoría de internaciones y gestor documental (PDF/Imágenes) con:
- Internaciones (modelo legacy `HistoriaClinica`) con **múltiples internaciones por DNI**
- Documentos categorizados + visor integrado
- Notas internas
- Timeline (historial de eventos)
- Roles y permisos (Admin / Auditor interno / Cobertura / Solo lectura)
- Preparado para **PostgreSQL** y deploy en **Google Cloud Run**

---

## 1) Requisitos

- Python 3.11+ (recomendado 3.12)
- PostgreSQL (en prod)
- (Opcional) Docker

Instalación de dependencias:

```bash
pip install -r requirements.txt
```

---

## 2) Variables de entorno

### Desarrollo (SQLite)
No requiere variables obligatorias.

### Producción (Cloud Run / PostgreSQL)
- `SECRET_KEY` (obligatoria)
- `DEBUG` = `0`
- `ALLOWED_HOSTS` = `*` (o lista separada por coma)
- `DATABASE_URL` = `postgres://USER:PASS@HOST:5432/DBNAME`
- `CSRF_TRUSTED_ORIGINS` (si aplica, lista separada por coma, ej. `https://miapp-xxxxx.a.run.app`)
- `API_TOKEN` (token simple para endpoints `/api/*`, header `X-API-TOKEN`)

---

## 3) Migraciones

```bash
python manage.py makemigrations
python manage.py migrate
```

> Nota: se incluye una migración de transición `0002_refactor_internaciones` para incorporar nuevos campos y modelos sin romper datos existentes.

---

## 4) Correr local

```bash
python manage.py runserver
```

Login:
- Usá un usuario existente o creá uno:
```bash
python manage.py createsuperuser
```

---

## 5) Estructura (resumen)

- `nucleo/`
  - `models.py`: Paciente, HistoriaClinica (internación), DocumentoAdjunto, Nota, HistorialInternacion, PerfilUsuario, Cobertura
  - `views.py`: panel, listados, detalle, carga masiva, admin usuarios, API básica
  - `permissions.py`: reglas de acceso por rol/cobertura
  - `templates/nucleo/`: UI (Bootstrap 5 + theme CEMIC)
- `static/`
  - `css/theme.css`: design tokens + componentes
  - `js/ui.js`: interacciones mínimas (visor, etc.)

---

## 6) Deploy en Google Cloud Run (Docker)

Build:

```bash
gcloud builds submit --tag gcr.io/PROJECT_ID/historias-clinicas
```

Deploy:

```bash
gcloud run deploy historias-clinicas \
  --image gcr.io/PROJECT_ID/historias-clinicas \
  --region southamerica-east1 \
  --set-env-vars DEBUG=0,SECRET_KEY=...,DATABASE_URL=...,ALLOWED_HOSTS=*,API_TOKEN=... \
  --allow-unauthenticated
```

---

## 7) Endpoints clave

- Panel: `/panel/`
- Listados:
  - `/historias/sin-auditar/`
  - `/historias/auditadas/`
  - `/historias/retenidas/`
- Detalle: `/historia/<id>/`
- Usuarios (solo admin/superuser): `/admin-usuarios/`
- API (token):
  - `/api/internaciones/`
  - `/api/internaciones/<id>/`
