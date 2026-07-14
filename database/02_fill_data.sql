-- ============================================================
-- 02_fill_data.sql
-- Fill the t_data table with a million random rows - inside the database itself.
--
-- Why this way? The data is synthetic, so there is no reason to generate it
-- externally and ship it in. Generating inside the database = zero data transfer.
-- (A Python alternative using BULK INSERT is in the file 02_fill_data.py)
--
-- Run: sqlcmd -S "(localdb)\MSSQLLocalDB" -d dynamic_calc -i 02_fill_data.sql
-- ============================================================

USE dynamic_calc;
GO

SET NOCOUNT ON;

-- Cleanup before a re-run (first the tables that reference t_data via a foreign key)
DELETE FROM t_results;
DELETE FROM t_data;

DECLARE @start DATETIME2 = SYSDATETIME();

-- ------------------------------------------------------------
-- Step A: a "row generator" - cross-joining system tables produces millions
-- of rows, and ROW_NUMBER numbers them 1,2,3... we take a million.
-- ------------------------------------------------------------
WITH numbers AS (
    SELECT TOP (1000000)
           ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS n
    FROM sys.all_columns AS c1
    CROSS JOIN sys.all_columns AS c2
)
-- ------------------------------------------------------------
-- Step B: for each row draw 4 values in the range 0.1 to 100.
-- The range is positive on purpose - so log and sqrt in the formulas are always valid.
-- ABS(CHECKSUM(NEWID())) = a random number, different for each row
-- (plain RAND() is unsuitable - it returns the same value for all rows in a query).
-- ------------------------------------------------------------
INSERT INTO t_data (data_id, a, b, c, d)
SELECT
    n,
    ROUND(0.1 + (ABS(CHECKSUM(NEWID())) % 99900) / 1000.0, 2) AS a,
    ROUND(0.1 + (ABS(CHECKSUM(NEWID())) % 99900) / 1000.0, 2) AS b,
    ROUND(0.1 + (ABS(CHECKSUM(NEWID())) % 99900) / 1000.0, 2) AS c,
    ROUND(0.1 + (ABS(CHECKSUM(NEWID())) % 99900) / 1000.0, 2) AS d
FROM numbers;

PRINT N'זמן מילוי (שניות): ' + CAST(DATEDIFF(MILLISECOND, @start, SYSDATETIME()) / 1000.0 AS VARCHAR(20));

-- ------------------------------------------------------------
-- Verification: count rows, check ranges, and show samples
-- ------------------------------------------------------------
SELECT COUNT(*) AS total_rows FROM t_data;

SELECT MIN(a) AS min_a, MAX(a) AS max_a,
       MIN(d) AS min_d, MAX(d) AS max_d
FROM t_data;

SELECT TOP (5) * FROM t_data ORDER BY data_id;
GO
