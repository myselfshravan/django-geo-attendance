# Geo-Attendance

**Attendance that checks where you are, not just who you are.** A Django REST API that verifies every check-in against a GPS geofence around your office, so "I'm at my desk" is proven by the phone, not the honor system.

[![CI](https://github.com/myselfshravan/django-geo-attendance/actions/workflows/ci.yml/badge.svg)](https://github.com/myselfshravan/django-geo-attendance/actions/workflows/ci.yml)
![Django](https://img.shields.io/badge/Django-4.2-092E20?logo=django)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)

## What it does

- **Geofenced check-in/check-out.** The client sends its latitude and longitude. The server computes the Haversine distance to the work location and stamps the record `VERIFIED` (inside the radius) or `OUTSIDE_RANGE`.
- **Multiple offices.** Each work location has its own center and radius in meters, and can be switched off without deleting history.
- **JWT auth with roles.** Employees see only their own records. Staff see everyone and are the only ones who can add or edit locations.
- **Tamper-resistant by design.** Attendance is always written against the caller's own employee profile, and the status field is read-only. Nobody can check in for a colleague or mark themselves verified.
- **Device fingerprinting.** Each record stores free-form `device_info` JSON for audit trails.
- **Serverless-ready.** Runs on Vercel with Postgres via `DATABASE_URL`, or SQLite locally with zero setup.

## How it works

```mermaid
sequenceDiagram
    participant App as Mobile / web client
    participant API as Django REST API
    participant DB as Postgres / SQLite
    App->>API: POST /api/token/ (username, password)
    API-->>App: JWT access + refresh
    App->>API: POST /api/attendance/mark_attendance/ {lat, lon, work_location}
    API->>DB: load WorkLocation (center, radius)
    API->>API: Haversine distance(check-in, office)
    alt distance <= radius
        API->>DB: save record status=VERIFIED
    else outside the fence
        API->>DB: save record status=OUTSIDE_RANGE
    end
    API-->>App: 201 Created + record
```

## Quickstart

```bash
git clone https://github.com/myselfshravan/django-geo-attendance.git
cd django-geo-attendance
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Get a token and add an office (as the superuser):

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/token/ -H 'content-type: application/json' \
  -d '{"username":"admin","password":"<your password>"}' | python -c 'import sys,json;print(json.load(sys.stdin)["access"])')

curl -X POST localhost:8000/api/locations/ -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"name":"HQ","address":"MG Road","latitude":12.9756,"longitude":77.6050,"radius":100}'
```

Create an employee (staff only), then log in as them and check in:

```bash
curl -X POST localhost:8000/api/employees/ -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"user":{"username":"asha","password":"<choose a password>"},"employee_id":"E001","department":"Eng","designation":"SDE"}'

# with asha's token:
curl -X POST localhost:8000/api/attendance/mark_attendance/ -H "Authorization: Bearer $ASHA_TOKEN" \
  -H 'content-type: application/json' \
  -d '{"attendance_type":"CHECK_IN","work_location":1,"latitude":12.9757,"longitude":77.6051}'
# -> {"status": "VERIFIED", ...}
```

Run the tests:

```bash
python manage.py test
```

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | dev-only fallback | **Set this in production.** |
| `DEBUG` | `True` | Set `False` in production. Also closes CORS to the allow-list. |
| `DATABASE_URL` | unset (SQLite) | `postgresql://user:pass@host:5432/db` switches to Postgres. |

Values can live in a local `.env` file (git-ignored).

## API

| Method | Path | Who | What |
| --- | --- | --- | --- |
| POST | `/api/token/` | anyone | Get JWT access + refresh tokens |
| POST | `/api/token/refresh/` | anyone | Refresh an access token |
| GET | `/api/employees/` | auth | List employees (staff: all, others: self) |
| POST | `/api/employees/` | auth | Create user + employee profile |
| GET | `/api/employees/me/` | auth | Current employee profile |
| GET | `/api/locations/` | auth | Active work locations (staff see all) |
| POST/PUT/DELETE | `/api/locations/{id}/` | staff | Manage work locations |
| GET | `/api/attendance/` | auth | Attendance records (staff: all, others: own) |
| POST | `/api/attendance/mark_attendance/` | auth | Check in or out with coordinates |
| GET | `/api/attendance/today/` | auth | Today's records for the caller |

The Django admin at `/admin/` gives HR filters by status, location and date.

## Tech stack

Django 4.2, Django REST Framework, SimpleJWT, django-cors-headers, Postgres or SQLite, Vercel serverless (`api/wsgi.py`), GitHub Actions CI.

## License

[MIT](LICENSE)
