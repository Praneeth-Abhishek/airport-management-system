-- Airport Management System - schema (SQLite)
PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS flight_details;
DROP VIEW IF EXISTS flight_occupancy;
DROP TABLE IF EXISTS flight_status_log;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS flights;
DROP TABLE IF EXISTS passengers;
DROP TABLE IF EXISTS aircraft;
DROP TABLE IF EXISTS airlines;
DROP TABLE IF EXISTS airports;

-- ---------------------------------------------------------------- tables

CREATE TABLE airports (
    code        TEXT PRIMARY KEY CHECK (length(code) = 3 AND code = upper(code)),  -- IATA, e.g. HYD
    name        TEXT NOT NULL,
    city        TEXT NOT NULL,
    country     TEXT NOT NULL
);

CREATE TABLE airlines (
    code        TEXT PRIMARY KEY CHECK (length(code) = 2),   -- IATA, e.g. AI
    name        TEXT NOT NULL UNIQUE,
    country     TEXT NOT NULL
);

CREATE TABLE aircraft (
    aircraft_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    registration  TEXT NOT NULL UNIQUE,                       -- e.g. VT-ANA
    model         TEXT NOT NULL,
    seats         INTEGER NOT NULL CHECK (seats > 0),
    airline_code  TEXT NOT NULL REFERENCES airlines(code)
);

CREATE TABLE flights (
    flight_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_no      TEXT NOT NULL,                             -- e.g. AI101
    airline_code   TEXT NOT NULL REFERENCES airlines(code),
    aircraft_id    INTEGER NOT NULL REFERENCES aircraft(aircraft_id),
    origin         TEXT NOT NULL REFERENCES airports(code),
    destination    TEXT NOT NULL REFERENCES airports(code),
    departure      TEXT NOT NULL,                             -- 'YYYY-MM-DD HH:MM' (local)
    arrival        TEXT NOT NULL,
    price          REAL NOT NULL CHECK (price >= 0),
    status         TEXT NOT NULL DEFAULT 'Scheduled'
                   CHECK (status IN ('Scheduled','Boarding','Departed','Arrived','Delayed','Cancelled')),
    CHECK (origin <> destination),
    CHECK (arrival > departure),
    UNIQUE (flight_no, departure)
);

CREATE TABLE passengers (
    passenger_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    passport_no   TEXT NOT NULL UNIQUE,
    email         TEXT CHECK (email IS NULL OR email LIKE '%_@_%._%'),
    phone         TEXT
);

CREATE TABLE bookings (
    booking_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_id     INTEGER NOT NULL REFERENCES flights(flight_id),
    passenger_id  INTEGER NOT NULL REFERENCES passengers(passenger_id),
    seat          TEXT NOT NULL CHECK (seat GLOB '[1-9][A-K]' OR seat GLOB '[1-9][0-9][A-K]'),
    booked_at     TEXT NOT NULL DEFAULT (datetime('now')),
    status        TEXT NOT NULL DEFAULT 'Confirmed'
                  CHECK (status IN ('Confirmed','Cancelled'))
);

-- Audit trail of every flight status change (filled by a trigger)
CREATE TABLE flight_status_log (
    log_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    flight_id   INTEGER NOT NULL REFERENCES flights(flight_id),
    old_status  TEXT NOT NULL,
    new_status  TEXT NOT NULL,
    changed_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- --------------------------------------------------------------- indexes

CREATE INDEX idx_flights_route     ON flights(origin, destination);
CREATE INDEX idx_flights_departure ON flights(departure);
CREATE INDEX idx_bookings_flight   ON bookings(flight_id);

-- Partial unique indexes: only *confirmed* bookings hold a seat, so a cancelled
-- seat can be booked again and a passenger can rebook after cancelling.
CREATE UNIQUE INDEX uq_bookings_seat
    ON bookings(flight_id, seat) WHERE status = 'Confirmed';
CREATE UNIQUE INDEX uq_bookings_passenger
    ON bookings(flight_id, passenger_id) WHERE status = 'Confirmed';

-- -------------------------------------------------------------- triggers

-- Block bookings on cancelled or full flights
CREATE TRIGGER trg_no_overbooking
BEFORE INSERT ON bookings
BEGIN
    SELECT RAISE(ABORT, 'Flight is cancelled')
    WHERE (SELECT status FROM flights WHERE flight_id = NEW.flight_id) = 'Cancelled';

    SELECT RAISE(ABORT, 'Flight is full')
    WHERE (SELECT COUNT(*) FROM bookings
           WHERE flight_id = NEW.flight_id AND status = 'Confirmed')
       >= (SELECT a.seats FROM flights f JOIN aircraft a ON a.aircraft_id = f.aircraft_id
           WHERE f.flight_id = NEW.flight_id);
END;

-- Cancelling a flight cancels all of its bookings
CREATE TRIGGER trg_cancel_flight
AFTER UPDATE OF status ON flights
WHEN NEW.status = 'Cancelled' AND OLD.status <> 'Cancelled'
BEGIN
    UPDATE bookings SET status = 'Cancelled'
    WHERE flight_id = NEW.flight_id AND status = 'Confirmed';
END;

-- Record every status change in the audit log
CREATE TRIGGER trg_log_status
AFTER UPDATE OF status ON flights
WHEN NEW.status <> OLD.status
BEGIN
    INSERT INTO flight_status_log (flight_id, old_status, new_status)
    VALUES (NEW.flight_id, OLD.status, NEW.status);
END;

-- ----------------------------------------------------------------- views

-- Readable flight list
CREATE VIEW flight_details AS
SELECT f.flight_id, f.flight_no, al.name AS airline,
       f.origin, o.city AS origin_city,
       f.destination, d.city AS destination_city,
       f.departure, f.arrival, f.price, f.status, ac.model AS aircraft
FROM flights f
JOIN airlines al ON al.code = f.airline_code
JOIN airports o  ON o.code  = f.origin
JOIN airports d  ON d.code  = f.destination
JOIN aircraft ac ON ac.aircraft_id = f.aircraft_id;

-- Seats booked vs capacity
CREATE VIEW flight_occupancy AS
SELECT f.flight_id, f.flight_no, f.departure, ac.seats AS capacity,
       COUNT(b.booking_id) AS booked,
       ac.seats - COUNT(b.booking_id) AS available,
       ROUND(100.0 * COUNT(b.booking_id) / ac.seats, 1) AS pct_full
FROM flights f
JOIN aircraft ac ON ac.aircraft_id = f.aircraft_id
LEFT JOIN bookings b ON b.flight_id = f.flight_id AND b.status = 'Confirmed'
GROUP BY f.flight_id;
