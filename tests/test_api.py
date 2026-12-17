def test_list_flights(client):
    r = client.get("/flights", params={"origin": "HYD", "destination": "DEL"})
    assert r.status_code == 200
    assert r.json()[0]["flight_no"] == "6E201"


def test_get_missing_flight(client):
    assert client.get("/flights/999").status_code == 404


def test_booking_flow(client):
    r = client.post("/passengers", json={"full_name": "Test User", "passport_no": "T1234567",
                                         "email": "test@example.com"})
    assert r.status_code == 201

    r = client.post("/bookings", json={"flight_id": 2, "passport_no": "T1234567"})
    assert r.status_code == 201
    booking = r.json()
    assert booking["seat"] == "1A"

    r = client.get(f"/passengers/{booking['passenger_id']}/bookings")
    assert [b["flight_no"] for b in r.json()] == ["6E202"]

    r = client.delete(f"/bookings/{booking['booking_id']}")
    assert r.json()["status"] == "Cancelled"


def test_full_flight_returns_409(client):
    assert client.post("/bookings", json={"flight_id": 7, "passport_no": "P1000004"}).status_code \
        == 201
    r = client.post("/bookings", json={"flight_id": 7, "passport_no": "P1000005"})
    assert r.status_code == 409
    assert r.json()["detail"] == "Flight is full"


def test_invalid_email_returns_422(client):
    r = client.post("/passengers", json={"full_name": "X", "passport_no": "Q1234567",
                                         "email": "not-an-email"})
    assert r.status_code == 422


def test_status_update_and_history(client):
    r = client.patch("/flights/2/status", json={"status": "Delayed"})
    assert r.json()["status"] == "Delayed"
    assert client.get("/flights/2/history").json()[0]["new_status"] == "Delayed"


def test_routes(client):
    r = client.get("/routes", params={"origin": "HYD", "destination": "LHR",
                                      "date": "2026-12-20", "max_stops": 2})
    assert r.status_code == 200
    assert {x["route"] for x in r.json()} >= {"HYD>DEL>LHR", "HYD>BOM>DXB>LHR"}


def test_reports(client):
    for name in ("occupancy", "revenue", "departures"):
        assert client.get(f"/reports/{name}").status_code == 200
