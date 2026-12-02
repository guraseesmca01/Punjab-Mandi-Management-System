-- ============================================================
-- PUNJAB MANDI MANAGEMENT SYSTEM  (MySQL Workbench 8.0+)
-- DBMS Project - complete single script
--
-- HOW TO RUN:
--   1. Open MySQL Workbench, connect to your local server.
--   2. File > Open SQL Script > select this file.
--   3. Click the lightning bolt (Ctrl+Shift+Enter) to run everything.
--      The script is safe to re-run: it drops and recreates the DB.
--   4. Then run the DEMO sections one at a time (select the lines,
--      press Ctrl+Enter) while showing your teacher.
--   5. Lines meant to FAIL on purpose (or to change data) are commented
--      out with "-- " so the full run never stops. In front of the teacher:
--      select the line(s), press Ctrl+/ to un-comment, then Ctrl+Enter.
--
-- CONTENTS:
--   1. Database + Tables (constraints, ENUM, indexes)
--   2. Sample data
--   3. Views
--   4. Stored function
--   5. Stored procedures
--   6. Triggers
--   7. Demo queries
--   8. Demo of procedures / function / triggers / transactions
--
-- All names, phone numbers, MSP values and the 2.5% commission are
-- SAMPLE data made for a college project.
-- ============================================================


-- ============================================================
-- 1. DATABASE + TABLES
-- ============================================================

DROP DATABASE IF EXISTS punjab_mandi;
CREATE DATABASE punjab_mandi CHARACTER SET utf8mb4;
USE punjab_mandi;

CREATE TABLE mandi (
    mandi_id    INT AUTO_INCREMENT PRIMARY KEY,
    mandi_name  VARCHAR(50) NOT NULL,
    district    VARCHAR(40) NOT NULL,
    mandi_type  ENUM('Main Yard', 'Sub Yard', 'Purchase Centre') NOT NULL
) ENGINE=InnoDB;

CREATE TABLE farmer (
    farmer_id    INT AUTO_INCREMENT PRIMARY KEY,
    farmer_name  VARCHAR(50) NOT NULL,
    village      VARCHAR(50) NOT NULL,
    district     VARCHAR(40) NOT NULL,
    phone        VARCHAR(15)
) ENGINE=InnoDB;

CREATE TABLE arhtiya (
    arhtiya_id    INT AUTO_INCREMENT PRIMARY KEY,
    arhtiya_name  VARCHAR(60) NOT NULL,
    license_no    VARCHAR(20) NOT NULL UNIQUE,
    phone         VARCHAR(15),
    mandi_id      INT NOT NULL,
    CONSTRAINT fk_arhtiya_mandi FOREIGN KEY (mandi_id) REFERENCES mandi (mandi_id)
) ENGINE=InnoDB;

CREATE TABLE crop (
    crop_id          INT AUTO_INCREMENT PRIMARY KEY,
    crop_name        VARCHAR(30) NOT NULL UNIQUE,
    season           ENUM('Rabi', 'Kharif', 'Zaid') NOT NULL,
    msp_per_quintal  DECIMAL(10,2) NOT NULL,
    CONSTRAINT ck_crop_msp CHECK (msp_per_quintal > 0)
) ENGINE=InnoDB;

CREATE TABLE buyer (
    buyer_id    INT AUTO_INCREMENT PRIMARY KEY,
    buyer_name  VARCHAR(60) NOT NULL,
    buyer_type  ENUM('Government', 'Cooperative', 'Private') NOT NULL,
    city        VARCHAR(40)
) ENGINE=InnoDB;

