"""Embedded SQLite demo database matching database.sql for serverless deployments."""
import os
import re
import sqlite3
from datetime import date
from decimal import Decimal

DB_PATH = os.getenv("SQLITE_DB_PATH", "/tmp/punjab_mandi.db")

SCHEMA_AND_SEED_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS mandi (
    mandi_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    mandi_name  TEXT COLLATE NOCASE NOT NULL,
    district    TEXT COLLATE NOCASE NOT NULL,
    mandi_type  TEXT COLLATE NOCASE NOT NULL CHECK (mandi_type IN ('Main Yard', 'Sub Yard', 'Purchase Centre'))
);

CREATE TABLE IF NOT EXISTS farmer (
    farmer_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_name  TEXT COLLATE NOCASE NOT NULL,
    village      TEXT COLLATE NOCASE NOT NULL,
    district     TEXT COLLATE NOCASE NOT NULL,
    phone        TEXT COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS arhtiya (
    arhtiya_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    arhtiya_name  TEXT COLLATE NOCASE NOT NULL,
    license_no    TEXT COLLATE NOCASE NOT NULL UNIQUE,
    phone         TEXT COLLATE NOCASE,
    mandi_id      INTEGER NOT NULL REFERENCES mandi (mandi_id)
);

CREATE TABLE IF NOT EXISTS crop (
    crop_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    crop_name        TEXT COLLATE NOCASE NOT NULL UNIQUE,
    season           TEXT COLLATE NOCASE NOT NULL CHECK (season IN ('Rabi', 'Kharif', 'Zaid')),
    msp_per_quintal  REAL NOT NULL CHECK (msp_per_quintal > 0)
);

CREATE TABLE IF NOT EXISTS buyer (
    buyer_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_name  TEXT COLLATE NOCASE NOT NULL,
    buyer_type  TEXT COLLATE NOCASE NOT NULL CHECK (buyer_type IN ('Government', 'Cooperative', 'Private')),
    city        TEXT COLLATE NOCASE
);

CREATE TABLE IF NOT EXISTS arrival (
    arrival_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id     INTEGER NOT NULL REFERENCES farmer (farmer_id),
    arhtiya_id    INTEGER NOT NULL REFERENCES arhtiya (arhtiya_id),
    crop_id       INTEGER NOT NULL REFERENCES crop (crop_id),
    mandi_id      INTEGER NOT NULL REFERENCES mandi (mandi_id),
    arrival_date  TEXT NOT NULL,
    quantity_qtl  REAL NOT NULL CHECK (quantity_qtl > 0),
    moisture_pct  REAL
);

CREATE TABLE IF NOT EXISTS sale (
    sale_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    arrival_id         INTEGER NOT NULL REFERENCES arrival (arrival_id),
    buyer_id           INTEGER NOT NULL REFERENCES buyer (buyer_id),
    sale_date          TEXT NOT NULL,
    quantity_sold_qtl  REAL NOT NULL CHECK (quantity_sold_qtl > 0),
    rate_per_qtl       REAL NOT NULL CHECK (rate_per_qtl > 0)
);

CREATE TABLE IF NOT EXISTS payment (
    payment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id       INTEGER NOT NULL REFERENCES sale (sale_id),
    payment_date  TEXT NOT NULL,
    amount        REAL NOT NULL CHECK (amount > 0),
    payment_mode  TEXT COLLATE NOCASE NOT NULL CHECK (payment_mode IN ('RTGS', 'NEFT', 'UPI', 'Cheque', 'Cash'))
);

CREATE VIEW IF NOT EXISTS vw_sale_details AS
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
       ROUND(s.quantity_sold_qtl * s.rate_per_qtl, 2) AS total_amount,
       ROUND(s.quantity_sold_qtl * s.rate_per_qtl * 0.025, 2) AS arhtiya_commission,
       ROUND(s.quantity_sold_qtl * s.rate_per_qtl - ROUND(s.quantity_sold_qtl * s.rate_per_qtl * 0.025, 2), 2) AS net_to_farmer
FROM sale s
JOIN arrival r ON s.arrival_id = r.arrival_id
JOIN farmer  f ON r.farmer_id  = f.farmer_id
JOIN arhtiya a ON r.arhtiya_id = a.arhtiya_id
JOIN mandi   m ON r.mandi_id   = m.mandi_id
JOIN crop    c ON r.crop_id    = c.crop_id
JOIN buyer   b ON s.buyer_id   = b.buyer_id;

CREATE VIEW IF NOT EXISTS vw_payment_status AS
SELECT s.sale_id,
       b.buyer_name,
       ROUND(s.quantity_sold_qtl * s.rate_per_qtl, 2) AS total_amount,
       ROUND(IFNULL(p.paid, 0), 2) AS paid_amount,
       ROUND(s.quantity_sold_qtl * s.rate_per_qtl - IFNULL(p.paid, 0), 2) AS pending_amount
FROM sale s
JOIN buyer b ON s.buyer_id = b.buyer_id
LEFT JOIN (SELECT sale_id, SUM(amount) AS paid
           FROM payment
           GROUP BY sale_id) p ON s.sale_id = p.sale_id;
"""

SEED_DATA_SQL = """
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
"""


def sqlite_connection():
    """Return an initialized SQLite connection with the seeded schema."""
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA_AND_SEED_SQL)
    cur = db.execute("SELECT COUNT(*) FROM mandi")
    if cur.fetchone()[0] == 0:
        db.executescript(SEED_DATA_SQL)
        db.commit()
    return db


def sqlite_live_schema(db):
    """Return {table_or_view: [columns...]} matching query_engine.live_schema."""
    objects = db.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    schema = {}
    for row in objects:
        name = row[0]
        quoted = '"' + name.replace('"', '""') + '"'
        cols = db.execute(f"PRAGMA table_info({quoted})").fetchall()
        schema[name] = [c[1] for c in cols]
    return schema


def sqlite_execute_query(db, sql, params):
    """Execute a compiled query plan SQL statement against SQLite."""
    if sql == "SHOW TABLES":
        cur = db.execute(
            "SELECT name AS Tables_in_punjab_mandi FROM sqlite_master "
            "WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        return [d[0] for d in cur.description], [list(r) for r in cur.fetchall()]

    m = re.fullmatch(r"DESCRIBE `(.+)`", sql)
    if m:
        table = m[1].replace("``", "`")
        quoted = '"' + table.replace('"', '""') + '"'
        cur = db.execute(f"PRAGMA table_info({quoted})")
        rows = [[r[1], r[2] or "TEXT", "NO" if r[3] else "YES", "PRI" if r[5] else "", r[4]] for r in cur.fetchall()]
        return ["Field", "Type", "Null", "Key", "Default"], rows

    sqlite_sql = sql.replace("%s", "?")
    cur = db.execute(sqlite_sql, tuple(params))
    return [d[0] for d in cur.description], [list(r) for r in cur.fetchall()]


def sqlite_insert_record(db, table, columns, values):
    """Validate business rules and insert a record into SQLite."""
    if table == "payment":
        row = db.execute("SELECT sale_id FROM sale WHERE sale_id = ?", (values["sale_id"],)).fetchone()
        if row is None:
            raise ValueError("Unknown sale.")
        status = db.execute(
            "SELECT pending_amount FROM vw_payment_status WHERE sale_id = ?",
            (values["sale_id"],),
        ).fetchone()
        if status is None:
            raise ValueError("Unknown sale.")
        if Decimal(str(values["amount"])) > Decimal(str(status["pending_amount"])):
            raise ValueError("Payment exceeds the pending amount.")
        db.execute(
            "INSERT INTO payment (sale_id, payment_date, amount, payment_mode) VALUES (?, ?, ?, ?)",
            (values["sale_id"], date.today().isoformat(), values["amount"], values["payment_mode"]),
        )
        return

    if table == "arrival":
        agent = db.execute("SELECT mandi_id FROM arhtiya WHERE arhtiya_id = ?", (values["arhtiya_id"],)).fetchone()
        if agent is None or int(agent[0]) != int(values["mandi_id"]):
            raise ValueError("Choose an arhtiya registered at this mandi.")

    if table == "sale":
        arrival = db.execute(
            "SELECT a.arrival_date, a.quantity_qtl, c.msp_per_quintal "
            "FROM arrival a JOIN crop c ON c.crop_id = a.crop_id WHERE a.arrival_id = ?",
            (values["arrival_id"],),
        ).fetchone()
        if arrival is None:
            raise ValueError("Unknown arrival.")
        if date.fromisoformat(str(values["sale_date"])) < date.fromisoformat(str(arrival["arrival_date"])):
            raise ValueError("Sale date must be on or after arrival date.")
        if Decimal(str(values["rate_per_qtl"])) < Decimal(str(arrival["msp_per_quintal"])):
            raise ValueError("Sale rejected: rate is below MSP.")
        sold = db.execute(
            "SELECT IFNULL(SUM(quantity_sold_qtl), 0) FROM sale WHERE arrival_id = ?",
            (values["arrival_id"],),
        ).fetchone()[0]
        if Decimal(str(sold)) + Decimal(str(values["quantity_sold_qtl"])) > Decimal(str(arrival["quantity_qtl"])):
            raise ValueError("Sale rejected: quantity exceeds crop arrived.")

    quoted = ", ".join(f"`{col}`" for col in columns)
    placeholders = ", ".join(["?"] * len(columns))
    db.execute(
        f"INSERT INTO `{table}` ({quoted}) VALUES ({placeholders})",
        tuple(values[c] for c in columns),
    )


def sqlite_farmer_statement(db, farmer_id):
    """Return farmer statement rows matching sp_farmer_statement."""
    cur = db.execute(
        """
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
        WHERE d.farmer_id = ?
        ORDER BY d.sale_date
        """,
        (farmer_id,),
    )
    return [dict(row) for row in cur.fetchall()]
