-- ============================================================
-- 04_stored_procedure.sql
-- Method 3: dynamic formula evaluation inside SQL Server itself,
-- using a stored procedure with dynamic SQL (sp_executesql).
--
-- Idea:
-- The data already lives in the database - so instead of shipping a million rows
-- to an external program, we bring the computation to the data. The procedure
-- builds a query as text ("SELECT SUM(a + b) FROM t_data") and runs it with
-- sp_executesql. The engine computes the formula over the whole million in one
-- set-based operation.
--
-- Run: sqlcmd -S "(localdb)\MSSQLLocalDB" -d dynamic_calc -i 04_stored_procedure.sql
-- ============================================================

USE dynamic_calc;
GO

-- ------------------------------------------------------------
-- Translation function: from the table's "formula language" to T-SQL syntax.
-- Most functions are identical (SQRT, LOG, ABS exist in T-SQL under the same name),
-- only two differences:
--   1. Power: T-SQL has no ^ operator (it is XOR!). Convert x^y to POWER(x,y)
--   2. Comparison: == becomes =
-- ------------------------------------------------------------
CREATE OR ALTER FUNCTION dbo.fn_translate_formula (@formula VARCHAR(400))
RETURNS VARCHAR(800)
AS
BEGIN
    DECLARE @result VARCHAR(800) = REPLACE(@formula, '==', '=');

    -- Convert every x^y to POWER(x,y): locate the ^ sign, collect the operand
    -- to its left and the one to its right (letter or number), and replace.
    WHILE CHARINDEX('^', @result) > 0
    BEGIN
        DECLARE @pos INT = CHARINDEX('^', @result);

        -- Collect the left operand: walk backwards while there is a letter/digit/dot
        DECLARE @leftStart INT = @pos - 1;
        WHILE @leftStart > 1 AND SUBSTRING(@result, @leftStart - 1, 1) LIKE '[a-z0-9.]'
            SET @leftStart = @leftStart - 1;

        -- Collect the right operand: walk forward while there is a letter/digit/dot
        DECLARE @rightEnd INT = @pos + 1;
        WHILE @rightEnd < LEN(@result) AND SUBSTRING(@result, @rightEnd + 1, 1) LIKE '[a-z0-9.]'
            SET @rightEnd = @rightEnd + 1;

        DECLARE @leftOp  VARCHAR(50) = SUBSTRING(@result, @leftStart, @pos - @leftStart);
        DECLARE @rightOp VARCHAR(50) = SUBSTRING(@result, @pos + 1, @rightEnd - @pos);

        SET @result = STUFF(@result, @leftStart, @rightEnd - @leftStart + 1,
                            'POWER(' + @leftOp + ',' + @rightOp + ')');
    END

    RETURN @result;
END
GO

-- ------------------------------------------------------------
-- SQL Injection protection layer:
-- dynamic SQL runs whatever string is built - so before building, we verify
-- the formula consists only of the allowed building blocks.
-- Method: remove the allowed function names, then check that no character
-- outside the list remains (variables a-d, digits, operators, parentheses).
-- Any other character - including a quote, a semicolon, or command letters - is rejected.
-- ------------------------------------------------------------
CREATE OR ALTER FUNCTION dbo.fn_is_safe_formula (@formula VARCHAR(400))
RETURNS BIT
AS
BEGIN
    IF @formula IS NULL RETURN 1;   -- no condition = nothing to check

    DECLARE @check VARCHAR(800) = LOWER(@formula);

    -- Remove the allowed function names (closed allow-list)
    SET @check = REPLACE(@check, 'sqrt', '');
    SET @check = REPLACE(@check, 'log',  '');
    SET @check = REPLACE(@check, 'abs',  '');

    -- After removal only these are allowed: a-d, digits, operators, parentheses, comparisons
    IF @check LIKE '%[^abcd0-9+*/^()=<>!. -]%'
        RETURN 0;   -- a forbidden character was found

    RETURN 1;
END
GO

