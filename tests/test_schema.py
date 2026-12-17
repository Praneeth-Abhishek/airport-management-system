"""Constraints, triggers and views enforced by the database itself."""

import sqlite3

import pytest


def insert_flight(conn, origin="HYD", dest="DEL", dep="2026-12-25 10:00", arr="2026-12-25 12:00"):
    conn.execute(
        "INSERT INTO flights (flight_no, airline_code, aircraft_id, origin, destination, "
        "departure, arrival, price) VALUES ('6E999', '6E', 2, ?, ?, ?, ?, 1000)",
        (origin, dest, dep, arr),
    )


def test_seed_data_loaded(conn):
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("airports", "airlines", "aircraft", "flights", "passengers", "bookings")}
    assert counts == {"airports": 8, "airlines": 4, "aircraft": 7,
                      "flights": 14, "passengers": 8, "bookings": 15}


def test_origin_cannot_equal_destination(conn):
    with pytest.raises(sqlite3.IntegrityError):
        insert_flight(conn, origin="HYD", dest="HYD")


def test_arrival_must_be_after_departure(conn):
    with pytest.raises(sqlite3.IntegrityError):
        insert_flight(conn, dep="2026-12-25 12:00", arr="2026-12-25 10:00")


def test_unknown_airport_rejected_by_foreign_key(conn):
    with pytest.raises(sqlite3.IntegrityError):
        insert_flight(conn, dest="XXX")


def test_bad_seat_format_rejected(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO bookings (flight_id, passenger_id, seat) VALUES (2, 1, 'Z9')")


def test_overbooking_trigger(conn):
    # flight 7 uses the 4-seat demo aircraft and already has 3 bookings
    conn.execute("INSERT INTO bookings (flight_id, passenger_id, seat) VALUES (7, 4, '2B')")
    with pytest.raises(sqlite3.IntegrityError, match="Flight is full"):
        conn.execute("INSERT INTO bookings (flight_id, passenger_id, seat) VALUES (7, 5, '3A')")


def test_cancelled_flight_cannot_be_booked(conn):
    with pytest.raises(sqlite3.IntegrityError, match="Flight is cancelled"):
        conn.execute("INSERT INTO bookings (flight_id, passenger_id, seat) VALUES (8, 1, '1A')")


def test_cancelling_flight_cancels_bookings_and_logs_change(conn):
    conn.execute("UPDATE flights SET status = 'Cancelled' WHERE flight_id = 1")
    statuses = {r[0] for r in conn.execute("SELECT status FROM bookings WHERE flight_id = 1")}
    assert statuses == {"Cancelled"}
    log = conn.execute(
        "SELECT old_status, new_status FROM flight_status_log WHERE flight_id = 1"
    ).fetchall()
    assert [tuple(r) for r in log] == [("Scheduled", "Cancelled")]


def test_cancelled_seat_can_be_rebooked(conn):
    conn.execute("UPDATE bookings SET status = 'Cancelled' WHERE flight_id = 1 AND seat = '12A'")
    conn.execute("INSERT INTO bookings (flight_id, passenger_id, seat) VALUES (1, 4, '12A')")


def test_occupancy_view(conn):
    row = conn.execute("SELECT * FROM flight_occupancy WHERE flight_id = 7").fetchone()
    assert (row["capacity"], row["booked"], row["available"]) == (4, 3, 1)
