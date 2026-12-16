/*
FOOD DONATION INSIGHTS & MANAGEMENT — ORACLE DATABASE SETUP
==========================================================

IMPORTANT:
1. This is for a FRESH schema/database where these four tables do not exist yet.
2. Do NOT run the CREATE TABLE or sample INSERT sections if your existing app database already has these tables/data.
3. For your EXISTING database, use the EXISTING DATABASE MIGRATION section at the bottom instead.
4. Sample contact details and organizations below are fictional demo data.
*/

-- =========================================================
-- PART A: CREATE TABLES (fresh database only)
-- =========================================================

CREATE TABLE Providers (
    Provider_ID NUMBER PRIMARY KEY,
    Name        VARCHAR2(100) NOT NULL,
    Type        VARCHAR2(50)  NOT NULL,
    Address     VARCHAR2(200),
    City        VARCHAR2(100) NOT NULL,
    Contact     VARCHAR2(20)
);

CREATE TABLE Food_Listings (
    Food_ID       NUMBER PRIMARY KEY,
    Food_Name     VARCHAR2(100) NOT NULL,
    Quantity      NUMBER(10,2) NOT NULL CHECK (Quantity >= 0),
    Expiry_Date   DATE NOT NULL,
    Provider_ID   NUMBER NOT NULL,
    Provider_Type VARCHAR2(50),
    Location      VARCHAR2(100),
    Food_Type     VARCHAR2(50) NOT NULL,
    Meal_Type     VARCHAR2(50) NOT NULL,
    Available_From  TIMESTAMP,
    Available_Until TIMESTAMP,
    CONSTRAINT fk_food_provider
        FOREIGN KEY (Provider_ID)
        REFERENCES Providers(Provider_ID),
    CONSTRAINT ck_food_availability
        CHECK (
            Available_From IS NULL
            OR Available_Until IS NULL
            OR Available_Until > Available_From
        )
);

CREATE TABLE Receivers (
    Receiver_ID NUMBER PRIMARY KEY,
    Name        VARCHAR2(100) NOT NULL,
    Type        VARCHAR2(50)  NOT NULL,
    City        VARCHAR2(100) NOT NULL,
    Contact     VARCHAR2(20)
);

CREATE TABLE Claims (
    Claim_ID    NUMBER PRIMARY KEY,
    Food_ID     NUMBER NOT NULL,
    Receiver_ID NUMBER NOT NULL,
    Status      VARCHAR2(30) DEFAULT 'Pending' NOT NULL,
    Timestamp   DATE DEFAULT SYSDATE NOT NULL,
    CONSTRAINT fk_claim_food
        FOREIGN KEY (Food_ID)
        REFERENCES Food_Listings(Food_ID),
    CONSTRAINT fk_claim_receiver
        FOREIGN KEY (Receiver_ID)
        REFERENCES Receivers(Receiver_ID),
    CONSTRAINT ck_claim_status
        CHECK (Status IN ('Pending', 'Approved', 'Completed', 'Cancelled'))
);

-- =========================================================
-- PART B: INITIAL SAMPLE DATA (fresh database only)
-- =========================================================

INSERT INTO Providers VALUES
(1, 'IIITDM Kurnool Hostel Mess', 'Hostel Mess',
 'Srikakulam Village, Kurnool Road', 'Kurnool', '9000000001');

INSERT INTO Providers VALUES
(2, 'College Canteen Vijayawada', 'College Canteen',
 'Benz Circle', 'Vijayawada', '9000000002');

INSERT INTO Providers VALUES
(3, 'Hostel Mess Guntur', 'Hostel Mess',
 'Lakshmipuram', 'Guntur', '9000000003');

INSERT INTO Providers VALUES
(4, 'College Canteen Visakhapatnam', 'College Canteen',
 'Madhurawada', 'Visakhapatnam', '9000000004');

INSERT INTO Providers VALUES
(5, 'Hostel Mess Tirupati', 'Hostel Mess',
 'Tiruchanur Road', 'Tirupati', '9000000005');

INSERT INTO Providers VALUES
(6, 'College Canteen Hyderabad', 'College Canteen',
 'Gachibowli', 'Hyderabad', '9000000006');

INSERT INTO Providers VALUES
(7, 'Hostel Mess Warangal', 'Hostel Mess',
 'Hanamkonda', 'Warangal', '9000000007');

INSERT INTO Providers VALUES
(8, 'College Canteen Karimnagar', 'College Canteen',
 'Main Road', 'Karimnagar', '9000000008');