CREATE TABLE arrival (
    arrival_id    INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id     INT NOT NULL,
    arhtiya_id    INT NOT NULL,
    crop_id       INT NOT NULL,
    mandi_id      INT NOT NULL,
    arrival_date  DATE NOT NULL,
    quantity_qtl  DECIMAL(10,2) NOT NULL,
    moisture_pct  DECIMAL(4,1),
    CONSTRAINT fk_arr_farmer  FOREIGN KEY (farmer_id)  REFERENCES farmer (farmer_id),
    CONSTRAINT fk_arr_arhtiya FOREIGN KEY (arhtiya_id) REFERENCES arhtiya (arhtiya_id),
    CONSTRAINT fk_arr_crop    FOREIGN KEY (crop_id)    REFERENCES crop (crop_id),
    CONSTRAINT fk_arr_mandi   FOREIGN KEY (mandi_id)   REFERENCES mandi (mandi_id),
    CONSTRAINT ck_arr_qty CHECK (quantity_qtl > 0),
    INDEX idx_arrival_date (arrival_date)
) ENGINE=InnoDB;

CREATE TABLE sale (
    sale_id            INT AUTO_INCREMENT PRIMARY KEY,
    arrival_id         INT NOT NULL,
    buyer_id           INT NOT NULL,
    sale_date          DATE NOT NULL,
    quantity_sold_qtl  DECIMAL(10,2) NOT NULL,
    rate_per_qtl       DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_sale_arrival FOREIGN KEY (arrival_id) REFERENCES arrival (arrival_id),
    CONSTRAINT fk_sale_buyer   FOREIGN KEY (buyer_id)   REFERENCES buyer (buyer_id),
    CONSTRAINT ck_sale_qty  CHECK (quantity_sold_qtl > 0),
    CONSTRAINT ck_sale_rate CHECK (rate_per_qtl > 0),
    INDEX idx_sale_date (sale_date)
) ENGINE=InnoDB;

CREATE TABLE payment (
    payment_id    INT AUTO_INCREMENT PRIMARY KEY,
    sale_id       INT NOT NULL,
    payment_date  DATE NOT NULL,
    amount        DECIMAL(12,2) NOT NULL,
    payment_mode  ENUM('RTGS', 'NEFT', 'UPI', 'Cheque', 'Cash') NOT NULL,
    CONSTRAINT fk_pay_sale FOREIGN KEY (sale_id) REFERENCES sale (sale_id),
    CONSTRAINT ck_pay_amount CHECK (amount > 0)
) ENGINE=InnoDB;


-- ============================================================
-- 2. SAMPLE DATA
-- ============================================================

INSERT INTO mandi (mandi_id, mandi_name, district, mandi_type) VALUES
(1, 'Khanna Grain Market', 'Ludhiana',  'Main Yard'),
(2, 'Amritsar Mandi',      'Amritsar',  'Main Yard'),
(3, 'Jalandhar Mandi',     'Jalandhar', 'Main Yard'),
(4, 'Rajpura Mandi',       'Patiala',   'Sub Yard'),
(5, 'Bathinda Mandi',      'Bathinda',  'Main Yard'),
(6, 'Sangrur Mandi',       'Sangrur',   'Purchase Centre');

INSERT INTO farmer (farmer_id, farmer_name, village, district, phone) VALUES
(1,  'Gurpreet Singh',   'Raikot',        'Ludhiana',  '9876500001'),
(2,  'Harjinder Singh',  'Jagraon',       'Ludhiana',  '9876500002'),
(3,  'Balwinder Singh',  'Ajnala',        'Amritsar',  '9876500003'),
(4,  'Sukhdev Singh',    'Majitha',       'Amritsar',  '9876500004'),
(5,  'Jaswant Singh',    'Phillaur',      'Jalandhar', '9876500005'),
(6,  'Manjit Kaur',      'Nakodar',       'Jalandhar', '9876500006'),
(7,  'Kulwant Singh',    'Ghanaur',       'Patiala',   '9876500007'),
(8,  'Amarjit Singh',    'Samana',        'Patiala',   '9876500008'),
(9,  'Darshan Singh',    'Rampura Phul',  'Bathinda',  '9876500009'),
(10, 'Baljit Kaur',      'Talwandi Sabo', 'Bathinda',  '9876500010'),
(11, 'Rajinder Singh',   'Payal',         'Ludhiana',  '9876500011'),
(12, 'Paramjit Singh',   'Dhuri',         'Sangrur',   '9876500012'),
(13, 'Lakhwinder Singh', 'Malerkotla',    'Sangrur',   '9876500013');

