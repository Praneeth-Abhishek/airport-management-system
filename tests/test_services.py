import pytest

from airport import services as svc


def test_search_direct_flights(conn):
    flights = svc.list_flights(conn, "hyd", "del", "2026-12-20")
    assert [f["flight_no"] for f in flights] == ["6E201"]


def test_book_with_auto_seat(conn):
    b = svc.book_seat(conn, 7, "P1000004")
    assert b["seat"] == "1C"  # 1A, 1B taken
    assert b["status"] == "Confirmed"


def test_book_taken_seat(conn):
    with pytest.raises(svc.Conflict, match="already taken"):
        svc.book_seat(conn, 1, "P1000004", "12A")


def test_book_same_passenger_twice(conn):
    with pytest.raises(svc.Conflict, match="already booked"):
        svc.book_seat(conn, 1, "P1000001", "20A")


def test_book_full_flight(conn):
    svc.book_seat(conn, 7, "P1000004")
    with pytest.raises(svc.Conflict, match="Flight is full"):
        svc.book_seat(conn, 7, "P1000005")


def test_book_unknown_passenger_or_flight(conn):
    with pytest.raises(svc.NotFound):
        svc.book_seat(conn, 1, "NOPE")
    with pytest.raises(svc.NotFound):
        svc.book_seat(conn, 999, "P1000004")


def test_invalid_seat(conn):
    with pytest.raises(svc.InvalidInput):
        svc.book_seat(conn, 1, "P1000004", "ZZ")


def test_cancel_and_rebook(conn):
    svc.cancel_booking(conn, 1)  # Asha, flight 1, seat 12A
    with pytest.raises(svc.Conflict):
        svc.cancel_booking(conn, 1)
    assert svc.book_seat(conn, 1, "P1000004", "12A")["seat"] == "12A"


def test_add_passenger_duplicate_passport(conn):
    p = svc.add_passenger(conn, "New Person", "x123456", "new@example.com")
    assert p["passport_no"] == "X123456"
    with pytest.raises(svc.Conflict):
        svc.add_passenger(conn, "Someone Else", "X123456")


def test_update_status_and_history(conn):
    svc.update_flight_status(conn, 2, "delayed")
    svc.update_flight_status(conn, 2, "Boarding")
    history = svc.flight_status_history(conn, 2)
    assert [(h["old_status"], h["new_status"]) for h in history] == [
        ("Scheduled", "Delayed"), ("Delayed", "Boarding")]
    with pytest.raises(svc.InvalidInput):
        svc.update_flight_status(conn, 2, "Teleported")


def test_route_finder_finds_connections(conn):
    routes = svc.find_routes(conn, "HYD", "LHR", "2026-12-20", max_stops=2)
    found = {r["route"]: r for r in routes}
    assert "HYD>DEL>LHR" in found          # 6E201 then AI111
    assert "HYD>BOM>DXB>LHR" in found      # 6E305, 6E1451, EK2
    assert found["HYD>DEL>LHR"]["flights"] == "6E201, AI111"
    assert found["HYD>DEL>LHR"]["total_price"] == 5400 + 45000
    assert routes[0]["stops"] <= routes[-1]["stops"]


def test_route_finder_respects_max_stops(conn):
    routes = svc.find_routes(conn, "HYD", "LHR", "2026-12-20", max_stops=1)
    assert {r["route"] for r in routes} == {"HYD>DEL>LHR"}


def test_route_finder_skips_short_connections(conn):
    # HYD->BLR lands 08:10; BLR->DEL leaves 10:00 (ok). Make the gap 20 minutes.
    conn.execute("UPDATE flights SET departure = '2026-12-20 08:30' WHERE flight_no = 'AI505'")
    routes = svc.find_routes(conn, "HYD", "DEL", "2026-12-20", max_stops=1)
    assert "HYD>BLR>DEL" not in {r["route"] for r in routes}


def test_revenue_report_percentages_sum_to_100(conn):
    report = svc.report_revenue(conn)
    assert report[0]["airline"] == "Air India"
    assert round(sum(r["pct_of_total"] for r in report)) == 100
