-- Sample data (passengers are fictional)
PRAGMA foreign_keys = ON;

INSERT INTO airports (code, name, city, country) VALUES
('HYD', 'Rajiv Gandhi International Airport', 'Hyderabad', 'India'),
('DEL', 'Indira Gandhi International Airport', 'New Delhi', 'India'),
('BOM', 'Chhatrapati Shivaji Maharaj International Airport', 'Mumbai', 'India'),
('BLR', 'Kempegowda International Airport', 'Bengaluru', 'India'),
('MAA', 'Chennai International Airport', 'Chennai', 'India'),
('DXB', 'Dubai International Airport', 'Dubai', 'UAE'),
('SIN', 'Singapore Changi Airport', 'Singapore', 'Singapore'),
('LHR', 'Heathrow Airport', 'London', 'United Kingdom');

INSERT INTO airlines (code, name, country) VALUES
('AI', 'Air India', 'India'),
('6E', 'IndiGo', 'India'),
('EK', 'Emirates', 'UAE'),
('SQ', 'Singapore Airlines', 'Singapore');

INSERT INTO aircraft (registration, model, seats, airline_code) VALUES
('VT-ANA', 'Boeing 787-8',           256, 'AI'),  -- 1
('VT-IFA', 'Airbus A320neo',         186, '6E'),  -- 2
('VT-IFB', 'Airbus A321neo',         222, '6E'),  -- 3
('A6-EDA', 'Airbus A380',            489, 'EK'),  -- 4
('9V-SMA', 'Airbus A350-900',        253, 'SQ'),  -- 5
('VT-ATR', 'ATR 72 (demo: 4 seats)',   4, '6E'),  -- 6
('VT-EXA', 'Airbus A320neo',         180, 'AI');  -- 7

INSERT INTO flights (flight_no, airline_code, aircraft_id, origin, destination, departure, arrival, price, status) VALUES
('6E201',  '6E', 2, 'HYD', 'DEL', '2026-12-20 06:00', '2026-12-20 08:15',  5400, 'Scheduled'),  -- 1
('6E202',  '6E', 2, 'DEL', 'HYD', '2026-12-20 10:00', '2026-12-20 12:10',  5600, 'Scheduled'),  -- 2
('6E305',  '6E', 3, 'HYD', 'BOM', '2026-12-20 09:30', '2026-12-20 11:00',  4200, 'Delayed'),    -- 3
('AI101',  'AI', 1, 'DEL', 'LHR', '2026-12-21 02:00', '2026-12-21 06:45', 48000, 'Scheduled'),  -- 4
('EK525',  'EK', 4, 'HYD', 'DXB', '2026-12-21 04:30', '2026-12-21 07:00', 21000, 'Scheduled'),  -- 5
('SQ523',  'SQ', 5, 'HYD', 'SIN', '2026-12-22 23:30', '2026-12-23 06:30', 26500, 'Scheduled'),  -- 6
('6E777',  '6E', 6, 'HYD', 'BLR', '2026-12-20 07:00', '2026-12-20 08:10',  3100, 'Scheduled'),  -- 7
('6E410',  '6E', 3, 'BLR', 'MAA', '2026-12-22 15:00', '2026-12-22 16:00',  2900, 'Cancelled'),  -- 8
('AI111',  'AI', 1, 'DEL', 'LHR', '2026-12-20 11:30', '2026-12-20 16:00', 45000, 'Scheduled'),  -- 9
('6E1451', '6E', 3, 'BOM', 'DXB', '2026-12-20 13:00', '2026-12-20 15:00', 12500, 'Scheduled'),  -- 10
('EK2',    'EK', 4, 'DXB', 'LHR', '2026-12-20 18:30', '2026-12-20 23:00', 30000, 'Scheduled'),  -- 11
('AI505',  'AI', 7, 'BLR', 'DEL', '2026-12-20 10:00', '2026-12-20 12:45',  6100, 'Scheduled'),  -- 12
('6E521',  '6E', 2, 'MAA', 'SIN', '2026-12-21 22:00', '2026-12-22 04:30', 14000, 'Scheduled'),  -- 13
('AI620',  'AI', 7, 'HYD', 'MAA', '2026-12-21 16:00', '2026-12-21 17:10',  3500, 'Scheduled');  -- 14

INSERT INTO passengers (full_name, passport_no, email, phone) VALUES
('Asha Rao',      'P1000001', 'asha@example.com',   '9000000001'),
('Vikram Shetty', 'P1000002', 'vikram@example.com', '9000000002'),
('Meera Iyer',    'P1000003', 'meera@example.com',  '9000000003'),
('Rahul Das',     'P1000004', 'rahul@example.com',  '9000000004'),
('Sana Khan',     'P1000005', 'sana@example.com',   '9000000005'),
('John Mathew',   'P1000006', 'john@example.com',   '9000000006'),
('Priya Nair',    'P1000007', 'priya@example.com',  '9000000007'),
('Arjun Reddy',   'P1000008', 'arjun@example.com',  '9000000008');

INSERT INTO bookings (flight_id, passenger_id, seat) VALUES
(1, 1, '12A'), (1, 2, '12B'), (1, 3, '14C'),
(3, 4, '7F'),
(4, 5, '22K'), (4, 6, '22J'),
(5, 1, '40A'),
(6, 3, '31D'),
(7, 1, '1A'), (7, 2, '1B'), (7, 3, '2A'),
(9, 7, '18C'), (9, 8, '18D'),
(11, 4, '55A'),
(12, 6, '3C');