INSERT INTO arhtiya (arhtiya_id, arhtiya_name, license_no, phone, mandi_id) VALUES
(1, 'Sharma Commission Agents', 'LDH-AR-101', '9815000001', 1),
(2, 'Bhatia Traders',           'ASR-AR-201', '9815000002', 2),
(3, 'Kapoor and Sons',          'JAL-AR-301', '9815000003', 3),
(4, 'Goyal Arhtiya',            'PTL-AR-401', '9815000004', 4),
(5, 'Mittal Brothers',          'BTI-AR-501', '9815000005', 5);

INSERT INTO crop (crop_id, crop_name, season, msp_per_quintal) VALUES
(1, 'Wheat',   'Rabi',   2425.00),
(2, 'Paddy',   'Kharif', 2369.00),
(3, 'Cotton',  'Kharif', 7121.00),
(4, 'Maize',   'Kharif', 2225.00),
(5, 'Mustard', 'Rabi',   5950.00);

INSERT INTO buyer (buyer_id, buyer_name, buyer_type, city) VALUES
(1, 'Food Corporation of India (FCI)', 'Government',  'Chandigarh'),
(2, 'PUNGRAIN',                        'Government',  'Chandigarh'),
(3, 'Markfed Punjab',                  'Cooperative', 'Chandigarh'),
(4, 'Sharma Rice Mills',               'Private',     'Ludhiana'),
(5, 'Gupta Flour Mills',               'Private',     'Jalandhar'),
(6, 'Bathinda Cotton Ginning',         'Private',     'Bathinda');

INSERT INTO arrival (arrival_id, farmer_id, arhtiya_id, crop_id, mandi_id, arrival_date, quantity_qtl, moisture_pct) VALUES
(1,  1,  1, 1, 1, '2026-04-15', 120.00, 11.5),
(2,  2,  1, 1, 1, '2026-04-16',  85.50, 12.0),
(3,  3,  2, 1, 2, '2026-04-18', 200.00, 11.0),
(4,  4,  2, 1, 2, '2026-04-20', 150.00, 12.5),
(5,  5,  3, 1, 3, '2026-04-22',  95.00, 10.8),
(6,  6,  3, 2, 3, '2026-10-05', 180.00, 17.0),
(7,  7,  4, 2, 4, '2026-10-08', 250.00, 16.5),
(8,  8,  4, 2, 4, '2026-10-10', 140.00, 18.0),
(9,  9,  5, 2, 5, '2026-10-12', 300.00, 17.0),
(10, 10, 5, 3, 5, '2026-10-15',  60.00,  8.0),
(11, 11, 1, 4, 1, '2026-06-20',  75.00, 14.0),
(12, 4,  2, 5, 2, '2026-04-05',  40.00,  7.5),
(13, 1,  1, 2, 1, '2026-10-18', 220.00, 16.0),
(14, 3,  2, 2, 2, '2026-10-20', 175.00, 17.5),
(15, 7,  4, 1, 4, '2026-04-25', 130.00, 11.2);

INSERT INTO sale (sale_id, arrival_id, buyer_id, sale_date, quantity_sold_qtl, rate_per_qtl) VALUES
(1,  1,  1, '2026-04-15', 120.00, 2425.00),
(2,  2,  2, '2026-04-16',  85.50, 2425.00),
(3,  3,  1, '2026-04-18', 200.00, 2425.00),
(4,  4,  3, '2026-04-20', 150.00, 2425.00),
(5,  5,  5, '2026-04-22',  95.00, 2450.00),
(6,  6,  4, '2026-10-05', 180.00, 2369.00),
(7,  7,  2, '2026-10-08', 250.00, 2369.00),
(8,  8,  4, '2026-10-10', 140.00, 2369.00),
(9,  9,  2, '2026-10-12', 300.00, 2369.00),
(10, 10, 6, '2026-10-15',  60.00, 7300.00),
(11, 11, 5, '2026-06-20',  75.00, 2300.00),
(12, 12, 3, '2026-04-05',  40.00, 5950.00),
(13, 13, 4, '2026-10-18', 220.00, 2369.00),
(14, 14, 2, '2026-10-20', 175.00, 2369.00),
(15, 15, 1, '2026-04-25', 130.00, 2425.00);

