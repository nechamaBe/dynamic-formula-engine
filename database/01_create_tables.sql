-- ============================================================
-- 01_create_tables.sql
-- Create the database and the four tables of the dynamic calculation engine.
-- Table structure follows the assignment document (page 5).
-- Run: sqlcmd -S "(localdb)\MSSQLLocalDB" -i 01_create_tables.sql
-- ============================================================

-- Create the database (only if it does not exist)
IF DB_ID(N'dynamic_calc') IS NULL
    CREATE DATABASE dynamic_calc;
GO

USE dynamic_calc;
GO

-- Cleanup: drop old tables if they exist (reverse order because of foreign keys)
DROP TABLE IF EXISTS t_log;
DROP TABLE IF EXISTS t_results;
DROP TABLE IF EXISTS t_targil;
DROP TABLE IF EXISTS t_data;
GO

-- ------------------------------------------------------------
-- 1. Data table: a million rows of random numeric values
-- ------------------------------------------------------------
CREATE TABLE t_data (
    data_id INT          NOT NULL PRIMARY KEY,  -- unique id per row
    a       FLOAT        NOT NULL,              -- numeric field 1
    b       FLOAT        NOT NULL,              -- numeric field 2
    c       FLOAT        NOT NULL,              -- numeric field 3
    d       FLOAT        NOT NULL               -- numeric field 4
);
GO

-- ------------------------------------------------------------
-- 2. Formulas table: each formula stored as text - the heart of the dynamic engine
-- ------------------------------------------------------------
CREATE TABLE t_targil (
    targil_id    INT          NOT NULL PRIMARY KEY,  -- unique id per formula
    targil       VARCHAR(200) NOT NULL,              -- the formula itself, e.g. (a+b)*8
    tnai         VARCHAR(200) NULL,                  -- condition to evaluate, e.g. a > 5
    targil_false VARCHAR(200) NULL                   -- the formula when the condition is false
);
GO

-- ------------------------------------------------------------
-- 3. Results table: a computation result per row + formula + method
-- ------------------------------------------------------------
CREATE TABLE t_results (
    results_id INT          NOT NULL IDENTITY(1,1) PRIMARY KEY, -- auto-incrementing id
    data_id    INT          NOT NULL REFERENCES t_data(data_id),     -- link to the data row
    targil_id  INT          NOT NULL REFERENCES t_targil(targil_id), -- link to the formula applied
    method     VARCHAR(50)  NOT NULL,                                -- the method used for the computation
    result     FLOAT        NULL                                     -- the computation result
);
GO

-- ------------------------------------------------------------
-- 4. Log table: the run time of each formula per method over all the data
-- ------------------------------------------------------------
CREATE TABLE t_log (
    log_id    INT          NOT NULL IDENTITY(1,1) PRIMARY KEY,  -- auto-incrementing id
    targil_id INT          NOT NULL REFERENCES t_targil(targil_id), -- link to the formula applied
    method    VARCHAR(50)  NOT NULL,                                -- the method used for the computation
    run_time  FLOAT        NULL                                     -- computation duration in seconds
);
GO

PRINT N'כל הטבלאות נוצרו בהצלחה';
GO