-- ------------------------------------------------------------
-- Main procedure: iterates over all formulas, computes each over all
-- million rows, and saves run time to t_log and a sample to t_results.
-- ------------------------------------------------------------
CREATE OR ALTER PROCEDURE dbo.sp_calc_dynamic
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @METHOD      VARCHAR(50) = 'SQL-Dynamic';
    DECLARE @SAMPLE_SIZE INT         = 1000;   -- same sample as the other methods

    -- The protection layer: validate all formulas before building a single dynamic SQL.
    -- A formula with forbidden characters = the whole run is cancelled with a clear error.
    IF EXISTS (
        SELECT 1 FROM t_targil
        WHERE dbo.fn_is_safe_formula(targil)       = 0
           OR dbo.fn_is_safe_formula(tnai)         = 0
           OR dbo.fn_is_safe_formula(targil_false) = 0
    )
        THROW 50001, N'נמצאה נוסחה המכילה תווים אסורים - הריצה בוטלה (הגנה מפני SQL Injection)', 1;

    -- Clear old results of this method (allows re-runs)
    DELETE FROM t_results WHERE method = @METHOD;
    DELETE FROM t_log     WHERE method = @METHOD;
    -- Reseed the identity counters to the current max - prevents id inflation on re-runs
    -- (the value-less form is safe: it never drops below the existing max, so no collisions)
    DBCC CHECKIDENT('t_results', RESEED);
    DBCC CHECKIDENT('t_log',     RESEED);

    DECLARE @targil_id INT, @targil VARCHAR(400), @tnai VARCHAR(400), @targil_false VARCHAR(400);

    -- Loop over all formulas in the table
    DECLARE formula_cursor CURSOR FOR
        SELECT targil_id, targil, tnai, targil_false FROM t_targil ORDER BY targil_id;
    OPEN formula_cursor;
    FETCH NEXT FROM formula_cursor INTO @targil_id, @targil, @tnai, @targil_false;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        -- --- Build the computation expression (translation done once per formula) ---
        DECLARE @expr NVARCHAR(1000);
        IF @tnai IS NULL
            SET @expr = dbo.fn_translate_formula(@targil);
        ELSE
            -- Conditional formula: T-SQL's IIF = "if condition then X else Y"
            SET @expr = 'IIF(' + dbo.fn_translate_formula(@tnai) + ', '
                               + dbo.fn_translate_formula(@targil) + ', '
                               + dbo.fn_translate_formula(@targil_false) + ')';

        -- --- Timing: computing the formula over all million rows ---
        -- SUM forces the engine to compute the expression on every single row
        -- (without aggregation the engine would be "lazy" and compute only what is shown).
        -- 3 repeats, keep the fastest (neutralizes background noise).
        DECLARE @sql   NVARCHAR(2000) = N'SELECT @out = SUM(' + @expr + N') FROM t_data';
        DECLARE @dummy FLOAT;
        DECLARE @seconds FLOAT = 1e9;
        DECLARE @rep INT = 1;

        WHILE @rep <= 3
        BEGIN
            DECLARE @start DATETIME2 = SYSDATETIME();
            EXEC sp_executesql @sql, N'@out FLOAT OUTPUT', @out = @dummy OUTPUT;
            DECLARE @elapsed FLOAT =
                DATEDIFF_BIG(MICROSECOND, @start, SYSDATETIME()) / 1000000.0;
            IF @elapsed < @seconds SET @seconds = @elapsed;
            SET @rep = @rep + 1;
        END
        -- ------------------------------------------------------

        INSERT INTO t_log (targil_id, method, run_time)
        VALUES (@targil_id, @METHOD, @seconds);

        -- Save the results sample: the first thousand rows, like the other methods
        DECLARE @sqlSample NVARCHAR(2000) = N'
            INSERT INTO t_results (data_id, targil_id, method, result)
            SELECT TOP (' + CAST(@SAMPLE_SIZE AS NVARCHAR(10)) + N')
                   data_id, @tid, @method, ' + @expr + N'
            FROM t_data ORDER BY data_id';
        EXEC sp_executesql @sqlSample,
                           N'@tid INT, @method VARCHAR(50)',
                           @tid = @targil_id, @method = @METHOD;

        PRINT N'נוסחה ' + CAST(@targil_id AS VARCHAR(5)) + N': ' + @expr
            + N'  ->  ' + CAST(@seconds AS VARCHAR(20)) + N' שניות';

        FETCH NEXT FROM formula_cursor INTO @targil_id, @targil, @tnai, @targil_false;
    END

    CLOSE formula_cursor;
    DEALLOCATE formula_cursor;
END
GO

-- ------------------------------------------------------------
-- Run the procedure and display the timing summary
-- ------------------------------------------------------------
EXEC dbo.sp_calc_dynamic;
GO

SELECT l.targil_id,
       t.targil,
       l.run_time AS seconds
FROM t_log AS l
JOIN t_targil AS t ON t.targil_id = l.targil_id
WHERE l.method = 'SQL-Dynamic'
ORDER BY l.targil_id;
GO