-- Some sales fully paid, some partly paid (4, 7, 11), some unpaid (9, 13)
INSERT INTO payment (payment_id, sale_id, payment_date, amount, payment_mode) VALUES
(1,  1,  '2026-04-17', 291000.00, 'RTGS'),
(2,  2,  '2026-04-18', 207337.50, 'RTGS'),
(3,  3,  '2026-04-20', 485000.00, 'RTGS'),
(4,  4,  '2026-04-22', 200000.00, 'Cheque'),
(5,  4,  '2026-05-02', 100000.00, 'NEFT'),
(6,  5,  '2026-04-24', 232750.00, 'NEFT'),
(7,  6,  '2026-10-07', 426420.00, 'RTGS'),
(8,  7,  '2026-10-10', 400000.00, 'RTGS'),
(9,  8,  '2026-10-12', 331660.00, 'RTGS'),
(10, 10, '2026-10-17', 438000.00, 'Cheque'),
(11, 11, '2026-06-22', 100000.00, 'UPI'),
(12, 12, '2026-04-07', 238000.00, 'NEFT'),
(13, 14, '2026-10-22', 414575.00, 'RTGS'),
(14, 15, '2026-04-27', 315250.00, 'RTGS');


-- ============================================================
-- 3. VIEWS
-- Arhtiya commission = 2.5% of sale amount (sample rate).
-- ============================================================

CREATE VIEW vw_sale_details AS
SELECT s.sale_id,
       s.sale_date,
       f.farmer_id,
       f.farmer_name,
       f.village,
       a.arhtiya_name,
       m.mandi_name,
       c.crop_name,
       b.buyer_name,
       s.quantity_sold_qtl,
       s.rate_per_qtl,
       s.quantity_sold_qtl * s.rate_per_qtl                   AS total_amount,
       ROUND(s.quantity_sold_qtl * s.rate_per_qtl * 0.025, 2) AS arhtiya_commission,
       s.quantity_sold_qtl * s.rate_per_qtl
         - ROUND(s.quantity_sold_qtl * s.rate_per_qtl * 0.025, 2) AS net_to_farmer
FROM sale s
JOIN arrival r ON s.arrival_id = r.arrival_id
JOIN farmer  f ON r.farmer_id  = f.farmer_id
JOIN arhtiya a ON r.arhtiya_id = a.arhtiya_id
JOIN mandi   m ON r.mandi_id   = m.mandi_id
JOIN crop    c ON r.crop_id    = c.crop_id
JOIN buyer   b ON s.buyer_id   = b.buyer_id;

CREATE VIEW vw_payment_status AS
SELECT s.sale_id,
       b.buyer_name,
       s.quantity_sold_qtl * s.rate_per_qtl                       AS total_amount,
       IFNULL(p.paid, 0)                                          AS paid_amount,
       s.quantity_sold_qtl * s.rate_per_qtl - IFNULL(p.paid, 0)   AS pending_amount
FROM sale s
JOIN buyer b ON s.buyer_id = b.buyer_id
LEFT JOIN (SELECT sale_id, SUM(amount) AS paid
           FROM payment
           GROUP BY sale_id) p ON s.sale_id = p.sale_id;


-- ============================================================
-- 4. STORED FUNCTION  (pending amount of one sale)
-- ============================================================

DELIMITER $$

CREATE FUNCTION fn_pending_amount(p_sale_id INT)
RETURNS DECIMAL(14,2)
READS SQL DATA
BEGIN
    DECLARE v_total DECIMAL(14,2);
    DECLARE v_paid  DECIMAL(14,2);

    SELECT quantity_sold_qtl * rate_per_qtl INTO v_total
    FROM sale WHERE sale_id = p_sale_id;

    SELECT IFNULL(SUM(amount), 0) INTO v_paid
    FROM payment WHERE sale_id = p_sale_id;

    RETURN v_total - v_paid;
