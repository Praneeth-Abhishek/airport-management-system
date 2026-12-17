"""Business logic. Every function takes an open connection and returns plain dicts,
so the same code serves the REST API, the CLI and the tests."""

import re
import sqlite3
from typing import Any

FLIGHT_STATUSES = ("Scheduled", "Boarding", "Departed", "Arrived", "Delayed", "Cancelled")
SEAT_PATTERN = re.compile(r"^[1-9]\d?[A-K]$")
SEAT_LETTERS = "ABCDEF"

# A connection must leave at least 45 minutes and at most 12 hours between flights.
MIN_CONNECTION_MIN = 45
MAX_CONNECTION_MIN = 12 * 60

Row = dict[str, Any]


class ServiceError(Exception):
    """Base class for errors the user should see."""


class NotFound(ServiceError):
    pass


class Conflict(ServiceError):
    pass


class InvalidInput(ServiceError):
    pass


def _rows(cur: sqlite3.Cursor) -> list[Row]:
    return [dict(r) for r in cur.fetchall()]


def _one(cur: sqlite3.Cursor) -> Row | None:
    row = cur.fetchone()
    return dict(row) if row else None


# ------------------------------------------------------------------ airports / flights

def list_airports(conn: sqlite3.Connection) -> list[Row]:
    return _rows(conn.execute("SELECT * FROM airports ORDER BY code"))


def list_flights(
    conn: sqlite3.Connection,
    origin: str | None = None,
    destination: str | None = None,
    date: str | None = None,
) -> list[Row]:
    sql = (
        "SELECT d.*, o.available AS seats_left FROM flight_details d "
        "JOIN flight_occupancy o ON o.flight_id = d.flight_id WHERE 1 = 1"
    )
    params: list[Any] = []
    if origin:
        sql += " AND d.origin = ?"
        params.append(origin.upper())
    if destination:
        sql += " AND d.destination = ?"
        params.append(destination.upper())
    if date:
        sql += " AND date(d.departure) = ?"
        params.append(date)
    return _rows(conn.execute(sql + " ORDER BY d.departure", params))


def get_flight(conn: sqlite3.Connection, flight_id: int) -> Row:
    flight = _one(conn.execute(
        "SELECT d.*, o.capacity, o.booked, o.available AS seats_left FROM flight_details d "
        "JOIN flight_occupancy o ON o.flight_id = d.flight_id WHERE d.flight_id = ?",
        (flight_id,),
    ))
    if flight is None:
        raise NotFound(f"Flight {flight_id} not found")
    return flight


def update_flight_status(conn: sqlite3.Connection, flight_id: int, status: str) -> Row:
    status = status.strip().capitalize()
    if status not in FLIGHT_STATUSES:
        raise InvalidInput(f"Status must be one of: {', '.join(FLIGHT_STATUSES)}")
    get_flight(conn, flight_id)
    with conn:
        conn.execute("UPDATE flights SET status = ? WHERE flight_id = ?", (status, flight_id))
    return get_flight(conn, flight_id)


def flight_status_history(conn: sqlite3.Connection, flight_id: int) -> list[Row]:
    get_flight(conn, flight_id)
    return _rows(conn.execute(
        "SELECT old_status, new_status, changed_at FROM flight_status_log "
        "WHERE flight_id = ? ORDER BY log_id",
        (flight_id,),
    ))


def flight_manifest(conn: sqlite3.Connection, flight_id: int) -> list[Row]:
    get_flight(conn, flight_id)
    return _rows(conn.execute(
        "SELECT b.booking_id, p.full_name, p.passport_no, b.seat, b.status "
        "FROM bookings b JOIN passengers p ON p.passenger_id = b.passenger_id "
        "WHERE b.flight_id = ? ORDER BY b.status, b.seat",
        (flight_id,),
    ))


