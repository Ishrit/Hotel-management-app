DROP VIEW IF EXISTS BookingTotal;
DROP TABLE IF EXISTS Review, Payment, Reserves, Booking, Staff, Room, Customer;

CREATE TABLE Customer (
    CustomerID SERIAL PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Email VARCHAR(100) UNIQUE NOT NULL,
    Phone VARCHAR(20),
    PasswordHash VARCHAR(255) NOT NULL
);
CREATE TABLE Room (
    RoomID SERIAL PRIMARY KEY,
    RoomNumber VARCHAR(10) UNIQUE NOT NULL,
    RoomType VARCHAR(50) NOT NULL,
    PricePerNight DECIMAL(10,2) NOT NULL,
    Capacity INT NOT NULL,
    Status VARCHAR(20) NOT NULL,
    CHECK (PricePerNight > 0),
    CHECK (Capacity > 0)
);
CREATE TABLE Staff (
    StaffID SERIAL PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Email VARCHAR(100) UNIQUE NOT NULL,
    Role VARCHAR(50) NOT NULL,
    PasswordHash VARCHAR(255) NOT NULL
);
CREATE TABLE Booking (
    BookingID SERIAL PRIMARY KEY,
    CustomerID INT NOT NULL REFERENCES Customer(CustomerID),
    StaffID INT REFERENCES Staff(StaffID),
    BookingDate DATE NOT NULL,
    CheckInDate DATE NOT NULL,
    CheckOutDate DATE NOT NULL,
    Status VARCHAR(20) NOT NULL,
    CHECK (CheckOutDate > CheckInDate)
);
CREATE TABLE Reserves (
    BookingID INT NOT NULL REFERENCES Booking(BookingID),
    RoomID INT NOT NULL REFERENCES Room(RoomID),
    NightlyRate DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (BookingID, RoomID),
    CHECK (NightlyRate > 0)
);
CREATE TABLE Payment (
    PaymentID SERIAL PRIMARY KEY,
    BookingID INT UNIQUE NOT NULL REFERENCES Booking(BookingID),
    Amount DECIMAL(10,2) NOT NULL,
    PaymentDate DATE NOT NULL,
    PaymentMethod VARCHAR(50) NOT NULL,
    PaymentStatus VARCHAR(20) NOT NULL,
    CHECK (Amount >= 0)
);
CREATE TABLE Review (
    ReviewID SERIAL PRIMARY KEY,
    CustomerID INT NOT NULL REFERENCES Customer(CustomerID),
    RoomID INT NOT NULL REFERENCES Room(RoomID),
    Rating INT NOT NULL,
    Comment TEXT,
    ReviewDate DATE NOT NULL,
    CHECK (Rating BETWEEN 1 AND 5)
);
CREATE VIEW BookingTotal AS
SELECT b.BookingID,
       SUM((b.CheckOutDate - b.CheckInDate) * r.NightlyRate) AS TotalAmount
FROM Booking b
JOIN Reserves r ON b.BookingID = r.BookingID
GROUP BY b.BookingID;
