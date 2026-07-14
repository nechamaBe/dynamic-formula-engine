# -*- coding: utf-8 -*-
"""
export_log.py - export the timing data from the t_log table to a JSON file.

The report screen (React) is hosted on GitHub Pages - a static server that
cannot access a local database. So the timings are exported to a JSON file
that is bundled with the app. After every re-run of the methods - run the export again.

Run:  python export_log.py
"""

import json
import os

import pyodbc

# The file is written directly into the app's directory
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "report-screen", "src", "timings.json")

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=(localdb)\\MSSQLLocalDB;"
    "DATABASE=dynamic_calc;"
    "Trusted_Connection=yes;"
)

conn = pyodbc.connect(CONNECTION_STRING)
cursor = conn.cursor()

rows = cursor.execute("""
    SELECT l.targil_id,
           t.targil,
           t.tnai,
           t.targil_false,
           l.method,
           l.run_time
    FROM t_log AS l
    JOIN t_targil AS t ON t.targil_id = l.targil_id
    ORDER BY l.targil_id, l.method
""").fetchall()

data = [
    {
        "targil_id": r.targil_id,
        "targil": r.targil,
        "tnai": r.tnai,
        "targil_false": r.targil_false,
        "method": r.method,
        "run_time": r.run_time,
    }
    for r in rows
]

os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"יוצאו {len(data)} רשומות זמן אל: {os.path.abspath(OUTPUT_PATH)}")
conn.close()