ROUTE_SQL = f"""
WITH RECURSIVE trips(path, last_dest, last_arrival, first_dep, total_price, stops,
                     flight_list, id_list) AS (
    SELECT origin || '>' || destination, destination, arrival, departure, price, 0,
           flight_no, CAST(flight_id AS TEXT)
    FROM flights
    WHERE origin = :origin AND status <> 'Cancelled'
      AND (:date IS NULL OR date(departure) = :date)
    UNION ALL
    SELECT t.path || '>' || f.destination, f.destination, f.arrival, t.first_dep,
           t.total_price + f.price, t.stops + 1,
           t.flight_list || ', ' || f.flight_no, t.id_list || ',' || f.flight_id
    FROM trips t JOIN flights f ON f.origin = t.last_dest
    WHERE t.last_dest <> :destination
      AND t.stops < :max_stops
      AND f.status <> 'Cancelled'
      AND julianday(f.departure) >= julianday(t.last_arrival) + {MIN_CONNECTION_MIN} / 1440.0
      AND julianday(f.departure) <= julianday(t.last_arrival) + {MAX_CONNECTION_MIN} / 1440.0
      AND instr(t.path, f.destination) = 0
)
SELECT flight_list AS flights, id_list AS flight_ids, path AS route, stops,
       first_dep AS departure, last_arrival AS arrival, total_price,
       CAST(ROUND((julianday(last_arrival) - julianday(first_dep)) * 1440) AS INTEGER)
           AS total_minutes
FROM trips
WHERE last_dest = :destination
ORDER BY stops, total_price, total_minutes
"""


def find_routes(
    conn: sqlite3.Connection,
    origin: str,
    destination: str,
    date: str | None = None,
    max_stops: int = 1,
) -> list[Row]:
    """Direct and connecting itineraries, found with a recursive CTE."""
    if not 0 <= max_stops <= 3:
        raise InvalidInput("max_stops must be between 0 and 3")
    routes = _rows(conn.execute(ROUTE_SQL, {
        "origin": origin.upper(),
        "destination": destination.upper(),
        "date": date or None,
        "max_stops": max_stops,
    }))
    for r in routes:
        r["flight_ids"] = [int(x) for x in r["flight_ids"].split(",")]
    return routes


# ------------------------------------------------------------------ passengers / bookings

def add_passenger(
    conn: sqlite3.Connection,
    full_name: str,
    passport_no: str,
    email: str | None = None,
    phone: str | None = None,
) -> Row:
    if not full_name.strip() or not passport_no.strip():
        raise InvalidInput("Name and passport number are required")
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO passengers (full_name, passport_no, email, phone) VALUES (?, ?, ?, ?)",
                (full_name.strip(), passport_no.strip().upper(), email or None, phone or None),
            )
    except sqlite3.IntegrityError as e:
        if "passport_no" in str(e):
            raise Conflict("A passenger with that passport number already exists") from e
        raise InvalidInput(f"Invalid passenger details: {e}") from e
    return get_passenger(conn, cur.lastrowid)


def get_passenger(conn: sqlite3.Connection, passenger_id: int) -> Row:
    p = _one(conn.execute("SELECT * FROM passengers WHERE passenger_id = ?", (passenger_id,)))
    if p is None:
        raise NotFound(f"Passenger {passenger_id} not found")
    return p


def find_passenger_by_passport(conn: sqlite3.Connection, passport_no: str) -> Row:
    p = _one(conn.execute(
        "SELECT * FROM passengers WHERE passport_no = ?", (passport_no.strip().upper(),)
    ))
    if p is None:
        raise NotFound(f"No passenger with passport {passport_no}")
    return p


def passenger_bookings(conn: sqlite3.Connection, passenger_id: int) -> list[Row]:
    get_passenger(conn, passenger_id)
    return _rows(conn.execute(
        "SELECT b.booking_id, b.seat, b.status, d.flight_no, d.origin, d.destination, "
        "d.departure FROM bookings b JOIN flight_details d ON d.flight_id = b.flight_id "
        "WHERE b.passenger_id = ? ORDER BY d.departure",
        (passenger_id,),
    ))


