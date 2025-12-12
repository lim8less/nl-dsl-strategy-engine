import pandas as pd
from typing import Tuple, Dict, Any

def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window).mean()

def rsi(series: pd.Series, window: int) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0)
    down = -delta.clip(upper=0)
    ma_up = up.rolling(window).mean()
    ma_down = down.rolling(window).mean()
    rs = ma_up / (ma_down + 1e-12)
    return 100 - (100 / (1 + rs))

def eval_operand(operand: Dict[str, Any], df: pd.DataFrame):
    t = operand['type']
    if t == 'number':
        return operand['value']
    if t == 'series':
        name = operand['name']
        return df[name]
    if t == 'indicator':
        name = operand['name']
        args = operand['args']
        if name == 'sma':
            return sma(df[args[0]], int(args[1]))
        if name == 'rsi':
            return rsi(df[args[0]], int(args[1]))
        raise ValueError(f"Unsupported indicator: {name}")
    raise ValueError(f"Unknown operand: {operand}")

def eval_comparison(node: Dict[str, Any], df):
    left = eval_operand(node['left'], df) if isinstance(node['left'], dict) else node['left']
    right = eval_operand(node['right'], df) if isinstance(node['right'], dict) else node['right']
    op = node['op']
    import pandas as _pd
    if isinstance(left, _pd.Series) or isinstance(right, _pd.Series):
        if not isinstance(left, _pd.Series):
            left = _pd.Series([left]*len(df), index=df.index)
        if not isinstance(right, _pd.Series):
            right = _pd.Series([right]*len(df), index=df.index)
        if op == '>':
            return left > right
        if op == '<':
            return left < right
        if op == '>=':
            return left >= right
        if op == '<=':
            return left <= right
        if op == '==':
            return left == right
    else:
        if op == '>':
            v = left > right
        elif op == '<':
            v = left < right
        elif op == '>=':
            v = left >= right
        elif op == '<=':
            v = left <= right
        elif op == '==':
            v = left == right
        import pandas as _pd
        return _pd.Series([v]*len(df), index=df.index)

def eval_node(node: Dict[str, Any], df) -> 'pd.Series':
    import pandas as _pd
    if node is None:
        return _pd.Series([False]*len(df), index=df.index)
    ntype = node.get('type')
    if ntype == 'comparison':
        return eval_comparison(node, df).fillna(False)
    if ntype == 'and':
        parts = [_pd.Series([True]*len(df), index=df.index) if p is None else eval_node(p, df) for p in node['children']]
        res = parts[0]
        for p in parts[1:]:
            res = res & p
        return res.fillna(False)
    if ntype == 'or':
        parts = [eval_node(p, df) for p in node['children']]
        res = parts[0]
        for p in parts[1:]:
            res = res | p
        return res.fillna(False)
    if ntype == 'cross':
        left = eval_operand(node['left'], df)
        right = eval_operand(node['right'], df)
        prev_left = left.shift(1)
        prev_right = right.shift(1)
        return (prev_left <= prev_right) & (left > right)
    if ntype in ('indicator','series','number'):
        s = eval_operand(node, df)
        if isinstance(s, _pd.Series):
            return s > 0
        return _pd.Series([bool(s)]*len(df), index=df.index)

    raise ValueError(f"Unknown node type: {ntype}")

def generate_signals(ast: Dict[str, Any], df) -> Tuple['pd.Series','pd.Series']:
    entry_node = ast.get('entry')
    exit_node = ast.get('exit')
    entry = eval_node(entry_node, df) if entry_node else df['close']*0==1
    exit  = eval_node(exit_node, df) if exit_node else df['close']*0==1
    entry = entry.reindex(df.index).fillna(False).astype(bool)
    exit  = exit.reindex(df.index).fillna(False).astype(bool)
    return entry, exit
