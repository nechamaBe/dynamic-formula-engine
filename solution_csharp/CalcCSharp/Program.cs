// ============================================================
// Method 2 runner: dynamic formula evaluation in C# with compiled Expression Trees.
//
// Thin orchestration layer. It wires the three layers together:
//   - Data   (Database.cs)        - loads data/formulas, saves results/timings
//   - Logic  (FormulaCompiler.cs) - parses + compiles the formula, unaware of the DB
//   - Runner (this file)          - measures, prints, and passes data between layers
//
// Program flow is identical to the Python methods, for a fair comparison:
// 1. Load the million rows into arrays (excluded from timing)
// 2. Per formula: compile once, then compute over the million with a best-of-3 stopwatch
// 3. Save the time to t_log and a sample of results to t_results
// ============================================================

using System.Data;
using System.Diagnostics;

const string METHOD_NAME = "CSharp-Compiled";
const int SAMPLE_SIZE = 1000;   // size of the results sample for verification
const int REPEATS = 3;          // each formula is measured 3 times and the fastest is kept

Console.OutputEncoding = System.Text.Encoding.UTF8;

// ---- Data layer: load the data and formulas ----
Console.WriteLine("טוען מיליון רשומות מהמסד לזיכרון...");
using var db = new Database();

var loadWatch = Stopwatch.StartNew();
var (dataId, a, b, c, d) = db.LoadData();
int rows = dataId.Length;
Console.WriteLine($"   נטענו {rows:N0} רשומות תוך {loadWatch.Elapsed.TotalSeconds:F1} שניות");
Console.WriteLine("   (זמן הטעינה אינו חלק ממדידת החישוב)\n");

db.ClearMethod(METHOD_NAME);
var formulas = db.LoadFormulas();

// The results sample table, sent later via bulk copy
var resultsTable = new DataTable();
resultsTable.Columns.Add("data_id", typeof(int));
resultsTable.Columns.Add("targil_id", typeof(int));
resultsTable.Columns.Add("method", typeof(string));
resultsTable.Columns.Add("result", typeof(double));

var logRows = new List<(int TargilId, double Seconds)>();

Console.WriteLine($"{"נוסחה",-40} {"זמן (שניות)",12}");
Console.WriteLine(new string('-', 55));

foreach (var f in formulas)
{
    // ---- Logic layer: parse + compile once (DB-unaware) ----
    var func = FormulaCompiler.Compile(f.Targil, f.Tnai, f.TargilFalse);

    var results = new double[rows];

    // ---- Runner: measure the computation over all million rows, best-of-3 ----
    double seconds = double.MaxValue;
    for (int rep = 0; rep < REPEATS; rep++)
    {
        var watch = Stopwatch.StartNew();
        for (int i = 0; i < rows; i++)
            results[i] = func(a[i], b[i], c[i], d[i]);
        watch.Stop();
        seconds = Math.Min(seconds, watch.Elapsed.TotalSeconds);
    }

    Console.WriteLine($"{f.Display,-40} {seconds,12:F4}");

    logRows.Add((f.Id, seconds));
    for (int i = 0; i < SAMPLE_SIZE; i++)   // same sample as in Python: the first 1000 rows
        resultsTable.Rows.Add(dataId[i], f.Id, METHOD_NAME, results[i]);
}

// ---- Data layer: persist the timings and results ----
Console.WriteLine("\nשומר תוצאות וזמנים במסד...");
foreach (var (targilId, seconds) in logRows)
    db.SaveTiming(targilId, METHOD_NAME, seconds);
db.SaveResults(resultsTable);

Console.WriteLine($"נשמרו {resultsTable.Rows.Count:N0} תוצאות מדגם ו-{logRows.Count} רשומות לוג");
Console.WriteLine($"\nסהכ זמן חישוב על כל {formulas.Count} הנוסחאות: {logRows.Sum(l => l.Seconds):F3} שניות");
