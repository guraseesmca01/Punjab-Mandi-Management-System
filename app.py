"""Flask API for the Punjab Mandi Management System (MySQL locally, SQLite demo on Vercel)."""
import os
import sqlite3
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
import mysql.connector
from query_engine import QueryError, live_schema, plan_query, compile_plan
from sqlite_demo import (
    sqlite_connection,
    sqlite_execute_query,
    sqlite_farmer_statement,
    sqlite_insert_record,
    sqlite_live_schema,
)

app = Flask(__name__, static_folder=str(Path(__file__).parent / "public"), static_url_path="")
TABLES = {
    "mandi": ["mandi_name", "district", "mandi_type"],
    "farmer": ["farmer_name", "village", "district", "phone"],
    "arhtiya": ["arhtiya_name", "license_no", "phone", "mandi_id"],
    "crop": ["crop_name", "season", "msp_per_quintal"],
    "buyer": ["buyer_name", "buyer_type", "city"],
    "arrival": ["farmer_id", "arhtiya_id", "crop_id", "mandi_id", "arrival_date", "quantity_qtl", "moisture_pct"],
    "sale": ["arrival_id", "buyer_id", "sale_date", "quantity_sold_qtl", "rate_per_qtl"],
    "payment": ["sale_id", "amount", "payment_mode"],
}


def use_sqlite_demo():
    """Use embedded SQLite demo on Vercel unless a remote MYSQL_HOST is configured."""
    if os.getenv("MYSQL_HOST"):
        return False
    return bool(os.getenv("VERCEL") or os.getenv("USE_SQLITE_DEMO"))


def connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database="punjab_mandi",
    )


