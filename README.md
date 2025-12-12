# Natural-Language -> Trading DSL -> Backtesting Engine  
A Take-Home Assignment Implementation

This project implements a **simple, rule-based natural-language trading strategy system**.  
Users write trading rules in plain English (“Enter when close crosses above SMA 50”),  
and the system converts them into:

1. **Structured JSON**
2. **A deterministic DSL**
3. **An Abstract Syntax Tree (AST)**
4. **Executable Python backtest logic**

The system supports:

- SMA(N) moving averages  
- RSI(N) oscillator  
- Comparisons (`>`, `<`)  
- Cross-above / cross-below events  
- AND logic  
- Real price data (Yahoo Finance) or synthetic sample data  
- Trade simulation + equity curve generation  
- Export of artifacts (NL -> JSON -> DSL -> AST + CSV output)

---

## 🚀 Features

### ✅ Natural-Language Parsing  
A lightweight rule-based system converts English sentences into structured JSON.  
No heavy NLP engine is required.

### ✅ JSON -> DSL Conversion  
A small deterministic DSL is generated for readability and debugging.

Example
``
ENTRY: close > sma(close,20) AND volume > 1000000
EXIT: rsi(close,14) < 30
``

### ✅ DSL Parser (Custom)  
A custom tokenizer and recursive descent parser convert the DSL into an AST.  
This ensures reliability and mathematical safety, without relying on external grammar parsing libraries like Lark.

### ✅ Signal Generation  
Each AST node is executed against historical OHLCV data to output Boolean signals.

### ✅ Backtesting Engine  
Simple long-only engine supporting:

- Buy signal  
- Sell signal  
- PnL tracking  
- Equity curve  
- Max drawdown  
- Win rate  

### ✅ Artifact Export  
The system saves:

| Artifact | Purpose |
|---------|----------|
| `nl_*.txt` | Original natural-language rule |
| `dsl_*.txt` | DSL representation |
| `ast_*.json` | AST tree |
| `trades_*.csv` | Backtested trades |
| `equity_*.csv` | Equity curve |

---

## 📦 Installation

``
pip install -r requirements.txt
``

Requirements include:
- lark, pandas, numpy, yfinance, scipy, etc.

## ▶️ Running the Demo
Use Yahoo Finance:

``
python demo.py --use-yf --symbol AAPL --days 365
``

Or synthetic data:

``
python demo.py
``

You may choose one of the example rules or type your own.

## 📁 Project Structure
```
root/
│ demo.py
│ nl_to_json.py        # NL -> JSON
│ json_to_dsl.py       # JSON -> DSL
│ dsl_parser.py        # DSL -> AST
│ codegen.py           # AST -> executable Python
│ backtest.py          # Trading engine
│ README.md
│ design_dsl.md
│ requirements.txt
└── output/
```

## 🧪 Example Natural-Language Rule

``
Buy when close > 120 and volume > 800k.
Exit when rsi(14) > 70.
``

Output DSL:

```
ENTRY: close > 120 AND volume > 800000
EXIT: rsi(close,14) > 70
```


## 📊 Backtest Output (Example)

```
Trades: 2
Final value: 11040.03
Total return: 10.4%
Win rate: 0%
Max drawdown: -26.13%
```

## 🧹 Notes
The system is intentionally simple-designed for clarity & rule determinism.

You can replace the NL parser with regex, rule-based logic, or an LLM.



