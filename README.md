# Punjab Mandi Query App

A local frontend for the MySQL database punjab_mandi. Common English requests
are translated into real SQL and executed by MySQL, with the result set shown
as a table, not an AI-generated summary.

## Start on Mac (M1/M2)

1. Start your MySQL Server. Open MySQL Workbench and connect using your existing
   username and password.
2. Verify the punjab_mandi database appears in Schemas. If it does not exist,
   open database.sql in Workbench and run it once. WARNING: database.sql drops
   and recreates punjab_mandi; never rerun it if you want to preserve your data.
3. Extract the ZIP. Open Terminal and navigate into Punjab_Mandi_Query_App.
   For example, if it is in Downloads:

       cd ~/Downloads/Punjab_Mandi_Query_App
       bash start.sh

   Enter your MySQL username (usually root) and password when Terminal asks.
   Password entry remains invisible while typing; this is normal.
4. Open http://127.0.0.1:5000 in your browser. Look for "Connected to MySQL."
   Keep Terminal open while using the application.

The Flask backend connects to the same MySQL server as Workbench, not to the
Workbench desktop app itself. Default host 127.0.0.1, default port 3306.
If your Workbench connection uses a different host or port, set the matching
environment variables before starting:

    export MYSQL_HOST=127.0.0.1
    export MYSQL_PORT=3306
    bash start.sh

## Test these requests

- farmers
- Show all tables
- Show all records from farmer
- Farmers from Ludhiana
- Show name and village of farmers
- How many buyers are there?
- Crops where MSP is above 3000
- Pending payments
- Sales details
- Total revenue by crop
- Describe payment

The output uses live MySQL column names and data. Results include the number of
rows, optional executed SQL, and CSV export. Requests return at most 1000 rows
for safety; narrow a request to see a more specific subset. The database schema
is read dynamically, so new tables can be queried by name.

## Optional local model (Ollama)

No model or API key is required for the standard requests above. For more
flexible language, Ollama can interpret unmatched requests into a structured query
plan. The model is never asked to invent a result; MySQL still executes the plan.

1. Start Ollama on your Mac (Ollama app or ollama serve in another terminal).
2. Run ollama list to see your actual installed model name.
3. Replace the example below with the exact model name shown by ollama list:

       export OLLAMA_MODEL='qwen3.5:4b'
       bash start.sh

Only the prompt and schema are given to the local model, not returned result
rows. This version supports a single table or existing view, projection,
AND filters, count/sum/average/min/max, grouping and sorting. Complex joins,
nested SQL, and write operations are not supported by the language query engine.
The model may misinterpret a question; check the optional generated SQL.

## Safety and troubleshooting

- The question endpoint only builds read-only queries using schema-validated
  identifiers, bound parameters, and a read-only database transaction.
- The prior management screens are retained. They have add-record functions
  based on the original database. Do not expose this local Flask server to the
  internet: it has no authentication.
- If the query page says Not connected, check that MySQL is running and that
  the username/password and database are correct. The query screen cannot
  use sample data as a substitute for a live MySQL result.
- If port 5000 is taken by another service on macOS, set APP_PORT=5050 and open
  http://127.0.0.1:5050 instead.

## Source files

app.py: Flask API and MySQL connection
query_engine.py: plain-language parser, optional local model, secure SQL builder
frontend/: HTML, CSS and JavaScript
database.sql: unchanged original MySQL script
test_query_engine.py: automated tests (python -m unittest -v)