END$$


-- ============================================================
-- 5. STORED PROCEDURES
-- ============================================================

-- 5a. Record a payment; refuses if it exceeds the pending amount
CREATE PROCEDURE sp_add_payment(
    IN p_sale_id INT,
    IN p_amount  DECIMAL(12,2),
    IN p_mode    VARCHAR(10)
)
BEGIN
    IF p_amount > fn_pending_amount(p_sale_id) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Payment exceeds the pending amount';
    END IF;

    INSERT INTO payment (sale_id, payment_date, amount, payment_mode)
    VALUES (p_sale_id, CURDATE(), p_amount, p_mode);

    SELECT sale_id, total_amount, paid_amount, pending_amount
    FROM vw_payment_status
    WHERE sale_id = p_sale_id;
END$$

-- 5b. Complete statement of one farmer
CREATE PROCEDURE sp_farmer_statement(IN p_farmer_id INT)
BEGIN
    SELECT d.farmer_name,
           d.sale_id,
           d.sale_date,
           d.crop_name,
           d.quantity_sold_qtl,
           d.rate_per_qtl,
           d.total_amount,
           d.arhtiya_commission,
           d.net_to_farmer,
           ps.paid_amount,
           ps.pending_amount
    FROM vw_sale_details d
    JOIN vw_payment_status ps ON ps.sale_id = d.sale_id
    WHERE d.farmer_id = p_farmer_id
    ORDER BY d.sale_date;
END$$


-- ============================================================
-- 6. TRIGGERS
-- ============================================================

-- A sale is rejected if (1) rate is below MSP, or
-- (2) it sells more than the farmer actually brought to the mandi.
CREATE TRIGGER trg_sale_before_insert
BEFORE INSERT ON sale
FOR EACH ROW
BEGIN
    DECLARE v_msp     DECIMAL(10,2);
    DECLARE v_arrived DECIMAL(10,2);
    DECLARE v_sold    DECIMAL(10,2);

    SELECT c.msp_per_quintal, a.quantity_qtl INTO v_msp, v_arrived
    FROM arrival a
    JOIN crop c ON c.crop_id = a.crop_id
    WHERE a.arrival_id = NEW.arrival_id;

    SELECT IFNULL(SUM(quantity_sold_qtl), 0) INTO v_sold
    FROM sale WHERE arrival_id = NEW.arrival_id;

    IF NEW.rate_per_qtl < v_msp THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Sale rejected: rate is below MSP';
    END IF;

    IF v_sold + NEW.quantity_sold_qtl > v_arrived THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Sale rejected: quantity exceeds crop arrived';
    END IF;
END$$

DELIMITER ;


-- ============================================================
-- 7. DEMO QUERIES  (select a query and press Ctrl+Enter)
-- ============================================================

-- Q0. Row count of every table
SELECT 'mandi' AS tbl, COUNT(*) AS rows_count FROM mandi
UNION ALL SELECT 'farmer',  COUNT(*) FROM farmer
UNION ALL SELECT 'arhtiya', COUNT(*) FROM arhtiya
UNION ALL SELECT 'crop',    COUNT(*) FROM crop
UNION ALL SELECT 'buyer',   COUNT(*) FROM buyer
UNION ALL SELECT 'arrival', COUNT(*) FROM arrival
UNION ALL SELECT 'sale',    COUNT(*) FROM sale
UNION ALL SELECT 'payment', COUNT(*) FROM payment;

-- Q1. View tables
SELECT * FROM mandi;
SELECT * FROM farmer;
SELECT * FROM crop;

-- Q2. WHERE: farmers from Ludhiana
SELECT farmer_id, farmer_name, village
FROM farmer
WHERE district = 'Ludhiana';

-- Q3. JOIN: complete arrival register
SELECT r.arrival_id, r.arrival_date, f.farmer_name, c.crop_name,
       m.mandi_name, r.quantity_qtl, r.moisture_pct
