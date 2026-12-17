"""REST API built with FastAPI.

Run:  uv run airport-api        then open http://127.0.0.1:8000/docs
"""

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field

from . import __version__
from . import services as svc
from .db import DEFAULT_DB_PATH, connect, open_database

DateParam = Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}-\d{2}$", examples=["2026-12-20"])]
CodeParam = Annotated[str, Query(min_length=3, max_length=3, examples=["HYD"])]


# ---------------------------------------------------------------- request models

class PassengerIn(BaseModel):
    full_name: str = Field(min_length=1, examples=["Asha Rao"])
    passport_no: str = Field(min_length=5, max_length=20, examples=["P2000001"])
    email: EmailStr | None = None
    phone: str | None = None


class BookingIn(BaseModel):
    flight_id: int = Field(examples=[1])
    passport_no: str = Field(examples=["P1000004"])
    seat: str | None = Field(default=None, examples=["15C"], description="Blank = auto-assign")


class StatusIn(BaseModel):
    status: str = Field(examples=["Delayed"], description=", ".join(svc.FLIGHT_STATUSES))


# ---------------------------------------------------------------- app factory

def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    app = FastAPI(
        title="Airport Management System API",
        version=__version__,
        description="Flights, passengers, bookings and reports on a SQLite database.",
    )
    open_database(db_path).close()  # create schema + sample data on first run

    def get_conn() -> Iterator[sqlite3.Connection]:
        conn = connect(db_path)
        try:
            yield conn
        finally:
            conn.close()

    Conn = Annotated[sqlite3.Connection, Depends(get_conn)]

    @app.exception_handler(svc.ServiceError)
    async def service_error(_: Request, exc: svc.ServiceError) -> JSONResponse:
        code = {svc.NotFound: 404, svc.Conflict: 409, svc.InvalidInput: 422}.get(type(exc), 400)
        return JSONResponse(status_code=code, content={"detail": str(exc)})

    @app.get("/", include_in_schema=False)
    def root():
        return {"name": app.title, "version": __version__, "docs": "/docs"}

    # airports & flights
    @app.get("/airports", tags=["airports"])
    def airports(conn: Conn):
        return svc.list_airports(conn)

    @app.get("/flights", tags=["flights"])
    def flights(
        conn: Conn,
        origin: Annotated[str | None, Query(max_length=3)] = None,
        destination: Annotated[str | None, Query(max_length=3)] = None,
        date: DateParam = None,
    ):
        return svc.list_flights(conn, origin, destination, date)

    @app.get("/flights/{flight_id}", tags=["flights"])
    def flight(conn: Conn, flight_id: int):
        return svc.get_flight(conn, flight_id)

    @app.patch("/flights/{flight_id}/status", tags=["flights"])
    def set_status(conn: Conn, flight_id: int, body: StatusIn):
        return svc.update_flight_status(conn, flight_id, body.status)

    @app.get("/flights/{flight_id}/history", tags=["flights"])
    def status_history(conn: Conn, flight_id: int):
        return svc.flight_status_history(conn, flight_id)

    @app.get("/flights/{flight_id}/passengers", tags=["flights"])
    def manifest(conn: Conn, flight_id: int):
        return svc.flight_manifest(conn, flight_id)

    @app.get("/routes", tags=["flights"], summary="Find direct and connecting itineraries")
    def routes(
        conn: Conn,
        origin: CodeParam,
        destination: CodeParam,
        date: DateParam = None,
        max_stops: Annotated[int, Query(ge=0, le=3)] = 1,
    ):
        return svc.find_routes(conn, origin, destination, date, max_stops)

    # passengers & bookings
    @app.post("/passengers", status_code=201, tags=["passengers"])
    def create_passenger(conn: Conn, body: PassengerIn):
        return svc.add_passenger(conn, body.full_name, body.passport_no, body.email, body.phone)

    @app.get("/passengers/{passenger_id}", tags=["passengers"])
    def passenger(conn: Conn, passenger_id: int):
        return svc.get_passenger(conn, passenger_id)

    @app.get("/passengers/{passenger_id}/bookings", tags=["passengers"])
    def passenger_bookings(conn: Conn, passenger_id: int):
        return svc.passenger_bookings(conn, passenger_id)

    @app.post("/bookings", status_code=201, tags=["bookings"])
    def create_booking(conn: Conn, body: BookingIn):
        return svc.book_seat(conn, body.flight_id, body.passport_no, body.seat)

    @app.get("/bookings/{booking_id}", tags=["bookings"])
    def booking(conn: Conn, booking_id: int):
        return svc.get_booking(conn, booking_id)

    @app.delete("/bookings/{booking_id}", tags=["bookings"], summary="Cancel a booking")
    def cancel_booking(conn: Conn, booking_id: int):
        return svc.cancel_booking(conn, booking_id)

    # reports
    @app.get("/reports/occupancy", tags=["reports"])
    def occupancy(conn: Conn):
        return svc.report_occupancy(conn)

    @app.get("/reports/revenue", tags=["reports"])
    def revenue(conn: Conn):
        return svc.report_revenue(conn)

    @app.get("/reports/departures", tags=["reports"])
    def departures(conn: Conn):
        return svc.report_departures(conn)

    return app


def run() -> None:
    import uvicorn

    uvicorn.run(create_app(), host="127.0.0.1", port=8000)


if __name__ == "__main__":
    run()
