# -*- coding: utf-8 -*-
"""
calc_numpy.py - Method 1 runner: dynamic formula evaluation with vectorized NumPy.

Thin orchestration layer. It wires the three layers together:
  - Data  (core.db.Database)      - loads data/formulas, saves results/timings
  - Logic (core.numpy_engine)     - translates and computes, unaware of the database
  - Runner (this file)            - measures, prints, and passes data between layers

Run:  python calc_numpy.py
"""

import time

from core.db import Database
from core.numpy_engine import NumpyEngine

METHOD_NAME = "Python-NumPy"
SAMPLE_SIZE = 1000   # how many results to persist per formula (sample for cross-method verification)

# ---- Data layer: load the data and formulas ----
print("טוען מיליון רשומות מהמסד לזיכרון...")
db = Database()

load_start = time.perf_counter()
data_id, a, b, c, d = db.load_data()
print(f"   נטענו {len(data_id):,} רשומות תוך {time.perf_counter() - load_start:.1f} שניות")
print("   (זמן הטעינה אינו חלק ממדידת החישוב - הוא זהה לכל נוסחה)\n")

db.clear_method(METHOD_NAME)
formulas = db.load_formulas()

# ---- Logic layer: the NumPy engine (knows nothing about the database) ----
engine = NumpyEngine(a, b, c, d)

# ---- Runner: compute each formula, collect results and timings ----
print(f"{'נוסחה':<40} {'זמן (שניות)':>12}")
print("-" * 55)

results_to_save = []
log_to_save = []
for formula in formulas:
    result, run_time = engine.compute(formula)
    print(f"{formula.display:<40} {run_time:>12.4f}")

    log_to_save.append((formula.id, METHOD_NAME, run_time))
    # Save a sample: the first 1000 rows (same sample across all methods)
    for i in range(SAMPLE_SIZE):
        results_to_save.append((int(data_id[i]), formula.id, METHOD_NAME, float(result[i])))

# ---- Data layer: persist the results and timings ----
print("\nשומר תוצאות וזמנים במסד...")
db.save_timings(log_to_save)
db.save_results(results_to_save)

total = sum(t for _, _, t in log_to_save)
print(f"נשמרו {len(results_to_save):,} תוצאות מדגם ו-{len(log_to_save)} רשומות לוג")
print(f"\nסהכ זמן חישוב על כל {len(formulas)} הנוסחאות: {total:.3f} שניות")

db.close()
