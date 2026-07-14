# -*- coding: utf-8 -*-
"""
verify_results.py - verification script: did all methods reach the same results?

For each (data row, formula) combination there is one result per method in the
t_results table. The script compares them against each other and reports mismatches.

Note on comparing floating-point numbers:
floats are never compared with "exactly equal" - each language may round the last
bit slightly differently (a difference of 0.0000000001 is not a computation error).
So the comparison uses a tiny tolerance, as is standard practice in the industry.

Run:  python verify_results.py
"""

import math

import pyodbc

TOLERANCE = 1e-9   # relative tolerance: a difference smaller than this is treated as "equal"

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=(localdb)\\MSSQLLocalDB;"
    "DATABASE=dynamic_calc;"
    "Trusted_Connection=yes;"
)

conn = pyodbc.connect(CONNECTION_STRING)
cursor = conn.cursor()

# Fetch all results, ordered so all methods of the same combination are adjacent
rows = cursor.execute("""
    SELECT data_id, targil_id, method, result
    FROM t_results
    ORDER BY targil_id, data_id, method
""").fetchall()

# Group: a dict keyed by (row, formula) whose value is {method: result}
grouped: dict[tuple[int, int], dict[str, float]] = {}
for data_id, targil_id, method, result in rows:
    grouped.setdefault((data_id, targil_id), {})[method] = result

methods = sorted({m for per_key in grouped.values() for m in per_key})
print(f"שיטות שנמצאו בטבלה: {', '.join(methods)}")
print(f"צירופים להשוואה (רשומה+נוסחה): {len(grouped):,}\n")

# The comparison itself
mismatches = []      # value mismatches
missing = []         # combinations missing a method

for key, per_method in grouped.items():
    if len(per_method) < len(methods):
        missing.append(key)
        continue

    values = list(per_method.values())
    baseline = values[0]
    for value in values[1:]:
        # Compare with relative tolerance (and absolute too, for values near zero)
        if not math.isclose(baseline, value, rel_tol=TOLERANCE, abs_tol=TOLERANCE):
            mismatches.append((key, per_method))
            break

# ------------------------------ Summary report ------------------------------

if missing:
    print(f"אזהרה: {len(missing)} צירופים חסרי שיטה (הרצה חלקית?)")
    for key in missing[:5]:
        print(f"   רשומה {key[0]}, נוסחה {key[1]}")

if mismatches:
    print(f"נמצאו {len(mismatches)} אי-התאמות!")
    for (data_id, targil_id), per_method in mismatches[:10]:
        print(f"   רשומה {data_id}, נוסחה {targil_id}:")
        for method, value in per_method.items():
            print(f"      {method:<20} = {value!r}")
else:
    print("=" * 50)
    print("כל התוצאות זהות בין כל השיטות - האימות עבר!")
    print("=" * 50)

conn.close()