FROM arrival r
JOIN farmer f ON r.farmer_id = f.farmer_id
JOIN crop   c ON r.crop_id   = c.crop_id
JOIN mandi  m ON r.mandi_id  = m.mandi_id
ORDER BY r.arrival_date;

-- Q4. View: sale details with commission
SELECT * FROM vw_sale_details;

-- Q5. GROUP BY: total quantity arrived per crop
SELECT c.crop_name, COUNT(r.arrival_id) AS no_of_arrivals,
       SUM(r.quantity_qtl) AS total_quintals
FROM crop c
JOIN arrival r ON c.crop_id = r.crop_id
GROUP BY c.crop_name
ORDER BY total_quintals DESC;

-- Q6. HAVING: crops with more than 400 quintals
SELECT c.crop_name, SUM(r.quantity_qtl) AS total_quintals
FROM crop c
JOIN arrival r ON c.crop_id = r.crop_id
GROUP BY c.crop_name
HAVING SUM(r.quantity_qtl) > 400;

-- Q7. LEFT JOIN: mandi-wise business (Sangrur shows 0)
SELECT m.mandi_name,
       COUNT(s.sale_id) AS total_sales,
       IFNULL(SUM(s.quantity_sold_qtl * s.rate_per_qtl), 0) AS revenue
FROM mandi m
LEFT JOIN arhtiya a ON a.mandi_id   = m.mandi_id
LEFT JOIN arrival r ON r.arhtiya_id = a.arhtiya_id
LEFT JOIN sale    s ON s.arrival_id = r.arrival_id
GROUP BY m.mandi_name
ORDER BY revenue DESC;

-- Q8. Top 3 farmers by earnings (LIMIT + CONCAT)
SELECT f.farmer_id,
       CONCAT(f.farmer_name, ' (', f.village, ')') AS farmer,
       SUM(s.quantity_sold_qtl * s.rate_per_qtl)   AS total_earnings
FROM farmer f
JOIN arrival r ON r.farmer_id  = f.farmer_id
JOIN sale    s ON s.arrival_id = r.arrival_id
GROUP BY f.farmer_id, f.farmer_name, f.village
ORDER BY total_earnings DESC
LIMIT 3;

-- Q9. Payment status: Paid / Partial / Unpaid
SELECT sale_id, buyer_name, total_amount, paid_amount, pending_amount,
       CASE WHEN pending_amount = 0 THEN 'Paid'
            WHEN paid_amount = 0    THEN 'Unpaid'
            ELSE 'Partial'
       END AS payment_status
FROM vw_payment_status
ORDER BY sale_id;

-- Q10. Pending payments only
SELECT * FROM vw_payment_status WHERE pending_amount > 0;

-- Q11. Subquery: sales above the average sale amount
SELECT sale_id, farmer_name, crop_name, total_amount
FROM vw_sale_details
WHERE total_amount > (SELECT AVG(total_amount) FROM vw_sale_details);

-- Q12. Sales where the buyer paid ABOVE the MSP
SELECT s.sale_id, c.crop_name, c.msp_per_quintal, s.rate_per_qtl,
       s.rate_per_qtl - c.msp_per_quintal AS premium_per_qtl
FROM sale s
JOIN arrival r ON s.arrival_id = r.arrival_id
JOIN crop    c ON r.crop_id    = c.crop_id
WHERE s.rate_per_qtl > c.msp_per_quintal;

-- Q13. NOT EXISTS: farmers who never brought crop to a mandi
SELECT farmer_id, farmer_name, district
FROM farmer f
WHERE NOT EXISTS (SELECT 1 FROM arrival r WHERE r.farmer_id = f.farmer_id);

-- Q14. Month-wise sales (DATE_FORMAT)
SELECT DATE_FORMAT(sale_date, '%Y-%m') AS month_key,
       DATE_FORMAT(sale_date, '%M %Y') AS month_name,
       COUNT(*) AS no_of_sales,
       SUM(quantity_sold_qtl * rate_per_qtl) AS total_value
