import argparse
import json
import os
from datetime import datetime, timedelta

try:
    from nl_to_json import nl_to_json
    from json_to_dsl import json_to_dsl
    from dsl_parser import parse_dsl
    import codegen
    import backtest
except Exception as e:
    print("ERROR: Failed to import local modules. Make sure these files exist in the repo:")
    print("  nl_to_json.py, json_to_dsl.py, dsl_parser.py, codegen.py, backtest.py")
    print("Import error:", e)
    raise

def fetch_sample_data(symbol="AAPL", days=180, use_yf=False):
    import pandas as pd
    if use_yf:
        try:
            import yfinance as yf
        except Exception:
            raise RuntimeError("yfinance not installed. Install with: pip install yfinance")
        end = datetime.utcnow()
        start = end - timedelta(days=days)
        df = yf.download(symbol, start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"), progress=False)

        if hasattr(df.columns, 'levels') and getattr(df.columns, 'nlevels', 1) > 1:
            new_cols = []
            for col in df.columns:
                if isinstance(col, tuple):
                    first = next((str(x) for x in col if x not in (None, '')), None)
                    if first is None:
                        first = '_'.join([str(x) for x in col if x not in (None, '')])
                    new_cols.append(first.lower())
                else:
                    new_cols.append(str(col).lower())
            df.columns = new_cols
        else:
            df.columns = [str(c).lower() for c in df.columns]

        for col in ('open','high','low','close','volume'):
            if col not in df.columns:
                raise RuntimeError(f"Downloaded data missing column: {col}; available columns: {list(df.columns)}")
        df = df[['open','high','low','close','volume']]
        return df

    else:
        import numpy as np
        import pandas as pd
        rng = pd.date_range(end=datetime.utcnow(), periods=days, freq='D')
        close = 100 + np.cumsum(np.random.randn(days))
        high = close + abs(np.random.randn(days))
        low = close - abs(np.random.randn(days))
        openp = close + np.random.randn(days) * 0.5
        volume = (np.random.rand(days) * 1_000_000).astype(int)
        df = pd.DataFrame({'open': openp, 'high': high, 'low': low, 'close': close, 'volume': volume}, index=rng)
        return df

def ensure_output_dir():
    out = os.path.join(os.getcwd(), "output")
    os.makedirs(out, exist_ok=True)
    return out

def run_pipeline(nl_rule: str, df):
    print("\nNATURAL LANGUAGE RULE:")
    print(nl_rule)

    j = nl_to_json(nl_rule)
    print("\n-> JSON:")
    print(json.dumps(j, indent=2))

    dsl = json_to_dsl(j)
    print("\n-> DSL:")
    print(dsl)

    try:
        ast = parse_dsl(dsl)
    except Exception as e:
        print("\nParser error while parsing DSL:")
        print(e)
        raise
    print("\n-> AST:")
    print(json.dumps(ast, indent=2))

    try:
        entry_sig, exit_sig = codegen.generate_signals(ast, df)
    except Exception as e:
        print("\nERROR in codegen.generate_signals(ast, df):", e)
        raise
    print(f"\nSignals generated: entry True count = {int(entry_sig.sum())}, exit True count = {int(exit_sig.sum())}")

    try:
        outdir = ensure_output_dir()
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        res = backtest.run_backtest(df, entry_sig, exit_sig, cash=10000.0, outdir=outdir, ts=ts)
    except TypeError:
        res = backtest.run_backtest(df, entry_sig, exit_sig)
    summary = res.get('summary') if isinstance(res, dict) and 'summary' in res else res
    trades = res.get('trades') if isinstance(res, dict) else []
    equity_df = res.get('equity_df') if isinstance(res, dict) else None

    if isinstance(summary, dict) and 'Final value' in summary:
        print("\nBacktest Report")
        print("----------------")
        for k, v in summary.items():
            print(f"{k}: {v}")

    print(f"\nSaved artifacts to: {outdir}")
    print(f" - trades file: {outdir}/trades_{ts}.csv")
    print(f" - equity file: {outdir}/equity_{ts}.csv")

    outdir = ensure_output_dir()
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    with open(os.path.join(outdir, f"nl_{ts}.txt"), "w", encoding="utf-8") as f:
        f.write(nl_rule + "\n")
    with open(os.path.join(outdir, f"dsl_{ts}.txt"), "w", encoding="utf-8") as f:
        f.write(dsl + "\n")
    with open(os.path.join(outdir, f"ast_{ts}.json"), "w", encoding="utf-8") as f:
        json.dump(ast, f, indent=2)
    print(f"\nSaved artifacts to: {outdir}")
    return {'json': j, 'dsl': dsl, 'ast': ast, 'report': res}

def main():
    parser = argparse.ArgumentParser(description="Demo NL->DSL pipeline")
    parser.add_argument('--use-yf', action='store_true', help='Fetch historical data from yfinance (requires the package)')
    parser.add_argument('--symbol', default='AAPL', help='Ticker symbol for yfinance')
    parser.add_argument('--days', type=int, default=180, help='Number of days of sample data')
    args = parser.parse_args()

    df = fetch_sample_data(symbol=args.symbol, days=args.days, use_yf=args.use_yf)
    print(f"Loaded data: {len(df)} rows, columns: {list(df.columns)}")

    examples = [
        "Buy when the close price is above the 20-day moving average and volume is above 1 million. Exit when RSI(14) falls below 30.",
        "Enter if close crosses above SMA 50. Exit when close is below SMA(close,20).",
        "Buy when close > 120 and volume > 800k. Exit when rsi(14) > 70.",
        "Enter when the price goes above 150 and exit when RSI(14) is above 70."
    ]
    prompt = "\n".join([f"{i}: {examples[i]}" for i in range(len(examples))])
    user_inp = input(f"Choose From Given Examples:\n{prompt}\nOr enter your own rule (or press 0-3 to choose an example): ").strip()
    if user_inp in ('0','1','2','3'):
        nl_rule = examples[int(user_inp)]
    else:
        nl_rule = user_inp

    run_pipeline(nl_rule, df)

if __name__ == '__main__':
    main()
