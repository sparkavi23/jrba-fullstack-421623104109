
-- Q1. Display all active courts ordered by hourly price (highest first).

SELECT *
FROM courts
WHERE is_active = 1
ORDER BY price_per_hour DESC, id ASC;


-- Q2. Display all booked reservations for 12 December 2026,
-- including customer and court details.

SELECT
    b.id AS booking_id,
    u.name AS customer_name,
    c.name AS court_name,
    b.play_date,
    b.start_hour,
    b.hours,
    b.amount,
    b.status
FROM bookings b
JOIN users u ON b.user_id = u.id
JOIN courts c ON b.court_id = c.id
WHERE b.play_date = '2026-12-12'
AND b.status = 'booked';


-- Q3. Display every active court with its total booked reservations
-- and total booking amount.

SELECT
    c.id,
    c.name,
    COUNT(b.id) AS total_bookings,
    COALESCE(SUM(b.amount), 0) AS total_amount
FROM courts c
LEFT JOIN bookings b
    ON c.id = b.court_id
    AND b.status = 'booked'
WHERE c.is_active = 1
GROUP BY c.id, c.name;


-- Q4. Display customers with their total booked reservations
-- and total amount spent.

SELECT
    u.id,
    u.name,
    COUNT(b.id) AS total_bookings,
    COALESCE(SUM(b.amount), 0) AS total_amount
FROM users u
LEFT JOIN bookings b
    ON u.id = b.user_id
    AND b.status = 'booked'
WHERE u.role = 'customer'
GROUP BY u.id, u.name;


-- Q5. Find overlapping booked reservations for court 1
-- on 12 December 2026, between 7 PM and 9 PM.

SELECT *
FROM bookings
WHERE court_id = 1
AND play_date = '2026-12-12'
AND status = 'booked'
AND start_hour < 21
AND start_hour + hours > 19;