FROM sale
GROUP BY DATE_FORMAT(sale_date, '%Y-%m'), DATE_FORMAT(sale_date, '%M %Y')
ORDER BY month_key;

-- Q15. Buyer-type wise purchase
SELECT b.buyer_type, SUM(s.quantity_sold_qtl) AS quintals_bought
FROM buyer b
JOIN sale s ON s.buyer_id = b.buyer_id
GROUP BY b.buyer_type;

-- Q16. Window function (MySQL 8.0+): rank farmers by earnings
SELECT farmer_name,
       SUM(total_amount) AS total_earnings,
       RANK() OVER (ORDER BY SUM(total_amount) DESC) AS earning_rank
FROM vw_sale_details
GROUP BY farmer_id, farmer_name
ORDER BY earning_rank;

-- Q17. Arhtiya-wise commission earned
SELECT arhtiya_name, SUM(arhtiya_commission) AS commission_earned
FROM vw_sale_details
GROUP BY arhtiya_name
ORDER BY commission_earned DESC;


-- ============================================================
-- 8. DEMO: FUNCTION, PROCEDURES, TRIGGER, TRANSACTION, FK
-- ============================================================

-- 8a. Function: pending amount of sale 4 (should be 63750.00)
SELECT fn_pending_amount(4) AS pending_of_sale_4;

-- 8b. Procedure: statement of farmer 3 (Balwinder Singh)
CALL sp_farmer_statement(3);

-- 8c. Procedure FAILS: payment bigger than pending
-- (select the line, press Ctrl+/ to un-comment, then Ctrl+Enter)
-- CALL sp_add_payment(4, 999999.00, 'RTGS');

-- 8d. Procedure WORKS: clears the pending amount of sale 4
-- (un-comment to run; afterwards sale 4 is fully paid)
-- CALL sp_add_payment(4, 63750.00, 'RTGS');

-- 8e. Trigger FAILS: wheat rate 2000 is below MSP 2425
-- INSERT INTO sale (arrival_id, buyer_id, sale_date, quantity_sold_qtl, rate_per_qtl)
-- VALUES (1, 1, '2026-11-01', 10.00, 2000.00);

-- 8f. Trigger FAILS: arrival 1 (120 qtl) is already fully sold
-- INSERT INTO sale (arrival_id, buyer_id, sale_date, quantity_sold_qtl, rate_per_qtl)
-- VALUES (1, 1, '2026-11-01', 10.00, 2500.00);

-- 8g. INSERT with AUTO_INCREMENT (no ID given), UPDATE, DELETE
INSERT INTO farmer (farmer_name, village, district, phone)
VALUES ('Test Farmer', 'Test Village', 'Moga', '9876500014');
SELECT * FROM farmer WHERE farmer_id = LAST_INSERT_ID();

UPDATE farmer SET phone = '9999900000' WHERE farmer_id = LAST_INSERT_ID();
SELECT * FROM farmer WHERE farmer_id = LAST_INSERT_ID();

DELETE FROM farmer WHERE farmer_id = LAST_INSERT_ID();
SELECT COUNT(*) AS test_rows_left FROM farmer WHERE district = 'Moga';

-- 8h. Transaction: change MSP, look at it, then ROLLBACK
START TRANSACTION;
UPDATE crop SET msp_per_quintal = 3000.00 WHERE crop_name = 'Wheat';
SELECT crop_name, msp_per_quintal FROM crop WHERE crop_name = 'Wheat';
ROLLBACK;
SELECT crop_name, msp_per_quintal FROM crop WHERE crop_name = 'Wheat';

-- 8i. Foreign key protection: FAILS because sale 1 has payments
-- DELETE FROM sale WHERE sale_id = 1;

-- 8j. Useful for the viva: show structure and objects
SHOW TABLES;
DESCRIBE sale;
SHOW CREATE TABLE payment;
SHOW TRIGGERS;
SHOW PROCEDURE STATUS WHERE Db = 'punjab_mandi';
SHOW FUNCTION STATUS WHERE Db = 'punjab_mandi';
