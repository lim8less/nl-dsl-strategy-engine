import pandas as pd
import math
import os
from typing import Dict, List, Any, Tuple

def run_backtest(df: pd.DataFrame, entry_sig: pd.Series, exit_sig: pd.Series, cash: float = 10000.0, outdir: str = None, ts: str = None) -> Dict[str, Any]:
    """
    Run a simple backtest:
      - If entry_sig[i] True -> buy next day's open (if enough cash)
      - If exit_sig[i] True  -> sell next day's open
    Returns a dict with summary and also writes CSVs for trades and equity if outdir provided.
    """
    cash = float(cash)
    shares = 0
    trades: List[Dict[str, Any]] = []
    equity_vals: List[float] = []
    equity_index = []
    idx = list(df.index)

    for i in range(len(df) - 1):
        date = idx[i]
        nxt = idx[i + 1]
        next_open = float(df.loc[nxt, 'open'])

        if bool(exit_sig.iloc[i]) and shares > 0:
            cash += shares * next_open
            trades.append({
                'type': 'exit',
                'date': str(nxt),
                'price': float(next_open),
                'shares': int(shares)
            })
            shares = 0

        if bool(entry_sig.iloc[i]) and shares == 0:
            num_shares = math.floor(cash / next_open)
            if num_shares > 0:
                shares += num_shares
                cash -= num_shares * next_open
                trades.append({
                    'type': 'entry',
                    'date': str(nxt),
                    'price': float(next_open),
                    'shares': int(num_shares)
                })

        total_equity = cash + shares * float(df.loc[date, 'close'])
        equity_vals.append(total_equity)
        equity_index.append(date)

    final_equity = cash + shares * float(df.iloc[-1]['close'])
    if not equity_vals:
        equity_vals = [cash]
        equity_index = [idx[-1]]

    equity_df = pd.DataFrame({'equity': equity_vals}, index=pd.DatetimeIndex(equity_index))

    final = round(final_equity, 2)
    start_val = equity_df['equity'].iloc[0] if len(equity_df) > 0 else cash
    total_return = (final - start_val) / start_val if start_val != 0 else 0.0

    wins = 0
    roundtrips = 0
    for i in range(0, len(trades), 2):
        if i + 1 < len(trades):
            e = trades[i]
            x = trades[i + 1]
            pnl = (x['price'] - e['price']) * e['shares']
            if pnl > 0:
                wins += 1
            roundtrips += 1
    win_rate = (wins / roundtrips) if roundtrips > 0 else 0.0

    peak = -1e18
    max_dd = 0.0
    for v in equity_vals:
        if v > peak:
            peak = v
        dd = (v - peak) / peak if peak > 0 else 0.0
        if dd < max_dd:
            max_dd = dd

    summary = {
        'Trades': roundtrips,
        'Final value': final,
        'Total return': f"{round(total_return * 100, 2)}%",
        'Win rate': round(win_rate * 100, 2),
        'Max drawdown': round(max_dd * 100, 2)
    }

    if outdir:
        os.makedirs(outdir, exist_ok=True)
        ts = ts or pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        trades_file = os.path.join(outdir, f"trades_{ts}.csv")
        equity_file = os.path.join(outdir, f"equity_{ts}.csv")
        if trades:
            trades_df = pd.DataFrame(trades)
            trades_df.to_csv(trades_file, index=False)
        else:
            pd.DataFrame(columns=['type', 'date', 'price', 'shares']).to_csv(trades_file, index=False)
        equity_df.to_csv(equity_file)

    return {
        'summary': summary,
        'trades': trades,
        'equity_df': equity_df
    }
