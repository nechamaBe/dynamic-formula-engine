# -*- coding: utf-8 -*-
"""
02_fill_data.py
Fill the t_data table with a million rows of random data.

*** Documented alternative - NOT part of the active flow ***
The active flow fills the data inside the database itself (02_fill_data.sql),
where the data is generated where it is stored - with no data transfer at all.
This file demonstrates the alternative approach (generate in Python + bulk load),
and is included for comparison: it shows that choosing the in-database SQL
approach was done with knowledge of both paths.

Strategy: Bulk Load instead of a million INSERT statements -
1. Generate all the data in memory at once with NumPy
2. Write it to a temporary CSV file
3. Load the whole file into the database with a single BULK INSERT (hundreds of times faster)

Run:  python 02_fill_data.py
"""

import os
import time
import tempfile

import numpy as np
import pyodbc

# ------------------------------ Settings ------------------------------

ROWS = 1_000_000          # number of rows required by the assignment
MIN_VAL, MAX_VAL = 0.1, 100.0  # value range: positive, so log and sqrt are always valid

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=(localdb)\\MSSQLLocalDB;"
    "DATABASE=dynamic_calc;"
    "Trusted_Connection=yes;"
)

# ------------------------------ Step 1: generate the data ------------------------------

print(f"יוצר {ROWS:,} רשומות רנדומליות בזיכרון...")
start = time.perf_counter()

rng = np.random.default_rng(seed=42)  # fixed seed so the run is reproducible

data_id = np.arange(1, ROWS + 1)                          # running ids 1..1,000,000
values = rng.uniform(MIN_VAL, MAX_VAL, size=(ROWS, 4))    # 4 columns of random values
values = np.round(values, 2)                              # round to 2 decimals - easy to read and check

print(f"   הושלם תוך {time.perf_counter() - start:.2f} שניות")

# ------------------------------ Step 2: write to CSV ------------------------------

csv_path = os.path.join(tempfile.gettempdir(), "t_data_bulk.csv")
print(f"כותב לקובץ CSV זמני: {csv_path}")
start = time.perf_counter()

table = np.column_stack([data_id, values])
np.savetxt(csv_path, table, fmt="%d,%.2f,%.2f,%.2f,%.2f", delimiter=",")

print(f"   הושלם תוך {time.perf_counter() - start:.2f} שניות")

# ------------------------------ Step 3: load into the database via BULK INSERT ------------------------------

print("טוען את הקובץ למסד הנתונים (BULK INSERT)...")
start = time.perf_counter()

conn = pyodbc.connect(CONNECTION_STRING, autocommit=True)
cursor = conn.cursor()

# Clear the table before a re-run (DELETE and not TRUNCATE because of the foreign keys)
cursor.execute("DELETE FROM t_results")
cursor.execute("DELETE FROM t_data")

cursor.execute(f"""
    BULK INSERT t_data
    FROM '{csv_path}'
    WITH (
        FIELDTERMINATOR = ',',
        ROWTERMINATOR   = '\\n',
        TABLOCK                    -- full table lock = faster load
    )
""")

print(f"   הושלם תוך {time.perf_counter() - start:.2f} שניות")

# ------------------------------ Verification ------------------------------

count = cursor.execute("SELECT COUNT(*) FROM t_data").fetchval()
sample = cursor.execute("SELECT TOP 3 * FROM t_data ORDER BY data_id").fetchall()

print(f"\nסהכ רשומות בטבלה: {count:,}")
print("שלוש הרשומות הראשונות:")
for row in sample:
    print(f"   id={row.data_id}  a={row.a}  b={row.b}  c={row.c}  d={row.d}")

conn.close()
os.remove(csv_path)  # clean up the temporary file
print("\nסיום בהצלחה!")
