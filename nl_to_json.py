import re
from typing import Dict, Any, List, Optional, Union

Number = Union[int, float]

def parse_number_token(tok: Optional[str]) -> Optional[Number]:
    if tok is None:
        return None
    t = tok.replace(',', '').strip().lower()
    try:
        if '.' in t:
            return float(t)
        return int(t)
    except Exception:
        pass
    m = re.match(r'([\d\.]+)\s*(k|thousand|m|million)?', t)
    if not m:
        return None
    num = float(m.group(1))
    suf = m.group(2)
    if suf in ('k','thousand'):
        num *= 1_000
    elif suf in ('m','million'):
        num *= 1_000_000
    if num.is_integer():
        return int(num)
    return num

def make_indicator(name: str, series: str, window: int) -> str:
    return f"{name.lower()}({series.lower()},{int(window)})"

def split_on_conjunctions(text: str) -> List[str]:
    parts = re.split(r'\s+and\s+|\s+or\s+', text, flags=re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]

def parse_condition_fragment(fragment: str) -> Optional[Dict[str, Any]]:
    s = fragment.strip()
    sl = s.lower()

    m = re.search(
        r'\b(open|high|low|close|price)\b.*?(?:is\s*)?(above|below|>|<|>=|<=|==|greater than|less than)\s*([a-zA-Z_][a-zA-Z0-9_]*\s*\(\s*(?:open|high|low|close|price)?\s*,?\s*\d{1,3}\s*\))',
        sl)
    if m:
        left_tok = m.group(1)
        op_word = m.group(2)
        right_str = m.group(3)
        left = 'close' if left_tok in ('price','close') else left_tok
        op = '>' if op_word in ('above','greater than','>') else '<'
        right_str = right_str.strip()
        return {'left': left, 'op': op, 'right': right_str, 'type': 'comparison'}

    m = re.search(r'rsi\s*\(?\s*(\d{1,2})\s*\)?\s*(?:is|falls|goes|when)?\s*(above|below|>|<|greater than|less than)\s*([\d,\.]+)', sl)
    if m:
        window = int(m.group(1))
        op_word = m.group(2)
        op = '>' if op_word in ('above','greater than','>') else '<'
        value = parse_number_token(m.group(3))
        if value is None:
            return None
        left = make_indicator('rsi', 'close', window)
        return {'left': left, 'op': op, 'right': float(value), 'type': 'comparison'}

    m = re.search(r'(?:^|\b)(?:open|high|low|close|price)?\s*(?:crosses|cross)\s*(above|below)\s*(sma|ema|rsi)?\s*\(?\s*(?:open|high|low|close|price)?\s*,?\s*(\d{1,3})\s*\)?', sl)
    if m:
        left = 'close'
        direction = m.group(1)
        iname = m.group(2) or 'sma'
        window = m.group(3) or None
        if window is None:
            nums = re.findall(r'(\d{1,3})', sl)
            window = nums[-1] if nums else None
        if window is None:
            return None
        right = make_indicator(iname, left, int(window))
        return {'left': left, 'op': 'cross_above' if direction == 'above' else 'cross_below', 'right': right, 'type': 'cross'}

    m = re.search(r'(open|high|low|close|price)\W.*?(above|below|greater than|less than|>|<)\W.*?(\d{1,3})-day\s+moving\s+average', sl)
    if m:
        left = 'close' if m.group(1) in ('price','close') else m.group(1)
        op_word = m.group(2)
        op = '>' if op_word in ('above','greater than','>') else '<'
        window = int(m.group(3))
        right = make_indicator('sma', left, window)
        return {'left': left, 'op': op, 'right': right, 'type': 'comparison'}

    m = re.search(r'volume.*?(above|below|>|<|greater than|less than)\s*([\d,\.]+\s*(?:k|thousand|m|million)?)', sl)
    if m:
        op_word = m.group(1)
        op = '>' if op_word in ('above','greater than','>') else '<'
        num = parse_number_token(m.group(2))
        if num is None:
            return None
        return {'left': 'volume', 'op': op, 'right': int(num), 'type': 'comparison'}

    m = re.search(r'([a-zA-Z]+)\s*\(\s*(open|high|low|close|price)?\s*,?\s*(\d{1,3})\s*\)', sl)
    if m:
        name = m.group(1).lower()
        series = m.group(2) or 'close'
        window = int(m.group(3))
        return {'type': 'indicator', 'name': name, 'args': [series, window], 'raw': s}

    m = re.search(r'\b(open|high|low|close|price)\b.*?(?:is\s*)?(above|below|>|<|>=|<=|==|greater than|less than)\s*([\d,\,\.]+\s*(?:k|m|thousand|million)?)', sl)
    if m:
        left = 'close' if m.group(1) in ('price','close') else m.group(1)
        op_word = m.group(2)
        op = '>' if op_word in ('above','greater than','>') else '<'
        num = parse_number_token(m.group(3))
        if num is None:
            return None
        return {'left': left, 'op': op, 'right': int(num) if isinstance(num, int) else float(num), 'type': 'comparison'}

    m = re.search(r'([a-zA-Z0-9_\(\),]+)\s*(<=|>=|<|>|==)\s*([a-zA-Z0-9_\(\),\.]+)', s)
    if m:
        left_raw = m.group(1).strip()
        op = m.group(2)
        right_raw = m.group(3).strip()
        left_norm = left_raw.lower()
        if left_norm == 'price':
            left_norm = 'close'
        return {'left': left_norm, 'op': op, 'right': right_raw, 'type': 'comparison'}

    return None

def nl_to_json(nl_text: str) -> Dict[str, List[Dict[str, Any]]]:
    text = (nl_text or "").strip()
    if not text:
        return {'entry': [], 'exit': []}

    raw_sentences = re.split(r'[.;\n]', text)
    sentences = []
    for s in raw_sentences:
        if not s or not s.strip():
            continue
        sl = s.lower()
        has_entry = any(k in sl for k in ('buy','enter','entry','long','open position','go long','buy when','enter if'))
        has_exit = any(k in sl for k in ('sell','exit','close position','stop','take profit','exit when'))
        if has_entry and has_exit:
            m = re.search(r'\b(exit when|exit|sell|close position|stop|take profit)\b', sl)
            if m:
                idx = m.start()
                sentences.append(s[:idx].strip())
                sentences.append(s[idx:].strip())
                continue
        sentences.append(s.strip())

    entry: List[Dict[str, Any]] = []
    exit: List[Dict[str, Any]] = []

    for sent in sentences:
        s_low = sent.lower()
        is_entry = any(k in s_low for k in ('buy', 'enter', 'entry', 'long', 'go long', 'open position', 'enter if', 'buy when'))
        is_exit  = any(k in s_low for k in ('sell', 'exit', 'close position', 'short', 'stop', 'take profit', 'exit when'))

        if is_entry and not is_exit:
            target = entry
        elif is_exit and not is_entry:
            target = exit
        else:
            target = entry if not is_exit else exit

        fragments = split_on_conjunctions(sent)
        for frag in fragments:
            parsed = parse_condition_fragment(frag)
            if parsed:
                target.append(parsed)
                continue
            cleaned = re.sub(r'[^\w\.\,\(\)\s><=]', ' ', frag)
            parsed2 = parse_condition_fragment(cleaned)
            if parsed2:
                target.append(parsed2)
                continue
            target.append({'raw': frag.strip()})

    return {'entry': entry, 'exit': exit}
