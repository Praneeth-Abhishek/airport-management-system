"""Menu-driven command-line app.

Run:  uv run airport            (creates airport.db with sample data on first run)
      uv run airport --reset    (rebuilds the database)
"""

import argparse
import sqlite3
from collections.abc import Callable, Iterable

from . import services as svc
from .db import DEFAULT_DB_PATH, open_database


def show(rows: Iterable[dict], empty: str = "No results.") -> None:
    """Print a list of dicts as a text table."""
    rows = list(rows)
    if not rows:
        print(empty)
        return
    headers = list(rows[0].keys())
    data = [["" if r[h] is None else str(r[h]) for h in headers] for r in rows]
    widths = [max(len(h), *(len(row[i]) for row in data)) for i, h in enumerate(headers)]
    print(" | ".join(h.ljust(w) for h, w in zip(headers, widths, strict=True)))
    print("-+-".join("-" * w for w in widths))
    for row in data:
        print(" | ".join(v.ljust(w) for v, w in zip(row, widths, strict=True)))
    print(f"({len(data)} row{'s' if len(data) != 1 else ''})")


def ask(prompt: str, required: bool = True) -> str:
    while True:
        value = input(prompt).strip()
        if value or not required:
            return value
        print("  Please enter a value.")


def ask_int(prompt: str) -> int:
    while True:
        value = input(prompt).strip()
        if value.isdigit():
            return int(value)
        print("  Please enter a number.")


# ---------------------------------------------------------------- menu actions

def list_flights(conn):
    show(
        {k: f[k] for k in ("flight_id", "flight_no", "airline", "origin", "destination",
                           "departure", "arrival", "price", "status", "seats_left")}
        for f in svc.list_flights(conn)
    )


def search_flights(conn):
    origin = ask("From (airport code, e.g. HYD): ")
    dest = ask("To (airport code, e.g. DEL): ")
    date = ask("Date YYYY-MM-DD (blank = any): ", required=False) or None
    show(
        ({k: f[k] for k in ("flight_id", "flight_no", "airline", "departure", "arrival",
                            "price", "status", "seats_left")}
         for f in svc.list_flights(conn, origin, dest, date)),
        "No direct flights on that route. Try the route finder.",
    )


def route_finder(conn):
    origin = ask("From: ")
    dest = ask("To: ")
    date = ask("Date YYYY-MM-DD (blank = any): ", required=False) or None
    stops = ask("Max stops (0-3, default 1): ", required=False) or "1"
    routes = svc.find_routes(conn, origin, dest, date, int(stops) if stops.isdigit() else 1)
    show(({k: v for k, v in r.items() if k != "flight_ids"} for r in routes),
         "No itineraries found.")


def list_airports(conn):
    show(svc.list_airports(conn))


def manifest(conn):
    show(svc.flight_manifest(conn, ask_int("Flight id: ")), "No bookings for that flight.")


def add_passenger(conn):
    p = svc.add_passenger(
        conn,
        ask("Full name: "),
        ask("Passport no: "),
        ask("Email (optional): ", required=False),
        ask("Phone (optional): ", required=False),
    )
    print(f"Passenger added with id {p['passenger_id']}.")


def book(conn):
    b = svc.book_seat(
        conn,
        ask_int("Flight id: "),
        ask("Passenger passport no: "),
        ask("Seat (blank = pick for me): ", required=False),
    )
    print(f"Booked! Booking {b['booking_id']}: {b['full_name']} on {b['flight_no']}, "
          f"seat {b['seat']}.")


def cancel(conn):
    b = svc.cancel_booking(conn, ask_int("Booking id: "))
    print(f"Booking {b['booking_id']} cancelled. Seat {b['seat']} is free again.")


def update_status(conn):
    flight_id = ask_int("Flight id: ")
    print("Statuses:", ", ".join(svc.FLIGHT_STATUSES))
    f = svc.update_flight_status(conn, flight_id, ask("New status: "))
    print(f"{f['flight_no']} is now {f['status']}.")


def status_history(conn):
    show(svc.flight_status_history(conn, ask_int("Flight id: ")), "No status changes yet.")


def reports(conn):
    print("== Seat occupancy ==")
    show(svc.report_occupancy(conn))
    print("\n== Revenue by airline ==")
    show(svc.report_revenue(conn))
    print("\n== Departures per airport ==")
    show(svc.report_departures(conn))


def run_sql(conn):
    print("Type a SQL query ending with ;  (blank line to go back)")
    lines: list[str] = []
    while True:
        line = input("sql> " if not lines else "...> ")
        if not line.strip() and not lines:
            return
        lines.append(line)
        if line.rstrip().endswith(";"):
            break
    try:
        cur = conn.execute("\n".join(lines))
        if cur.description:
            show(dict(r) for r in cur.fetchall())
        else:
            conn.commit()
            print(f"OK, {cur.rowcount} row(s) affected.")
    except sqlite3.Error as e:
        print(f"SQL error: {e}")


MENU: list[tuple[str, Callable]] = [
    ("List all flights", list_flights),
    ("Search direct flights", search_flights),
    ("Route finder (connections)", route_finder),
    ("List airports", list_airports),
    ("Passenger manifest for a flight", manifest),
    ("Add passenger", add_passenger),
    ("Book a ticket", book),
    ("Cancel a booking", cancel),
    ("Update flight status", update_status),
    ("Flight status history", status_history),
    ("Reports", reports),
    ("Run your own SQL", run_sql),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Airport Management System")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="SQLite file (default airport.db)")
    parser.add_argument("--reset", action="store_true", help="rebuild with sample data")
    args = parser.parse_args()

    conn = open_database(args.db, reset=args.reset)
    try:
        while True:
            print("\n===== Airport Management System =====")
            for i, (label, _) in enumerate(MENU, 1):
                print(f"{i:>2}. {label}")
            print(" 0. Exit")
            choice = input("Choose: ").strip()
            if choice == "0":
                break
            if not (choice.isdigit() and 1 <= int(choice) <= len(MENU)):
                print("Invalid choice.")
                continue
            print()
            try:
                MENU[int(choice) - 1][1](conn)
            except svc.ServiceError as e:
                print(f"Error: {e}")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        conn.close()
        print("Goodbye!")


if __name__ == "__main__":
    main()
