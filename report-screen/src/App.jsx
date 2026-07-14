// ============================================================
// Report screen: performance comparison between the dynamic-formula methods
//
// The data comes from timings.json - an export of the t_log table from the DB
// (produced by compare/export_log.py after running the methods).
// ============================================================

import { useEffect, useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import timings from "./timings.json";
import "./App.css";

// The methods - fixed order and color (the color belongs to the method, not to its rank)
const METHODS = [
  { key: "Python-NumPy",    label: "Python — NumPy וקטורי",      light: "#2a78d6", dark: "#3987e5" },
  { key: "Python-Numba",    label: "Python — Numba (JIT)",        light: "#008300", dark: "#008300" },
  { key: "CSharp-Compiled", label: "C# — Expression Trees",       light: "#1baf7a", dark: "#199e70" },
  { key: "SQL-Dynamic",     label: "SQL — פרוצדורה דינמית",       light: "#eda100", dark: "#c98500" },
];

// Listen to the system's dark/light mode so the chart colors match the background
function useDarkMode() {
  const [dark, setDark] = useState(
    () => window.matchMedia("(prefers-color-scheme: dark)").matches
  );
  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = (e) => setDark(e.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);
  return dark;
}

// Formula display: a conditional formula is shown as if(condition, if-true, if-false)
function formulaText(row) {
  return row.tnai
    ? `if(${row.tnai}, ${row.targil}, ${row.targil_false})`
    : row.targil;
}

export default function App() {
  const dark = useDarkMode();
  // Display mode: absolute time in seconds, or relative (how many times slower than the fastest)
  const [relative, setRelative] = useState(false);
  // Methods hidden in the chart - lets you e.g. hide the slow SQL
  // to conveniently compare the fast ones (the tiles and table are unaffected)
  const [hidden, setHidden] = useState(() => new Set());

  const toggleMethod = (key) => {
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else if (next.size < METHODS.length - 1) next.add(key); // at least one method must remain
      return next;
    });
  };

  const visibleMethods = METHODS.filter((m) => !hidden.has(m.key));

  // ---- Transform the data into the shapes the screen needs ----
  const { chartData, totals, formulas } = useMemo(() => {
    // one row per formula, one column per method: { name, "Python-NumPy": 0.005, ... }
    const byFormula = new Map();
    for (const row of timings) {
      const name = formulaText(row);
      if (!byFormula.has(name)) byFormula.set(name, { name, targil_id: row.targil_id });
      byFormula.get(name)[row.method] = row.run_time;
    }
    const rows = [...byFormula.values()].sort((x, y) => x.targil_id - y.targil_id);

    // total time per method (for the summary tiles)
    const sums = {};
    for (const m of METHODS)
      sums[m.key] = rows.reduce((acc, r) => acc + (r[m.key] ?? 0), 0);

    return { chartData: rows, totals: sums, formulas: rows };
  }, []);

  const fastestTotal = Math.min(...Object.values(totals));
  const winnerKey = METHODS.find((m) => totals[m.key] === fastestTotal)?.key;

  // In relative mode: each value is divided by the fastest time of that formula.
  // "the fastest" is measured only among the visible methods - so hiding SQL
  // gives a clean relative comparison between the fast ones.
  const displayData = useMemo(() => {
    if (!relative) return chartData;
    return chartData.map((row) => {
      const best = Math.min(...visibleMethods.map((m) => row[m.key] ?? Infinity));
      const out = { ...row };
      for (const m of visibleMethods) out[m.key] = row[m.key] / best;
      return out;
    });
  }, [relative, chartData, visibleMethods]);

  const ink = dark ? "#c3c2b7" : "#52514e";
  const grid = dark ? "#2c2c2a" : "#e1e0d9";

  return (
    <div className="screen" dir="rtl">
      <header>
        <h1>מנגנון חישוב דינמי — דוח השוואת ביצועים</h1>
        <p className="subtitle">
          {formulas.length} נוסחאות × 1,000,000 רשומות × {METHODS.length} שיטות חישוב ·
          הזמנים נמדדו על החישוב בלבד (ללא טעינת נתונים), כל נוסחה 3 פעמים
          ונשמר הזמן המהיר ביותר · המקור: טבלת t_log
        </p>
      </header>

      {/* ---- Summary tiles: total time per method ---- */}
      <section className="tiles">
        {METHODS.map((m) => {
          const isWinner = m.key === winnerKey;
          return (
            <div className={`tile ${isWinner ? "winner" : ""}`} key={m.key}>
              <div className="tile-head">
                <span className="dot" style={{ background: dark ? m.dark : m.light }} />
                {m.label}
              </div>
              <div className="tile-value">
                {totals[m.key].toFixed(3)}
                <span className="unit">שניות</span>
              </div>
              <div className="tile-note">
                {isWinner
                  ? "המהיר ביותר 🥇"
                  : `פי ${(totals[m.key] / fastestTotal).toFixed(1)} מהמנצח`}
              </div>
            </div>
          );
        })}
      </section>

      {/* ---- Main chart ---- */}
      <section className="card">
        <div className="card-header">
          <h2>זמן חישוב לפי נוסחה</h2>
          <div className="controls">
            {/* Method filter: a click hides/shows a method in the chart */}
            <div className="method-filter" role="group" aria-label="הצגת שיטות">
              {METHODS.map((m) => (
                <button
                  key={m.key}
                  className={`chip ${hidden.has(m.key) ? "off" : ""}`}
                  onClick={() => toggleMethod(m.key)}
                  title={hidden.has(m.key) ? "הצג בגרף" : "הסתר מהגרף"}
                >
                  <span className="dot" style={{ background: dark ? m.dark : m.light }} />
                  {m.label}
                </button>
              ))}
            </div>
            <div className="toggle" role="group" aria-label="מצב תצוגה">
              <button className={relative ? "" : "on"} onClick={() => setRelative(false)}>
                שניות
              </button>
              <button className={relative ? "on" : ""} onClick={() => setRelative(true)}>
                יחסי למהיר ביותר
              </button>
            </div>
          </div>
        </div>

        <ResponsiveContainer width="100%" height={420}>
          <BarChart data={displayData} margin={{ top: 8, right: 8, left: 8, bottom: 8 }} barGap={2}>
            <CartesianGrid stroke={grid} vertical={false} />
            <XAxis
              dataKey="name"
              angle={-30}
              textAnchor="end"
              height={95}
              interval={0}
              tick={{ fill: ink, fontSize: 11, fontFamily: "monospace" }}
              stroke={grid}
              tickFormatter={(v) => (v.length > 17 ? v.slice(0, 16) + "…" : v)}
            />
            <YAxis
              tick={{ fill: ink, fontSize: 12 }}
              stroke={grid}
              label={{
                value: relative ? "פי כמה מהמהיר ביותר" : "שניות",
                angle: -90, position: "insideLeft", fill: ink, fontSize: 12,
              }}
            />
            <Tooltip
              formatter={(v, key) => [
                relative ? `פי ${v.toFixed(1)}` : `${v.toFixed(4)} שניות`,
                METHODS.find((m) => m.key === key)?.label ?? key,
              ]}
              contentStyle={{
                background: dark ? "#1a1a19" : "#fcfcfb",
                border: `1px solid ${grid}`, borderRadius: 8, direction: "rtl",
              }}
              labelStyle={{ color: ink, fontFamily: "monospace" }}
              cursor={{ fill: dark ? "rgba(255,255,255,0.05)" : "rgba(11,11,11,0.04)" }}
            />
            <Legend
              formatter={(key) => METHODS.find((m) => m.key === key)?.label ?? key}
              wrapperStyle={{ color: ink }}
            />
            {visibleMethods.map((m) => (
              <Bar
                key={m.key}
                dataKey={m.key}
                fill={dark ? m.dark : m.light}
                radius={[4, 4, 0, 0]}
                maxBarSize={26}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>

        <p className="hint">
          טיפ: לחצו על שיטה כדי להסתיר אותה מהגרף. למשל, הסתרת SQL
          (האיטית בהרבה) חושפת את הקרב המעניין בין שלוש המהירות —
          ובשילוב מצב "יחסי" רואים בדיוק פי כמה Numba מהירה בכל נוסחה.
        </p>
      </section>

      {/* ---- Full data table (accessibility + precision) ---- */}
      <section className="card">
        <h2>הנתונים המלאים (שניות)</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th className="formula-col">נוסחה</th>
                {METHODS.map((m) => <th key={m.key}>{m.label}</th>)}
              </tr>
            </thead>
            <tbody>
              {formulas.map((row) => {
                const best = Math.min(...METHODS.map((m) => row[m.key] ?? Infinity));
                return (
                  <tr key={row.targil_id}>
                    <td>{row.targil_id}</td>
                    <td className="formula-col"><code>{row.name}</code></td>
                    {METHODS.map((m) => (
                      <td key={m.key} className={row[m.key] === best ? "best" : ""}>
                        {row[m.key]?.toFixed(4)}
                      </td>
                    ))}
                  </tr>
                );
              })}
              <tr className="total-row">
                <td></td>
                <td className="formula-col">סה"כ</td>
                {METHODS.map((m) => (
                  <td key={m.key} className={totals[m.key] === fastestTotal ? "best" : ""}>
                    {totals[m.key].toFixed(3)}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
        <p className="hint">הערך המודגש בכל שורה = השיטה המהירה ביותר לאותה נוסחה.</p>
      </section>

      <footer>
        מבדק פיתוח רמה ג · משרד החינוך — מנהל טכנולוגיות דיגיטליות ומידע ·
        הנתונים: SQL Server LocalDB, טבלת t_log
      </footer>
    </div>
  );
}
