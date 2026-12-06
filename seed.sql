BEGIN;

INSERT INTO Customer (Name, Email, Phone, PasswordHash) VALUES
    ('Mickey Mouse', 'mickey.mouse@example.com', '480-555-0111', 'demo-hash-mickey'),
    ('Minnie Mouse', 'minnie.mouse@example.com', '480-555-0112', 'demo-hash-minnie'),
    ('Donald Duck', 'donald.duck@example.com', '480-555-0113', 'demo-hash-donald'),
    ('Daisy Duck', 'daisy.duck@example.com', '480-555-0114', 'demo-hash-daisy'),
    ('Goofy', 'goofy@example.com', '480-555-0115', 'demo-hash-goofy'),
    ('Pluto', 'pluto@example.com', '480-555-0116', 'demo-hash-pluto');

INSERT INTO Room (RoomNumber, RoomType, PricePerNight, Capacity, Status) VALUES
    ('101', 'Standard Queen', 110.00, 2, 'Available'),
    ('102', 'Standard Queen', 110.00, 2, 'Available'),
    ('201', 'Deluxe King', 160.00, 2, 'Available'),
    ('202', 'Double Queen', 145.00, 4, 'Available'),
    ('301', 'Suite', 240.00, 4, 'Available'),
    ('302', 'Suite', 240.00, 4, 'Maintenance');

INSERT INTO Staff (Name, Email, Role, PasswordHash) VALUES
    ('Ishrit Dhaliwal', 'ishrit.dhaliwal@hotel.example.com', 'Front Desk Agent', 'scrypt:32768:8:1$InOCNcCq4wBgw5UX$b53b572da14acf397508a106b63514f5ac21526c77d7b794bb7f90ac3b66e2a9ec84d42d31e419ba19f6c37d406f95ff42e39f70561e93ef85dd1a7594fd69b4'),
    ('Bala Ravipalli', 'bala.ravipal@hotel.example.com', 'Front Desk Agent', 'scrypt:32768:8:1$InOCNcCq4wBgw5UX$b53b572da14acf397508a106b63514f5ac21526c77d7b794bb7f90ac3b66e2a9ec84d42d31e419ba19f6c37d406f95ff42e39f70561e93ef85dd1a7594fd69b4'),
    ('Brandon Bello', 'brandon.bello@hotel.example.com', 'Hotel Manager', 'scrypt:32768:8:1$InOCNcCq4wBgw5UX$b53b572da14acf397508a106b63514f5ac21526c77d7b794bb7f90ac3b66e2a9ec84d42d31e419ba19f6c37d406f95ff42e39f70561e93ef85dd1a7594fd69b4');

WITH SampleBooking (GuestEmail, StaffEmail, BookedOn, CheckIn, CheckOut, BookingStatus) AS (
    VALUES
    ('mickey.mouse@example.com', 'ishrit.dhaliwal@hotel.example.com', DATE '2026-09-20', DATE '2026-10-02', DATE '2026-10-04', 'Completed'),
    ('minnie.mouse@example.com', 'bala.ravipal@hotel.example.com', DATE '2026-09-25', DATE '2026-10-08', DATE '2026-10-11', 'Completed'),
    ('donald.duck@example.com', 'brandon.bello@hotel.example.com', DATE '2026-10-01', DATE '2026-10-15', DATE '2026-10-17', 'Completed'),
    ('daisy.duck@example.com', 'ishrit.dhaliwal@hotel.example.com', DATE '2026-10-18', DATE '2026-11-10', DATE '2026-11-12', 'Confirmed'),
    ('goofy@example.com', NULL, DATE '2026-10-23', DATE '2026-11-14', DATE '2026-11-15', 'Pending'),
    ('mickey.mouse@example.com', 'bala.ravipal@hotel.example.com', DATE '2026-10-27', DATE '2026-11-20', DATE '2026-11-22', 'Confirmed'),
    ('pluto@example.com', 'brandon.bello@hotel.example.com', DATE '2026-10-30', DATE '2026-11-24', DATE '2026-11-25', 'Cancelled')
)
INSERT INTO Booking (CustomerID, StaffID, BookingDate, CheckInDate, CheckOutDate, Status)
SELECT c.CustomerID, s.StaffID, x.BookedOn, x.CheckIn, x.CheckOut, x.BookingStatus
FROM SampleBooking x
JOIN Customer c ON c.Email = x.GuestEmail
LEFT JOIN Staff s ON s.Email = x.StaffEmail;

