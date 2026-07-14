// ============================================================
// Database.cs - Data Access layer.
//
// All database access is concentrated here: connecting, loading data and
// formulas, saving results and timings. The logic (FormulaCompiler) and the
// runner (Program) never touch SqlClient directly - so switching database, or
// mocking it for a test, touches only this file.
// ============================================================

using System.Data;
using Microsoft.Data.SqlClient;

/// <summary>A single formula row from t_targil.</summary>
public record Formula(int Id, string Targil, string? Tnai, string? TargilFalse)
{
    /// <summary>Human-readable form for printing: "a + b" or "if(cond, then, else)".</summary>
    public string Display => Tnai == null ? Targil : $"if({Tnai}, {Targil}, {TargilFalse})";
}

/// <summary>A handle to the dynamic_calc database (data access only).</summary>
public sealed class Database : IDisposable
{
    private const string ConnectionString =
        @"Server=(localdb)\MSSQLLocalDB;Database=dynamic_calc;Integrated Security=true;TrustServerCertificate=true";

    private readonly SqlConnection _conn;

    public Database()
    {
        _conn = new SqlConnection(ConnectionString);
        _conn.Open();
    }

    /// <summary>Load all rows from t_data into parallel arrays.</summary>
    public (int[] DataId, double[] A, double[] B, double[] C, double[] D) LoadData()
    {
        var dataIds = new List<int>(1_000_000);
        var a = new List<double>(1_000_000);
        var b = new List<double>(1_000_000);
        var c = new List<double>(1_000_000);
        var d = new List<double>(1_000_000);

        using var cmd = new SqlCommand("SELECT data_id, a, b, c, d FROM t_data ORDER BY data_id", _conn);
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
        {
            dataIds.Add(reader.GetInt32(0));
            a.Add(reader.GetDouble(1));
            b.Add(reader.GetDouble(2));
            c.Add(reader.GetDouble(3));
            d.Add(reader.GetDouble(4));
        }
        return (dataIds.ToArray(), a.ToArray(), b.ToArray(), c.ToArray(), d.ToArray());
    }

    /// <summary>Load all formulas from t_targil.</summary>
    public List<Formula> LoadFormulas()
    {
        var formulas = new List<Formula>();
        using var cmd = new SqlCommand(
            "SELECT targil_id, targil, tnai, targil_false FROM t_targil ORDER BY targil_id", _conn);
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
            formulas.Add(new Formula(
                reader.GetInt32(0), reader.GetString(1),
                reader.IsDBNull(2) ? null : reader.GetString(2),
                reader.IsDBNull(3) ? null : reader.GetString(3)));
        return formulas;
    }

    /// <summary>Delete previous results of this method and reseed the identity counters.</summary>
    public void ClearMethod(string method)
    {
        using var cmd = new SqlCommand(
            "DELETE FROM t_results WHERE method = @m; DELETE FROM t_log WHERE method = @m; " +
            // Reseed to the current max - prevents id inflation on re-runs
            "DBCC CHECKIDENT('t_results', RESEED); DBCC CHECKIDENT('t_log', RESEED);", _conn);
        cmd.Parameters.AddWithValue("@m", method);
        cmd.ExecuteNonQuery();
    }

    /// <summary>Insert one timing row into t_log.</summary>
    public void SaveTiming(int targilId, string method, double seconds)
    {
        using var cmd = new SqlCommand(
            "INSERT INTO t_log (targil_id, method, run_time) VALUES (@t, @m, @r)", _conn);
        cmd.Parameters.AddWithValue("@t", targilId);
        cmd.Parameters.AddWithValue("@m", method);
        cmd.Parameters.AddWithValue("@r", seconds);
        cmd.ExecuteNonQuery();
    }

    /// <summary>Bulk-copy the results sample table into t_results (C#'s fast path, no intermediate file).</summary>
    public void SaveResults(DataTable resultsTable)
    {
        using var bulk = new SqlBulkCopy(_conn) { DestinationTableName = "t_results" };
        bulk.ColumnMappings.Add("data_id", "data_id");
        bulk.ColumnMappings.Add("targil_id", "targil_id");
        bulk.ColumnMappings.Add("method", "method");
        bulk.ColumnMappings.Add("result", "result");
        bulk.WriteToServer(resultsTable);
    }

    public void Dispose() => _conn.Dispose();
}