def next_free_seat(conn: sqlite3.Connection, flight_id: int) -> str:
    """First free seat in order 1A, 1B ... 1F, 2A ..."""
    taken = {r["seat"] for r in conn.execute(
        "SELECT seat FROM bookings WHERE flight_id = ? AND status = 'Confirmed'", (flight_id,)
    )}
    for row in range(1, 100):
        for letter in SEAT_LETTERS:
            if (seat := f"{row}{letter}") not in taken:
                return seat
    raise Conflict("No free seat")


def get_booking(conn: sqlite3.Connection, booking_id: int) -> Row:
    b = _one(conn.execute(
        "SELECT b.booking_id, b.flight_id, d.flight_no, d.origin, d.destination, d.departure, "
        "p.passenger_id, p.full_name, b.seat, b.status, b.booked_at "
        "FROM bookings b JOIN flight_details d ON d.flight_id = b.flight_id "
        "JOIN passengers p ON p.passenger_id = b.passenger_id WHERE b.booking_id = ?",
        (booking_id,),
    ))
    if b is None:
        raise NotFound(f"Booking {booking_id} not found")
    return b


def book_seat(
    conn: sqlite3.Connection, flight_id: int, passport_no: str, seat: str | None = None
) -> Row:
    """Book a seat. Capacity and cancelled-flight checks are enforced by a DB trigger."""
    get_flight(conn, flight_id)
    passenger = find_passenger_by_passport(conn, passport_no)
    seat = (seat or "").strip().upper() or next_free_seat(conn, flight_id)
    if not SEAT_PATTERN.match(seat):
        raise InvalidInput("Seat must look like 12A (row 1-99, letter A-K)")
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO bookings (flight_id, passenger_id, seat) VALUES (?, ?, ?)",
                (flight_id, passenger["passenger_id"], seat),
            )
    except sqlite3.IntegrityError as e:
        msg = str(e)
        if "Flight is" in msg:            # raised by trg_no_overbooking
            raise Conflict(msg) from e
        if "bookings.seat" in msg:
            raise Conflict(f"Seat {seat} is already taken") from e
        if "bookings.passenger_id" in msg:
            raise Conflict("Passenger is already booked on this flight") from e
        raise InvalidInput(msg) from e
    return get_booking(conn, cur.lastrowid)


def cancel_booking(conn: sqlite3.Connection, booking_id: int) -> Row:
    booking = get_booking(conn, booking_id)
    if booking["status"] == "Cancelled":
        raise Conflict("Booking is already cancelled")
    with conn:
        conn.execute("UPDATE bookings SET status = 'Cancelled' WHERE booking_id = ?", (booking_id,))
    return get_booking(conn, booking_id)


# ------------------------------------------------------------------ reports

def report_occupancy(conn: sqlite3.Connection) -> list[Row]:
    return _rows(conn.execute("SELECT * FROM flight_occupancy ORDER BY pct_full DESC, flight_id"))


def report_revenue(conn: sqlite3.Connection) -> list[Row]:
    return _rows(conn.execute(
        """
        WITH airline_revenue AS (
            SELECT al.code, al.name AS airline, COUNT(b.booking_id) AS tickets,
                   SUM(f.price) AS revenue
            FROM bookings b
            JOIN flights f   ON f.flight_id = b.flight_id
            JOIN airlines al ON al.code = f.airline_code
            WHERE b.status = 'Confirmed'
            GROUP BY al.code
        )
        SELECT airline, tickets, revenue,
               ROUND(100.0 * revenue / SUM(revenue) OVER (), 1) AS pct_of_total
        FROM airline_revenue ORDER BY revenue DESC
        """
    ))


def report_departures(conn: sqlite3.Connection) -> list[Row]:
    return _rows(conn.execute(
        "SELECT a.code, a.city, COUNT(f.flight_id) AS departures "
        "FROM airports a LEFT JOIN flights f ON f.origin = a.code "
        "GROUP BY a.code ORDER BY departures DESC, a.code"
    ))