WITH SampleReservation (GuestEmail, CheckIn, RoomNo, Rate) AS (
    VALUES
    ('mickey.mouse@example.com', DATE '2026-10-02', '101', 110.00),
    ('minnie.mouse@example.com', DATE '2026-10-08', '201', 160.00),
    ('donald.duck@example.com', DATE '2026-10-15', '102', 110.00),
    ('donald.duck@example.com', DATE '2026-10-15', '202', 145.00),
    ('daisy.duck@example.com', DATE '2026-11-10', '101', 110.00),
    ('goofy@example.com', DATE '2026-11-14', '301', 240.00),
    ('mickey.mouse@example.com', DATE '2026-11-20', '201', 160.00),
    ('pluto@example.com', DATE '2026-11-24', '102', 110.00)
)
INSERT INTO Reserves (BookingID, RoomID, NightlyRate)
SELECT b.BookingID, r.RoomID, x.Rate
FROM SampleReservation x
JOIN Customer c ON c.Email = x.GuestEmail
JOIN Booking b ON b.CustomerID = c.CustomerID AND b.CheckInDate = x.CheckIn
JOIN Room r ON r.RoomNumber = x.RoomNo;

WITH SamplePayment (GuestEmail, CheckIn, PaidOn, Method, PaymentState) AS (
    VALUES
    ('mickey.mouse@example.com', DATE '2026-10-02', DATE '2026-09-20', 'Credit Card', 'Paid'),
    ('minnie.mouse@example.com', DATE '2026-10-08', DATE '2026-09-25', 'Debit Card', 'Paid'),
    ('donald.duck@example.com', DATE '2026-10-15', DATE '2026-10-01', 'Credit Card', 'Paid'),
    ('daisy.duck@example.com', DATE '2026-11-10', DATE '2026-10-18', 'Credit Card', 'Paid'),
    ('mickey.mouse@example.com', DATE '2026-11-20', DATE '2026-10-27', 'Debit Card', 'Paid'),
    ('pluto@example.com', DATE '2026-11-24', DATE '2026-10-30', 'Credit Card', 'Refunded')
)
INSERT INTO Payment (BookingID, Amount, PaymentDate, PaymentMethod, PaymentStatus)
SELECT b.BookingID, t.TotalAmount, x.PaidOn, x.Method, x.PaymentState
FROM SamplePayment x
JOIN Customer c ON c.Email = x.GuestEmail
JOIN Booking b ON b.CustomerID = c.CustomerID AND b.CheckInDate = x.CheckIn
JOIN BookingTotal t ON t.BookingID = b.BookingID;

WITH SampleReview (GuestEmail, RoomNo, Score, Feedback, ReviewedOn) AS (
    VALUES
    ('mickey.mouse@example.com', '101', 5, 'Clean room and quick check-in.', DATE '2026-10-05'),
    ('minnie.mouse@example.com', '201', 4, 'Comfortable bed, but the hallway was noisy.', DATE '2026-10-12'),
    ('donald.duck@example.com', '102', 4, 'Good value for a short stay.', DATE '2026-10-18'),
    ('donald.duck@example.com', '202', 5, 'Spacious room for our group.', DATE '2026-10-18')
)
INSERT INTO Review (CustomerID, RoomID, Rating, Comment, ReviewDate)
SELECT c.CustomerID, r.RoomID, x.Score, x.Feedback, x.ReviewedOn
FROM SampleReview x
JOIN Customer c ON c.Email = x.GuestEmail
JOIN Room r ON r.RoomNumber = x.RoomNo;

INSERT INTO Customer (Name, Email, Phone, PasswordHash)
VALUES ('Surya Erramilli', 'surya.erramilli@example.com', '480-555-0117', 'scrypt:32768:8:1$InOCNcCq4wBgw5UX$b53b572da14acf397508a106b63514f5ac21526c77d7b794bb7f90ac3b66e2a9ec84d42d31e419ba19f6c37d406f95ff42e39f70561e93ef85dd1a7594fd69b4');

INSERT INTO Booking (CustomerID, StaffID, BookingDate, CheckInDate, CheckOutDate, Status)
SELECT c.CustomerID, s.StaffID, DATE '2026-10-20', DATE '2026-11-01', DATE '2026-11-03', 'Completed'
FROM Customer c, Staff s
WHERE c.Email = 'surya.erramilli@example.com' AND s.Email = 'ishrit.dhaliwal@hotel.example.com';

INSERT INTO Reserves (BookingID, RoomID, NightlyRate)
SELECT b.BookingID, r.RoomID, r.PricePerNight
FROM Booking b
JOIN Customer c ON c.CustomerID = b.CustomerID
JOIN Room r ON r.RoomNumber = '202'
WHERE c.Email = 'surya.erramilli@example.com' AND b.CheckInDate = DATE '2026-11-01';

INSERT INTO Payment (BookingID, Amount, PaymentDate, PaymentMethod, PaymentStatus)
SELECT t.BookingID, t.TotalAmount, DATE '2026-10-20', 'Credit Card', 'Paid'
FROM BookingTotal t
JOIN Booking b ON b.BookingID = t.BookingID
JOIN Customer c ON c.CustomerID = b.CustomerID
WHERE c.Email = 'surya.erramilli@example.com' AND b.CheckInDate = DATE '2026-11-01';

COMMIT;
