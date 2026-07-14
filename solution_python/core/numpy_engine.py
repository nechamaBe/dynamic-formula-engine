# -*- coding: utf-8 -*-
"""
core/numpy_engine.py - Logic layer for the NumPy (vectorized) method.

Pure computation: translates a formula string into a NumPy expression and
evaluates it over whole arrays at once. Knows nothing about the database -
it receives the columns as arrays and returns results, so it can be tested
in isolation with hand-made numbers.
"""

import re
import time

import numpy as np


def translate_formula(formula: str) -> str:
    """
    Translate from the "formula language" to NumPy syntax:
      ^ -> ** (exponent in Python), and sqrt/log/abs get the np. prefix.
    Example: 'sqrt(c^2 + d^2)' -> 'np.sqrt(c**2 + d**2)'
    """
    expr = formula.replace("^", "**")
    expr = re.sub(r"\b(sqrt|log|abs)\b", r"np.\1", expr)
    return expr


class NumpyEngine:
    """Evaluates formulas over the loaded columns using vectorized NumPy."""

    def __init__(self, a, b, c, d, repeats: int = 3):
        self._repeats = repeats
        # eval environment: only our variables, empty __builtins__ (basic security -
        # the formula cannot run arbitrary code).
        self._namespace = {"a": a, "b": b, "c": c, "d": d, "np": np, "__builtins__": {}}

    def _build_expression(self, formula) -> str:
        """Plain formula translated as is; a conditional is wrapped in np.where(...)."""
        if formula.tnai is None:
            return translate_formula(formula.targil)
        return (
            f"np.where({translate_formula(formula.tnai)}, "
            f"{translate_formula(formula.targil)}, "
            f"{translate_formula(formula.targil_false)})"
        )

    def compute(self, formula):
        """
        Compute the formula over all rows.
        Returns (result_array, run_time_seconds), measured best-of-3.
        """
        compiled = compile(self._build_expression(formula), "<formula>", "eval")
        run_time = float("inf")
        result = None
        for _ in range(self._repeats):
            start = time.perf_counter()
            result = eval(compiled, self._namespace)
            run_time = min(run_time, time.perf_counter() - start)
        return np.asarray(result, dtype=float), run_time
