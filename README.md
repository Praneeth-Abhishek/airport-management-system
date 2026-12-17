# ✈️ Airport Management System

A flight booking and airport operations system built on a **normalized SQLite database**,
with a **FastAPI REST API**, a **command-line app**, and an automated **pytest** suite run in **GitHub Actions CI**.

Most business rules live in the database itself (constraints, triggers, partial unique indexes),
so they hold no matter which client writes the data.

![Python](https://img.shields.io/badge/Python-3.12-blue) ![SQLite](https://img.shields.io/badge/SQLite-3-lightgrey) ![FastAPI](https://img.shields.io/badge/FastAPI-REST-green) ![Tests](https://img.shields.io/badge/tests-32%20passing-brightgreen)

## Features

- **Flight search** by route and date, with live seat availability
- **Route finder** for direct *and* connecting itineraries (up to 3 stops) using a **recursive CTE**
  with realistic layover rules (45 min to 12 h)
- **Booking engine** with automatic seat assignment, cancellation and rebooking
- **Overbooking protection** enforced by a database trigger
- **Flight status workflow**: cancelling a flight automatically cancels its bookings
- **Audit log** of every status change, written by a trigger
- **Reports**: seat occupancy, revenue share per airline (CTE + window function), departures per airport
- **REST API** with interactive Swagger docs, input validation and proper HTTP error codes
- **CLI** with a menu and a built-in SQL prompt

## Database design

```mermaid
erDiagram
    AIRPORTS  ||--o{ FLIGHTS : "origin / destination"
    AIRLINES  ||--o{ AIRCRAFT : owns
    AIRLINES  ||--o{ FLIGHTS : operates
    AIRCRAFT  ||--o{ FLIGHTS : "flown by"
    FLIGHTS   ||--o{ BOOKINGS : has
    PASSENGERS ||--o{ BOOKINGS : makes
    FLIGHTS   ||--o{ FLIGHT_STATUS_LOG : "audited in"

    AIRPORTS { text code PK "IATA e.g. HYD"  text name  text city  text country }
    AIRLINES { text code PK  text name UK  text country }
    AIRCRAFT { int aircraft_id PK  text registration UK  text model  int seats  text airline_code FK }
    FLIGHTS { int flight_id PK  text flight_no  text airline_code FK  int aircraft_id FK  text origin FK  text destination FK  text departure  text arrival  real price  text status }
    PASSENGERS { int passenger_id PK  text full_name  text passport_no UK  text email  text phone }
    BOOKINGS { int booking_id PK  int flight_id FK  int passenger_id FK  text seat  text status  text booked_at }
    FLIGHT_STATUS_LOG { int log_id PK  int flight_id FK  text old_status  text new_status  text changed_at }
```

| SQL feature | Where |
|---|---|
| Primary/foreign keys, `UNIQUE`, `CHECK` constraints | every table in [schema.sql](src/airport/sql/schema.sql) |
| **Partial unique indexes** (only confirmed bookings hold a seat) | `uq_bookings_seat`, `uq_bookings_passenger` |
| **Triggers** | `trg_no_overbooking`, `trg_cancel_flight`, `trg_log_status` |
| **Views** | `flight_details`, `flight_occupancy` |
| **Recursive CTE** | route finder in [services.py](src/airport/services.py) |
| **Window functions** | revenue share, price ranking in [queries.sql](src/airport/sql/queries.sql) |
| Indexes for search | route and departure-time indexes |

[queries.sql](src/airport/sql/queries.sql) has 14 example analytical queries
(joins, `GROUP BY`/`HAVING`, subqueries, date functions, CTEs, window functions).

## Project structure

```
src/airport/
  sql/schema.sql     tables, indexes, triggers, views
  sql/seed.sql       sample data (8 airports, 4 airlines, 14 flights)
  sql/queries.sql    example analytical queries
  db.py              connection + setup
  services.py        business logic (shared by API and CLI)
  api.py             FastAPI REST API
  cli.py             menu-driven command-line app
tests/               32 pytest tests: schema rules, services, API
.github/workflows/   CI: ruff lint + tests on every push
```

## Getting started

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                 # install dependencies
uv run airport-api      # REST API  ->  open http://127.0.0.1:8000/docs
uv run airport          # command-line app
uv run airport --reset  # rebuild the database with sample data
uv run pytest           # run the tests
```

The database file (`airport.db`) is created with sample data on first run.

## API

| Method | Endpoint | What it does |
|---|---|---|
| GET | `/airports` | List airports |
| GET | `/flights?origin=&destination=&date=` | Search flights |
| GET | `/flights/{id}` | Flight details and seats left |
| PATCH | `/flights/{id}/status` | Change status (cancelling cascades to bookings) |
| GET | `/flights/{id}/history` | Status audit log |
| GET | `/flights/{id}/passengers` | Passenger manifest |
| GET | `/routes?origin=&destination=&date=&max_stops=` | Direct and connecting itineraries |
| POST | `/passengers` | Register a passenger |
| GET | `/passengers/{id}/bookings` | A passenger's trips |
| POST | `/bookings` | Book a seat (auto-assigns if blank) |
| DELETE | `/bookings/{id}` | Cancel a booking |
| GET | `/reports/occupancy` · `/reports/revenue` · `/reports/departures` | Reports |

Errors use standard codes: `404` not found, `409` conflict (seat taken, flight full), `422` invalid input.

Example: find ways to get from Hyderabad to London on 20 Dec with up to 2 stops:

```bash
curl "http://127.0.0.1:8000/routes?origin=HYD&destination=LHR&date=2026-12-20&max_stops=2"
```
