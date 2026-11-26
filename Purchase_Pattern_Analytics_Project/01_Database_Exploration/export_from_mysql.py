"""
Export the Transaction dataset from the MySQL server to a CSV file.

The Word brief gives the host and a username only. The port, schema (database) name and table name are NOT in it,
so this script does not guess them. Put them in environment variables first (never type the password into a file
that goes to GitHub):

    Windows (PowerShell):
        $env:DB_HOST="..."; $env:DB_PORT="3306"; $env:DB_USER="..."; $env:DB_PASSWORD="..."; $env:DB_NAME="..."
    Mac/Linux:
        export DB_HOST=... DB_PORT=3306 DB_USER=... DB_PASSWORD=... DB_NAME=...

Step 1: run `python export_from_mysql.py` -> prints all tables in the schema.
Step 2: set DB_TABLE to the transaction table and run again -> writes transaction_data_raw.csv
"""
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, inspect, text

cfg = {k: os.environ.get(k) for k in ["DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME"]}
missing = [k for k, v in cfg.items() if not v]
if missing:
    raise SystemExit(f"Set these environment variables first: {', '.join(missing)}")

url = f"mysql+pymysql://{cfg['DB_USER']}:{cfg['DB_PASSWORD']}@{cfg['DB_HOST']}:{cfg['DB_PORT']}/{cfg['DB_NAME']}"
engine = create_engine(url)

table = os.environ.get("DB_TABLE")
if not table:
    print("Tables in schema:", inspect(engine).get_table_names())
    raise SystemExit("Set DB_TABLE to the transaction table name and run again.")

with engine.connect() as conn:
    rows = conn.execute(text(f"SELECT COUNT(*) FROM `{table}`")).scalar()
    print(f"{table}: {rows:,} rows")
    df = pd.read_sql(text(f"SELECT * FROM `{table}`"), conn)

out = Path(__file__).parent / "transaction_data_raw.csv"
df.to_csv(out, index=False)
print("Saved", out, df.shape)