-- The DATE literals below set expiry to midnight.
-- The app should collect expiry date AND time for new records.
INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(1, 'Vegetable Rice', 25, DATE '2026-10-23', 1, 'Hostel Mess',
 'Kurnool', 'Vegetarian', 'Lunch',
 TIMESTAMP '2026-10-23 12:00:00', TIMESTAMP '2026-10-23 14:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(2, 'Idli and Sambar', 40, DATE '2026-10-23', 2, 'College Canteen',
 'Vijayawada', 'Vegetarian', 'Breakfast',
 TIMESTAMP '2026-10-23 07:00:00', TIMESTAMP '2026-10-23 09:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(3, 'Lemon Rice', 20, DATE '2026-10-23', 3, 'Hostel Mess',
 'Guntur', 'Vegetarian', 'Lunch',
 TIMESTAMP '2026-10-23 12:00:00', TIMESTAMP '2026-10-23 14:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(4, 'Chapati and Curry', 30, DATE '2026-10-23', 4, 'College Canteen',
 'Visakhapatnam', 'Vegetarian', 'Dinner',
 TIMESTAMP '2026-10-23 18:00:00', TIMESTAMP '2026-10-23 20:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(5, 'Curd Rice', 15, DATE '2026-10-23', 5, 'Hostel Mess',
 'Tirupati', 'Vegetarian', 'Lunch',
 TIMESTAMP '2026-10-23 12:00:00', TIMESTAMP '2026-10-23 14:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(6, 'Veg Biryani', 35, DATE '2026-10-23', 6, 'College Canteen',
 'Hyderabad', 'Vegetarian', 'Lunch',
 TIMESTAMP '2026-10-23 12:00:00', TIMESTAMP '2026-10-23 14:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(7, 'Rice and Dal', 25, DATE '2026-10-23', 7, 'Hostel Mess',
 'Warangal', 'Vegetarian', 'Dinner',
 TIMESTAMP '2026-10-23 18:00:00', TIMESTAMP '2026-10-23 20:00:00');

INSERT INTO Food_Listings
(Food_ID, Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type,
 Location, Food_Type, Meal_Type, Available_From, Available_Until)
VALUES
(8, 'Upma', 18, DATE '2026-10-23', 8, 'College Canteen',
 'Karimnagar', 'Vegetarian', 'Breakfast',
 TIMESTAMP '2026-10-23 07:00:00', TIMESTAMP '2026-10-23 09:00:00');

INSERT INTO Receivers VALUES
(1, 'Helping Hands NGO', 'NGO', 'Kurnool', '9100000001');

INSERT INTO Receivers VALUES
(2, 'Community Care Center', 'Shelter', 'Vijayawada', '9100000002');

INSERT INTO Receivers VALUES
(3, 'Food Support Trust', 'NGO', 'Hyderabad', '9100000003');

COMMIT;

-- No claims are inserted initially; create them through the app's Claims & Status page.

-- =========================================================
-- PART C: VERIFY TABLES AND DATA (run any time)
-- =========================================================

SELECT USER AS CONNECTED_ORACLE_USER FROM DUAL;

SELECT column_name, data_type
FROM user_tab_columns
WHERE table_name = 'FOOD_LISTINGS'
ORDER BY column_id;

SELECT 'PROVIDERS' AS TABLE_NAME, COUNT(*) AS TOTAL FROM Providers
UNION ALL
SELECT 'FOOD_LISTINGS', COUNT(*) FROM Food_Listings
UNION ALL
SELECT 'RECEIVERS', COUNT(*) FROM Receivers
UNION ALL
SELECT 'CLAIMS', COUNT(*) FROM Claims;

-- =========================================================
-- PART D: EXISTING DATABASE MIGRATION (existing app database ONLY)
-- =========================================================
-- If you already have all four tables and existing records, DO NOT run Parts A or B.
-- First check whether the availability columns exist:
--
-- SELECT column_name
-- FROM user_tab_columns
-- WHERE table_name = 'FOOD_LISTINGS'
--   AND column_name IN ('AVAILABLE_FROM', 'AVAILABLE_UNTIL');
--
-- If BOTH columns are absent, run this ALTER TABLE once:
--
-- ALTER TABLE Food_Listings ADD (
--     Available_From TIMESTAMP,
--     Available_Until TIMESTAMP
-- );
--
-- If one or both columns already exist, do not run that ALTER TABLE as-is.
