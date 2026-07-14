# -*- coding: utf-8 -*-
"""
core/db.py - Data Access layer.

All database access is concentrated here: connecting, loading the data and the
formulas, saving results and timings. The logic and runner layers never touch
pyodbc directly - so switching database (or mocking it for a test) touches only
this file. This is the separation-of-concerns the layered architecture is about.
"""

from dataclasses import dataclass

import numpy as np
import pyodbc

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=(localdb)\\MSSQLLocalDB;"
    "DATABASE=dynamic_calc;"
    "Trusted_Connection=yes;"
)


@dataclass
class Formula:
    """A single formula row from t_targil."""
    id: int
    targil: str
    tnai: str | None
    targil_false: str | None

    @property
    def display(self) -> str:
        """Human-readable form for printing: 'a + b' or 'if(cond, then, else)'."""
        if self.tnai is None:
            return self.targil
        return f"if({self.tnai}, {self.targil}, {self.targil_false})"


class Database:
    """A handle to the dynamic_calc database (data access only)."""

    def __init__(self):
        self._conn = pyodbc.connect(CONNECTION_STRING, autocommit=True)
        self._cursor = self._conn.cursor()
        self._cursor.fast_executemany = True   # fast batched inserts

    def load_data(self):
        """
        Load all rows from t_data as NumPy arrays: (data_id, a, b, c, d).
        The columns are returned contiguous, so both engines (NumPy and Numba)
        can use them directly.
        """
        rows = self._cursor.execute(
            "SELECT data_id, a, b, c, d FROM t_data ORDER BY data_id"
        ).fetchall()
        data = np.array(rows, dtype=float)
        data_id = data[:, 0].astype(int)
        a, b, c, d = (np.ascontiguousarray(data[:, k]) for k in (1, 2, 3, 4))
        return data_id, a, b, c, d

    def load_formulas(self) -> list[Formula]:
        """Load all formulas from t_targil as a list of Formula objects."""
        rows = self._cursor.execute(
            "SELECT targil_id, targil, tnai, targil_false FROM t_targil ORDER BY targil_id"
        ).fetchall()
        return [Formula(r[0], r[1], r[2], r[3]) for r in rows]

    def clear_method(self, method: str):
        """
        Delete previous results of this method and reseed the identity counters,
        so the script can be re-run cleanly.
        """
        self._cursor.execute("DELETE FROM t_results WHERE method = ?", method)
        self._cursor.execute("DELETE FROM t_log WHERE method = ?", method)
        # Reseed to the current max - prevents id inflation on re-runs
        # (the value-less form is safe: it never drops below the existing max)
        self._cursor.execute("DBCC CHECKIDENT ('t_results', RESEED)")
        self._cursor.execute("DBCC CHECKIDENT ('t_log', RESEED)")

    def save_timings(self, rows):
        """Bulk-insert timing rows: (targil_id, method, run_time)."""
        self._cursor.executemany(
            "INSERT INTO t_log (targil_id, method, run_time) VALUES (?, ?, ?)", rows
        )

    def save_results(self, rows):
        """Bulk-insert result rows: (data_id, targil_id, method, result)."""
        self._cursor.executemany(
            "INSERT INTO t_results (data_id, targil_id, method, result) VALUES (?, ?, ?, ?)", rows
        )

    def close(self):
        self._conn.close()
