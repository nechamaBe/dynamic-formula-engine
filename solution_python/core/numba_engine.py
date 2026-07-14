# -*- coding: utf-8 -*-
"""
core/numba_engine.py - Logic layer for the Numba (JIT) method.

Pure computation: generates a per-row loop function from the formula and compiles
it to machine code with Numba (the Python equivalent of C#'s Expression Trees).
Knows nothing about the database.
"""

import math
import re
import time

import numpy as np
from numba import njit


def translate_expression(expr: str) -> str:
    """
    Translate an expression to a line inside the loop:
      ^ -> ** , sqrt/log get the math. prefix (scalar versions), a -> a[i], etc.
    Example: 'sqrt(c^2 + d^2)' -> 'math.sqrt(c[i]**2 + d[i]**2)'
    """
    e = expr.replace("^", "**")
    e = re.sub(r"\b(sqrt|log)\b", r"math.\1", e)
    e = re.sub(r"\b([abcd])\b", r"\1[i]", e)
    return e


def build_kernel(formula):
    """
    Build a per-row loop function for the formula and JIT-compile it with Numba.
    A conditional formula becomes a real if inside the loop, so each row computes
    only the relevant branch - the key advantage over np.where.
    """
    if formula.tnai is None:
        body = f"out[i] = {translate_expression(formula.targil)}"
    else:
        body = (
            f"out[i] = ({translate_expression(formula.targil)}) "
            f"if ({translate_expression(formula.tnai)}) "
            f"else ({translate_expression(formula.targil_false)})"
        )

    # Build the function source as text and turn it into a live function with exec.
    # The environment is deliberately restricted: only math + range/abs are available.
    source = (
        "def kernel(a, b, c, d, out):\n"
        "    for i in range(out.shape[0]):\n"
        f"        {body}\n"
    )
    namespace = {"math": math, "__builtins__": {"range": range, "abs": abs}}
    exec(source, namespace)

    # The moment equivalent to C#'s Compile(): the function is compiled to machine code
    return njit(namespace["kernel"])


class NumbaEngine:
    """Evaluates formulas over the loaded columns using Numba-compiled per-row loops."""

    def __init__(self, a, b, c, d, repeats: int = 3):
        self._a, self._b, self._c, self._d = a, b, c, d
        self._repeats = repeats
        self._out = np.empty(len(a), dtype=float)   # reused results buffer

    def compute(self, formula):
        """
        Compute the formula over all rows.
        Returns (result_array, run_time_seconds). Warm-up (compilation) is
        excluded from the measurement; measured best-of-3.
        """
        kernel = build_kernel(formula)
        a, b, c, d, out = self._a, self._b, self._c, self._d, self._out

        # Warm-up: the first call triggers Numba's compilation, run on a small
        # slice so the one-time compilation time is not counted.
        kernel(a[:16], b[:16], c[:16], d[:16], out[:16])

        run_time = float("inf")
        for _ in range(self._repeats):
            start = time.perf_counter()
            kernel(a, b, c, d, out)
            run_time = min(run_time, time.perf_counter() - start)
        return out, run_time
