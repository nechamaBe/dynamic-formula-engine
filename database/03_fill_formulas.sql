-- ============================================================
-- 03_fill_formulas.sql
-- Fill the t_targil formulas table - 13 example formulas.
--
-- The formulas are stored in a uniform syntax (the system's "formula language"):
--   ^ = power, sqrt = square root, log = natural logarithm, abs = absolute value
-- Each of the calculation methods translates this syntax into its own language.
--
-- A conditional formula uses three columns:
--   tnai = the condition, targil = what to compute when the condition holds,
--   targil_false = what to compute when the condition does not hold.
--
-- Run: sqlcmd -S "(localdb)\MSSQLLocalDB" -d dynamic_calc -i 03_fill_formulas.sql
-- ============================================================

USE dynamic_calc;
GO

SET NOCOUNT ON;

-- Cleanup before a re-run (first the tables that reference t_targil via a foreign key)
DELETE FROM t_log;
DELETE FROM t_results;
DELETE FROM t_targil;

INSERT INTO t_targil (targil_id, targil, tnai, targil_false) VALUES
-- ---------- Simple formulas ----------
(1,  'a + b',             NULL,      NULL),   -- add two fields
(2,  'c * 2',             NULL,      NULL),   -- multiply a field by a constant
(3,  'a - b',             NULL,      NULL),   -- subtract two fields
(4,  'd / 4',             NULL,      NULL),   -- divide a field by a constant

-- ---------- Complex formulas ----------
(5,  '(a + b) * 8',       NULL,      NULL),   -- add two fields, times a constant
(6,  'sqrt(c^2 + d^2)',   NULL,      NULL),   -- square root of a sum of squares
(7,  'log(b) + c',        NULL,      NULL),   -- natural log of a field, plus another field
(8,  'abs(d - b)',        NULL,      NULL),   -- absolute value of a difference

-- ---------- Conditional formulas (bonus) ----------
(9,  'b * 2',             'a > 5',   'b / 2'),   -- if a>5 then b*2, else b/2
(10, 'a + 1',             'b < 10',  'a - 1'),   -- if b<10 then a+1, else a-1
(11, '1',                 'a == c',  '0'),       -- if a equals c then 1, else 0

-- ---------- Extra formulas beyond the assignment examples ----------
-- A particularly heavy expression: three functions and a power in one expression - a stress test for the methods
(12, 'sqrt(abs(a - d)) + log(c^2)', NULL, NULL),
-- A complex condition: the condition compares two expressions, and each branch is a full formula in itself
(13, '(a + b + c + d) / 4', 'a + b > c + d', 'sqrt(abs(a - d)) + log(c^2)');

-- ------------------------------------------------------------
-- Verification: display all the inserted formulas
-- ------------------------------------------------------------
SELECT targil_id, targil, tnai, targil_false
FROM t_targil
ORDER BY targil_id;
GO
