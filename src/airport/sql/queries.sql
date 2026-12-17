-- Example analytical queries (run with: sqlite3 airport.db < src/airport/sql/queries.sql)

-- 1. All flights with airline and city names (view)
SELECT flight_no, airline, origin_city, destination_city, departure, status
FROM flight_details ORDER BY departure;

-- 2. Flights from Hyderabad to Delhi on a date
SELECT flight_no, departure, arrival, price
FROM flights
WHERE origin = 'HYD' AND destination = 'DEL' AND date(departure) = '2026-12-20';

-- 3. Passenger manifest for a flight (JOIN)
SELECT p.full_name, b.seat, b.status
FROM bookings b JOIN passengers p ON p.passenger_id = b.passenger_id
WHERE b.flight_id = 1 ORDER BY b.seat;

-- 4. Departures per airport (LEFT JOIN + GROUP BY)
SELECT a.code, a.city, COUNT(f.flight_id) AS departures
FROM airports a LEFT JOIN flights f ON f.origin = a.code
GROUP BY a.code ORDER BY departures DESC;

-- 5. Revenue per airline from confirmed bookings
SELECT al.name, COUNT(b.booking_id) AS tickets, SUM(f.price) AS revenue
FROM bookings b
JOIN flights f   ON f.flight_id = b.flight_id
JOIN airlines al ON al.code = f.airline_code
WHERE b.status = 'Confirmed'
GROUP BY al.code ORDER BY revenue DESC;

-- 6. Seat occupancy (view)
SELECT * FROM flight_occupancy ORDER BY pct_full DESC;

-- 7. Busiest routes
SELECT origin || ' -> ' || destination AS route, COUNT(*) AS flights
FROM flights GROUP BY origin, destination ORDER BY flights DESC, route LIMIT 5;

-- 8. Frequent flyers (HAVING)
SELECT p.full_name, COUNT(*) AS trips
FROM bookings b JOIN passengers p ON p.passenger_id = b.passenger_id
WHERE b.status = 'Confirmed'
GROUP BY p.passenger_id HAVING COUNT(*) > 1;

-- 9. Flights priced above average (subquery)
SELECT flight_no, origin, destination, price
FROM flights WHERE price > (SELECT AVG(price) FROM flights);

-- 10. Flight duration in minutes (date functions)
SELECT flight_no,
       CAST(ROUND((julianday(arrival) - julianday(departure)) * 1440) AS INTEGER) AS minutes
FROM flights ORDER BY minutes DESC;

-- 11. Price rank within each airline (window function)
SELECT airline_code, flight_no, price,
       RANK() OVER (PARTITION BY airline_code ORDER BY price DESC) AS price_rank
FROM flights;

-- 12. Each airline's share of total revenue (CTE + window function)
WITH airline_revenue AS (
    SELECT f.airline_code, SUM(f.price) AS revenue
    FROM bookings b JOIN flights f ON f.flight_id = b.flight_id
    WHERE b.status = 'Confirmed'
    GROUP BY f.airline_code
)
SELECT airline_code, revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 1) AS pct_of_total
FROM airline_revenue ORDER BY revenue DESC;

-- 13. Route finder: HYD to LHR with up to 2 stops (recursive CTE).
--     A connection needs at least 45 minutes and at most 12 hours between flights.
WITH RECURSIVE trips(path, last_dest, last_arrival, first_dep, total_price, stops, flight_list) AS (
    SELECT origin || '>' || destination, destination, arrival, departure, price, 0, flight_no
    FROM flights
    WHERE origin = 'HYD' AND status <> 'Cancelled'
    UNION ALL
    SELECT t.path || '>' || f.destination, f.destination, f.arrival, t.first_dep,
           t.total_price + f.price, t.stops + 1, t.flight_list || ', ' || f.flight_no
    FROM trips t JOIN flights f ON f.origin = t.last_dest
    WHERE t.last_dest <> 'LHR' AND t.stops < 2 AND f.status <> 'Cancelled'
      AND julianday(f.departure) >= julianday(t.last_arrival) + 45 / 1440.0
      AND julianday(f.departure) <= julianday(t.last_arrival) + 0.5
      AND instr(t.path, f.destination) = 0
)
SELECT flight_list, path AS route, stops, first_dep AS departure, last_arrival AS arrival,
       total_price
FROM trips WHERE last_dest = 'LHR' ORDER BY total_price;

-- 14. Audit trail of status changes
SELECT l.changed_at, f.flight_no, l.old_status, l.new_status
FROM flight_status_log l JOIN flights f ON f.flight_id = l.flight_id
ORDER BY l.changed_at DESC;
