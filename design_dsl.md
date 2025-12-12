# DSL Design Document  
A Minimal & Deterministic Trading Rule Language

This document defines the trading DSL used in the NL → JSON → DSL → AST → Backtest pipeline.

---

# 1. 🎯 Goals of the DSL

The DSL must be:

- Simple enough to parse deterministically  
- Human-readable  
- Compatible with rule-based NL parsing  
- Strictly typed (no arbitrary Python execution)  
- Safe for execution over financial data  

---

# 2. 🧱 DSL Structure

A strategy contains two top-level blocks:

```
ENTRY: <expression>
EXIT: <expression>
```

Expressions may be:

- Single comparisons  
- Cross events  
- AND/OR combinations  
- Parenthesized expressions  

---

# 3. 📚 Supported Operations

## 3.1 Series
- open, high, low, close, volume

## 3.2 Indicators

```
sma(series, N)
rsi(series, N)
```

Examples:
```
sma(close,20)
rsi(close,14)
```

## 3.3 Comparisons
```
close > 120
volume > 1000000
close > sma(close,20)
rsi(close,14) < 30
```

## 3.4 Cross Events
The NL parser converts “crosses above/below SMA” into:

```
CROSS_ABOVE(series, indicator, N)
CROSS_BELOW(series, indicator, N)
```

Example:
```
CROSS_ABOVE(close, sma, 50)
```

# 4. ⚙️ Custom Tokenizer and Parser

Instead of a grammar definition file, a custom tokenizer and recursive descent parser are used to process the DSL. This provides full control over parsing logic and avoids external dependencies for grammar processing.

## Token Specification (Regex)
The tokenizer uses regular expressions to define tokens such as `NUMBER`, `IDENT`, `AND`, `OR`, comparison operators (`>`, `<`, etc.), and parentheses. All tokens are processed case-insensitively where applicable.

## Recursive Descent Parser
The parser processes the token stream by implementing methods for each grammar rule (e.g., `parse_or`, `parse_and`, `parse_term`, `parse_operand`). It directly constructs the AST nodes based on the DSL structure.

---

# 5. 🌲 AST Representation
Every parsed DSL expression becomes a JSON-compatible AST.

## Comparison Node
```json
{
  "type": "comparison",
  "op": ">",
  "left": { "type": "series", "name": "close" },
  "right": { "type": "indicator", "name": "sma", "args": ["close", 20] }
}
```

## AND Node
```json
{
  "type": "and",
  "children": [
    // ... child nodes ...
  ]
}
```

## OR Node
```json
{
  "type": "or",
  "children": [
    // ... child nodes ...
  ]
}
```

## Cross Node
```json
{
  "type": "cross",
  "op": "cross_above",
  "left": {"type":"series","name":"close"},
  "right": {"type":"indicator","name":"sma","args":["close",50]}
}
```

# 6. 🔧 Execution Model
Expressions are evaluated against a historical OHLCV dataframe.

## Comparison
```python
close > sma(close,20)
```
Evaluated as:
```python
df["close"] > SMA(df["close"], 20)
```

## Cross
Cross detection implemented as:
```python
(prev_left <= prev_right) and (curr_left > curr_right)
```

# 7. 📤 JSON → DSL Mapping
## Example JSON for Comparison:
```json
{
  "left": "close",
  "op": ">",
  "right": "sma(close,20)",
  "type": "comparison"
}
```
DSL:
```
close > sma(close,20)
```

## Cross JSON:
```json
{
  "type": "cross",
  "op": "cross_above",
  "left": "close",
  "right": "sma(close,50)"
}
```
DSL:
```
CROSS_ABOVE(close, sma, 50)
```

# 8. 📥 Natural-Language Expectations
The NL parser maps common phrases:

| Natural Language             | JSON       | DSL                         |
|------------------------------|------------|-----------------------------|
| “close crosses above SMA 50” | cross_above| CROSS_ABOVE(close, sma, 50) |
| “volume above 1M”            | comparison | volume > 1000000            |
| “RSI(14) below 30”           | comparison | rsi(close,14) < 30          |

# 9. ❌ Out-of-Scope
- No nested parentheses in NL
- No arbitrary indicators

This keeps the implementation safe, clear, testable, and interview-friendly.

# 10. 🏁 Summary
This DSL is:

- Minimal
- Deterministic
- Fully parsed using a custom tokenizer and recursive descent parser
- Sufficient for SMA/RSI-based strategies with AND/OR logic
- Traceable from NL -> JSON -> DSL -> AST -> execution -> backtest

It demonstrates both system design and engineering clarity expected for the assignment.