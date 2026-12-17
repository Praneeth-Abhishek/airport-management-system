# Resume entry

**Airport Management System** | Python, SQL (SQLite), FastAPI, pytest, GitHub Actions
*github.com/Praneeth-Abhishek/airport-management-system*

- Designed a normalized 7-table relational database for flights, aircraft, passengers and bookings,
  with foreign keys, CHECK constraints and indexes for route and date search.
- Enforced business rules inside the database with triggers (overbooking prevention, cascading
  cancellations, audit logging) and partial unique indexes that let cancelled seats be rebooked.
- Built a multi-stop route finder using a recursive SQL CTE that returns connecting itineraries
  with minimum and maximum layover times.
- Wrote analytics queries using CTEs and window functions for seat occupancy and revenue share
  per airline.
- Exposed the system through a FastAPI REST API with 16 endpoints, request validation and
  OpenAPI/Swagger docs, plus a command-line client sharing one service layer.
- Wrote 32 automated pytest tests covering constraints, triggers, business logic and the API,
  run on every push with GitHub Actions CI (ruff lint + tests).

### Shorter version (2 bullets)

- Built a flight booking system on a normalized SQLite database with triggers, views, partial
  indexes and a recursive-CTE route finder for multi-stop itineraries.
- Exposed it through a FastAPI REST API (16 endpoints) with 32 pytest tests and GitHub Actions CI.
