# Launch post draft

**X / Twitter**

Buddy punching is over.

I built Geo-Attendance: a Django API where every check-in carries GPS coordinates, and the server does the Haversine math against a geofence around your office before it says "present".

Inside the fence -> VERIFIED. Outside -> flagged.
JWT roles, multi-office, serverless on Vercel, open source.

github.com/myselfshravan/django-geo-attendance

**LinkedIn**

Most attendance systems trust a button. Mine trusts physics.

Geo-Attendance is an open-source Django REST API that verifies every check-in against a GPS geofence around your workplace. The phone sends its coordinates, the server computes the great-circle distance to the office, and the record is stamped VERIFIED or OUTSIDE_RANGE. No honor system.

What's inside:
- Multi-office geofences with per-site radius
- JWT auth with employee vs HR/admin roles
- Records locked to the caller, so nobody checks in for a colleague
- Device info captured for audit trails
- Vercel + Postgres ready, SQLite for local dev, tested in CI

Plug it into any mobile or web front end and you have location-verified attendance in an afternoon.

Code (MIT): https://github.com/myselfshravan/django-geo-attendance
