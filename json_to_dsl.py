import re
from typing import Any, Dict, List

def _format_operand(operand):
    if isinstance(operand, (int,)):
        return str(operand)
    if isinstance(operand, float):
        if operand.is_integer():
            return str(int(operand))
        return str(operand)
    if isinstance(operand, str):
        return operand.strip()
    if isinstance(operand, dict):
        if operand.get('type') == 'indicator':
            name = operand['name']
            a0 = operand['args'][0]
            a1 = operand['args'][1]
            return f"{name}({a0},{a1})"
    return str(operand)

def _cond_to_text(cond: Dict[str, Any]) -> str:
    if not isinstance(cond, dict):
        return str(cond)
    if cond.get('type') == 'indicator' and 'name' in cond and 'args' in cond:
        return f"{cond['name']}({cond['args'][0]},{cond['args'][1]})"
    if 'op' not in cond:
        return ""
    left = cond.get('left')
    op = cond.get('op')
    right = cond.get('right')

    if op in ('cross_above', 'cross_below'):
        iname = None
        window = None
        series = left
        if isinstance(right, str):
            m = re.match(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(\d+)\s*\)\s*', right)
            if m:
                iname = m.group(1).lower()
                series = m.group(2).lower()
                window = int(m.group(3))
        elif isinstance(right, dict) and right.get('type') == 'indicator':
            iname = right['name'].lower()
            series = right['args'][0].lower()
            window = int(right['args'][1])
        if iname == 'sma':
            dirc = 'CROSS_ABOVE_SMA' if op == 'cross_above' else 'CROSS_BELOW_SMA'
            return f"{dirc}({series},{window})"
        iname = iname or 'sma'
        return f"{'CROSS_ABOVE' if op=='cross_above' else 'CROSS_BELOW'}({left},{iname},{window})"

    left_txt = _format_operand(left)
    right_txt = _format_operand(right)
    return f"{left_txt} {op} {right_txt}"

def json_to_dsl(j: Dict[str, List[Dict[str, Any]]]) -> str:
    entry_list = j.get('entry', []) or []
    exit_list = j.get('exit', []) or []

    def join_conditions(conds):
        if not conds:
            return ""
        parts = []
        for c in conds:
            parts.append(_cond_to_text(c))
        return " AND ".join(parts)

    entry_txt = join_conditions(entry_list)
    exit_txt = join_conditions(exit_list)

    lines = []
    lines.append(f"ENTRY: {entry_txt}" if entry_txt else "ENTRY:")
    lines.append(f"EXIT: {exit_txt}" if exit_txt else "EXIT:")
    return "\n".join(lines)

if __name__ == "__main__":
    samples = [
        {
            "entry":[{"left":"close","op":">","right":"sma(close,20)","type":"comparison"},{"left":"volume","op":">","right":1000000,"type":"comparison"}],
            "exit":[{"left":"rsi(close,14)","op":"<","right":30,"type":"comparison"}]
        },
        {
            "entry":[{"left":"close","op":"cross_above","right":"sma(close,50)","type":"cross"}],
            "exit":[]
        }
    ]
    import json
    for s in samples:
        print("JSON:", json.dumps(s))
        print("DSL:\n", json_to_dsl(s))
        print("-"*30)