def serial(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def cell(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    if isinstance(v, bytes):
        return v.hex()
    return v


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/query/schema")
def query_schema():
    if use_sqlite_demo():
        db = sqlite_connection()
        try:
            schema = sqlite_live_schema(db)
            return jsonify(database="punjab_mandi", tables=schema, ollama=False, engine="sqlite")
        finally:
            db.close()

    db = cur = None
    try:
        db = connection()
        cur = db.cursor()
        schema = live_schema(cur)
        return jsonify(database="punjab_mandi", tables=schema, ollama=bool(os.getenv("OLLAMA_MODEL")), engine="mysql")
    except mysql.connector.Error:
        return jsonify(error="MySQL is not connected. Start MySQL and check your local credentials."), 503
    finally:
        if cur is not None:
            cur.close()
        if db is not None:
            db.close()


@app.post("/api/query")
def run_query():
    payload = request.get_json(silent=True)
    prompt = payload.get("prompt") if isinstance(payload, dict) else None

    if use_sqlite_demo():
        db = sqlite_connection()
        try:
            schema = sqlite_live_schema(db)
            plan = plan_query(prompt, schema)
            sql, params, capped = compile_plan(plan, schema)
            columns, values = sqlite_execute_query(db, sql, params)
            truncated = capped and len(values) > 1000
            if truncated:
                values = values[:1000]
            rendered_sql = sql if not params else f"{sql}  -- params: {params}"
            return jsonify(
                columns=columns,
                rows=[[cell(v) for v in row] for row in values],
                row_count=len(values),
                truncated=truncated,
                sql=rendered_sql,
                database="punjab_mandi",
                engine="sqlite",
            )
        except QueryError as exc:
            return jsonify(error=str(exc)), 400
        except sqlite3.Error as exc:
            return jsonify(error="Could not run this query: " + str(exc)), 400
        finally:
            db.close()

    db = cur = None
    try:
        db = connection()
        db.start_transaction(readonly=True)
        cur = db.cursor()
        schema = live_schema(cur)
        plan = plan_query(prompt, schema)
        sql, params, capped = compile_plan(plan, schema)
        cur.execute(sql, tuple(params))
        columns = list(cur.column_names)
        values = cur.fetchall()
        truncated = capped and len(values) > 1000
        if truncated:
            values = values[:1000]
        return jsonify(
            columns=columns,
            rows=[[cell(v) for v in row] for row in values],
            row_count=len(values),
            truncated=truncated,
            sql=cur.statement,
            database="punjab_mandi",
            engine="mysql",
        )
    except QueryError as exc:
        return jsonify(error=str(exc)), 400
    except mysql.connector.Error as exc:
        return jsonify(error="MySQL could not run this query: " + str(exc)), 503 if db is None else 400
    finally:
        if cur is not None:
            cur.close()
        if db is not None:
            db.rollback()
            db.close()


@app.get("/api/data")
def data():
    if use_sqlite_demo():
        db = sqlite_connection()
        try:
            result = {"engine": "sqlite"}
            for table in TABLES:
                rows = db.execute(f"SELECT * FROM `{table}` ORDER BY `{table}_id`").fetchall()
                result[table] = [{key: serial(row[key]) for key in row.keys()} for row in rows]
            return jsonify(result)
        finally:
            db.close()

    db = cur = None
    try:
        db = connection()
        cur = db.cursor(dictionary=True)
        result = {"engine": "mysql"}
        for table in TABLES:
            cur.execute(f"SELECT * FROM `{table}` ORDER BY `{table}_id`")
            result[table] = [{key: serial(value) for key, value in row.items()} for row in cur.fetchall()]
        return jsonify(result)
    except mysql.connector.Error:
        return jsonify(error="Cannot connect to punjab_mandi. Check MySQL and your credentials."), 503
    finally:
        if cur is not None:
            cur.close()
        if db is not None:
            db.close()


@app.post("/api/<table>")
def add_record(table):
    if table not in TABLES:
        return jsonify(error="Unknown table."), 404
    values = request.get_json(silent=True)
    columns = TABLES[table]
    if not isinstance(values, dict) or not all(c in values for c in columns):
        return jsonify(error="Missing required fields."), 400

    try:
        for col in ("quantity_qtl", "quantity_sold_qtl", "rate_per_qtl", "msp_per_quintal", "amount"):
            if col in columns and not Decimal(str(values[col])) > 0:
                raise ValueError("Amounts, rates and quantities must be positive.")
    except (ValueError, ArithmeticError, TypeError) as exc:
        return jsonify(error=str(exc)), 400

    if use_sqlite_demo():
        db = sqlite_connection()
        try:
            sqlite_insert_record(db, table, columns, values)
            db.commit()
            return jsonify(message="Record saved"), 201
        except (sqlite3.Error, ValueError, ArithmeticError, TypeError) as exc:
            db.rollback()
            return jsonify(error=str(exc)), 400
        finally:
            db.close()

    db = cur = None
    try:
        db = connection()
        cur = db.cursor(buffered=True)
        if table == "payment":
            # Lock sale before checking the balance to serialize payments.
            cur.execute("SELECT sale_id FROM sale WHERE sale_id=%s FOR UPDATE", (values["sale_id"],))
            if cur.fetchone() is None:
                raise ValueError("Unknown sale.")
            cur.callproc("sp_add_payment", (values["sale_id"], values["amount"], values["payment_mode"]))
            for result in cur.stored_results():
                result.fetchall()
        else:
            if table == "arrival":
                cur.execute("SELECT mandi_id FROM arhtiya WHERE arhtiya_id=%s", (values["arhtiya_id"],))
                agent = cur.fetchone()
                if agent is None or int(agent[0]) != int(values["mandi_id"]):
                    raise ValueError("Choose an arhtiya registered at this mandi.")
            if table == "sale":
                # The database trigger enforces MSP and available quantity.
                cur.execute("SELECT arrival_date FROM arrival WHERE arrival_id=%s FOR UPDATE", (values["arrival_id"],))
                arrival = cur.fetchone()
                if arrival is None or date.fromisoformat(values["sale_date"]) < arrival[0]:
                    raise ValueError("Sale date must be on or after arrival date.")
            quoted = ", ".join(f"`{col}`" for col in columns)
            placeholders = ", ".join(["%s"] * len(columns))
            cur.execute(f"INSERT INTO `{table}` ({quoted}) VALUES ({placeholders})", tuple(values[c] for c in columns))
        db.commit()
        return jsonify(message="Record saved"), 201
    except (mysql.connector.Error, ValueError, ArithmeticError, TypeError) as exc:
        if db is not None:
            db.rollback()
        return jsonify(error=str(exc)), 400
    finally:
        if cur is not None:
            cur.close()
        if db is not None:
            db.close()


@app.get("/api/farmer-statement/<int:farmer_id>")
def farmer_statement(farmer_id):
    if use_sqlite_demo():
        db = sqlite_connection()
        try:
            return jsonify(sqlite_farmer_statement(db, farmer_id))
        except sqlite3.Error as exc:
            return jsonify(error=str(exc)), 400
        finally:
            db.close()

    db = cur = None
    try:
        db = connection()
        cur = db.cursor(dictionary=True)
        cur.callproc("sp_farmer_statement", (farmer_id,))
        rows = []
        for result in cur.stored_results():
            rows.extend({k: serial(v) for k, v in row.items()} for row in result.fetchall())
        return jsonify(rows)
    except mysql.connector.Error as exc:
        return jsonify(error=str(exc)), 400
    finally:
        if cur is not None:
            cur.close()
        if db is not None:
            db.close()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("APP_PORT", "5000")), debug=False)
