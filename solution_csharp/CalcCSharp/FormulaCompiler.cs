// ============================================================
// FormulaCompiler.cs - Logic layer.
//
// The translator: turns a formula string into a compiled function.
// Pure computation - knows nothing about the database.
//
// Step A: the string is read character by character, identifying numbers, variables, operators
// Step B: an expression tree is built by arithmetic precedence, e.g. "(a+b)*8":
//         (*)
//        /   \
//      (+)    8
//     /   \
//    a     b
// Step C: Compile() turns the tree into a machine-code function
// ============================================================

using System.Linq.Expressions;

static class FormulaCompiler
{
    // The four parameters of every formula - parallel to columns a,b,c,d in the table
    private static readonly ParameterExpression ParamA = Expression.Parameter(typeof(double), "a");
    private static readonly ParameterExpression ParamB = Expression.Parameter(typeof(double), "b");
    private static readonly ParameterExpression ParamC = Expression.Parameter(typeof(double), "c");
    private static readonly ParameterExpression ParamD = Expression.Parameter(typeof(double), "d");

    /// <summary>Compile a formula (with or without a condition) into a func(a,b,c,d)</summary>
    public static Func<double, double, double, double, double> Compile(
        string targil, string? tnai, string? targilFalse)
    {
        Expression body;
        if (tnai == null)
        {
            body = new Parser(isCondition: false, text: targil).ParseFull();
        }
        else
        {
            // Conditional formula: the tree is "if condition then formula, else the fallback formula"
            var condition = new Parser(isCondition: true, text: tnai).ParseFull();
            var whenTrue = new Parser(isCondition: false, text: targil).ParseFull();
            var whenFalse = new Parser(isCondition: false, text: targilFalse!).ParseFull();
            body = Expression.Condition(condition, whenTrue, whenFalse);
        }

        var lambda = Expression.Lambda<Func<double, double, double, double, double>>(
            body, ParamA, ParamB, ParamC, ParamD);
        return lambda.Compile();   // <-- the moment the formula becomes machine code
    }

    // --------------------------------------------------------
    // The parser: reads the string left to right and builds a tree by precedence:
    //   comparisons (< > == !=) -> add/subtract -> multiply/divide -> power (^)
    //   -> unary minus -> numbers, variables, functions, parentheses
    // --------------------------------------------------------
    private sealed class Parser(bool isCondition, string text)
    {
        private readonly string _text = text.Replace(" ", ""); // spaces do not matter
        private int _pos;

        public Expression ParseFull()
        {
            var expr = isCondition ? ParseComparison() : ParseAdditive();
            if (_pos < _text.Length)
                throw new FormatException($"תו לא צפוי '{_text[_pos]}' בנוסחה: {_text}");
            return expr;
        }

        // Comparison (conditions only): expression, comparison operator, expression
        private Expression ParseComparison()
        {
            var left = ParseAdditive();
            if (Match("==")) return Expression.Equal(left, ParseAdditive());
            if (Match("!=")) return Expression.NotEqual(left, ParseAdditive());
            if (Match(">=")) return Expression.GreaterThanOrEqual(left, ParseAdditive());
            if (Match("<=")) return Expression.LessThanOrEqual(left, ParseAdditive());
            if (Match(">"))  return Expression.GreaterThan(left, ParseAdditive());
            if (Match("<"))  return Expression.LessThan(left, ParseAdditive());
            throw new FormatException($"תנאי ללא אופרטור השוואה: {_text}");
        }

        // Addition and subtraction (lowest precedence)
        private Expression ParseAdditive()
        {
            var expr = ParseTerm();
            while (true)
            {
                if (Match("+")) expr = Expression.Add(expr, ParseTerm());
                else if (Match("-")) expr = Expression.Subtract(expr, ParseTerm());
                else return expr;
            }
        }

        // Multiplication and division
        private Expression ParseTerm()
        {
            var expr = ParseFactor();
            while (true)
            {
                if (Match("*")) expr = Expression.Multiply(expr, ParseFactor());
                else if (Match("/")) expr = Expression.Divide(expr, ParseFactor());
                else return expr;
            }
        }

        // Power: c^2 becomes Math.Pow(c, 2)
        private Expression ParseFactor()
        {
            var baseExpr = ParseUnary();
            if (Match("^"))
                return Expression.Call(typeof(Math).GetMethod("Pow")!, baseExpr, ParseFactor());
            return baseExpr;
        }

        // Unary minus: allows formulas like "-a + b"
        private Expression ParseUnary()
        {
            if (Match("-")) return Expression.Negate(ParseUnary());
            return ParsePrimary();
        }

        // The building blocks: a number, a variable (a/b/c/d), a function, or parentheses
        private Expression ParsePrimary()
        {
            // Parentheses - parse what is inside from the start
            if (Match("("))
            {
                var inner = ParseAdditive();
                Expect(")");
                return inner;
            }

            // A number (including a decimal point)
            if (_pos < _text.Length && (char.IsDigit(_text[_pos]) || _text[_pos] == '.'))
            {
                int start = _pos;
                while (_pos < _text.Length && (char.IsDigit(_text[_pos]) || _text[_pos] == '.'))
                    _pos++;
                return Expression.Constant(double.Parse(_text[start.._pos]));
            }

            // A name: either a variable (a,b,c,d) or a function (sqrt, log, abs)
            if (_pos < _text.Length && char.IsLetter(_text[_pos]))
            {
                int start = _pos;
                while (_pos < _text.Length && char.IsLetter(_text[_pos]))
                    _pos++;
                string name = _text[start.._pos];

                if (Match("("))   // parentheses after the name? this is a function call
                {
                    var arg = ParseAdditive();
                    Expect(")");
                    return name switch
                    {
                        "sqrt" => Expression.Call(typeof(Math).GetMethod("Sqrt")!, arg),
                        "log"  => Expression.Call(typeof(Math).GetMethod("Log", [typeof(double)])!, arg),
                        "abs"  => Expression.Call(typeof(Math).GetMethod("Abs", [typeof(double)])!, arg),
                        _ => throw new FormatException($"פונקציה לא מוכרת: {name}")
                    };
                }

                return name switch   // variable - replaced by the matching parameter
                {
                    "a" => ParamA, "b" => ParamB, "c" => ParamC, "d" => ParamD,
                    _ => throw new FormatException($"משתנה לא מוכר: {name}")
                };
            }

            throw new FormatException($"ביטוי לא תקין בנוסחה: {_text}");
        }

        // Helper: if the text at the current position starts with token, advance and return true
        private bool Match(string token)
        {
            if (_text.AsSpan(_pos).StartsWith(token))
            {
                // Careful: do not swallow '>' when it is actually '>=' and so on
                if (token is ">" or "<" && _pos + 1 < _text.Length && _text[_pos + 1] == '=')
                    return false;
                _pos += token.Length;
                return true;
            }
            return false;
        }

        private void Expect(string token)
        {
            if (!Match(token))
                throw new FormatException($"ציפיתי ל-'{token}' בנוסחה: {_text}");
        }
    }
}
