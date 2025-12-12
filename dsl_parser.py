# dsl_parser.py
import re
from typing import Any, Dict, Optional

TOKEN_SPEC = [
    ('NUMBER',   r'\d+(\.\d+)?'),
    ('AND',      r'\bAND\b'),
    ('OR',       r'\bOR\b'),
    ('IDENT',    r'[A-Za-z_][A-Za-z0-9_]*'),
    ('COMMA',    r','),
    ('LPAR',     r'\('),
    ('RPAR',     r'\)'),
    ('GE',       r'>='),
    ('LE',       r'<='),
    ('EQ',       r'=='),
    ('GT',       r'>'),
    ('LT',       r'<'),
    ('COLON',    r':'),
    ('WS',       r'\s+'),
    ('OTHER',    r'.'),
]
MASTER_RE = re.compile('|'.join('(?P<%s>%s)' % pair for pair in TOKEN_SPEC), re.IGNORECASE)

def lex(text: str):
    toks = []
    for mo in MASTER_RE.finditer(text):
        kind = mo.lastgroup
        val = mo.group(0)
        if kind == 'WS':
            continue
        if kind == 'OTHER':
            if val in '\n\r':
                continue
            raise ValueError(f"Unexpected character in DSL: {val!r}")
        toks.append((kind, val))
    return toks

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def next(self):
        t = self.peek()
        if t:
            self.i += 1
        return t

    def expect(self, kinds):
        t = self.peek()
        if not t or (t[0] not in (kinds if isinstance(kinds, tuple) else (kinds,))):
            raise ValueError(f"Expected {kinds} but found {t}")
        return self.next()

    def parse_or(self):
        left = self.parse_and()
        parts = [left]
        while True:
            t = self.peek()
            if t and t[0] == 'OR':
                self.next()
                parts.append(self.parse_and())
            else:
                break
        if len(parts) == 1:
            return left
        return {'type':'or','children':parts}

    def parse_and(self):
        left = self.parse_term()
        parts = [left]
        while True:
            t = self.peek()
            if t and t[0] == 'AND':
                self.next()
                parts.append(self.parse_term())
            else:
                break
        if len(parts) == 1:
            return left
        return {'type':'and','children':parts}

    def parse_term(self):
        t = self.peek()
        if not t:
            raise ValueError("Unexpected EOF in term")
        if t[0] == 'LPAR':
            self.next()
            node = self.parse_or()
            self.expect('RPAR')
            return node
        if t[0] == 'IDENT' and t[1].upper().startswith('CROSS_ABOVE'):
            name = t[1].upper()
            self.next()
            self.expect('LPAR')
            series = self.expect('IDENT')[1].lower()
            self.expect('COMMA')
            if name in ('CROSS_ABOVE_SMA','CROSS_BELOW_SMA'):
                window = int(self.expect('NUMBER')[1])
                self.expect('RPAR')
                left_node = {'type':'series','name':series}
                right_node = {'type':'indicator','name':'sma','args':[series, window]}
                return {'type':'cross','op':'cross_above' if 'ABOVE' in name else 'cross_below','left':left_node,'right':right_node}
            else:
                indic = self.expect('IDENT')[1].lower()
                self.expect('COMMA')
                window = int(self.expect('NUMBER')[1])
                self.expect('RPAR')
                left_node = {'type':'series','name':series}
                right_node = {'type':'indicator','name':indic,'args':[series,window]}
                return {'type':'cross','op':'cross_above' if 'ABOVE' in name else 'cross_below','left':left_node,'right':right_node}

        left = self.parse_operand()
        t2 = self.peek()
        if t2 and t2[0] in ('GT','LT','GE','LE','EQ'):
            op = self.next()[1]
            right = self.parse_operand()
            return {'type':'comparison','op':op,'left':left,'right':right}
        return left

    def parse_operand(self):
        t = self.peek()
        if not t:
            raise ValueError("Unexpected EOF in operand")
        if t[0] == 'NUMBER':
            v = float(self.next()[1])
            if v.is_integer():
                v = int(v)
            return {'type':'number','value':v}
        if t[0] == 'IDENT':
            name = self.next()[1].lower()
            nxt = self.peek()
            if nxt and nxt[0] == 'LPAR':
                self.next()
                series = self.expect('IDENT')[1].lower()
                self.expect('COMMA')
                window = int(self.expect('NUMBER')[1])
                self.expect('RPAR')
                return {'type':'indicator','name':name,'args':[series,window]}
            if name == 'price':
                name = 'close'
            return {'type':'series','name':name}
        raise ValueError(f"Unexpected token in operand: {t}")

def parse_sections(text: str):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()!='']
    entry_text = None
    exit_text = None
    for ln in lines:
        if re.match(r'^\s*ENTRY\s*:', ln, re.IGNORECASE):
            entry_text = ln.split(':',1)[1].strip()
        elif re.match(r'^\s*EXIT\s*:', ln, re.IGNORECASE):
            exit_text = ln.split(':',1)[1].strip()
        else:
            if entry_text is None:
                entry_text = ln
            elif exit_text is None:
                exit_text = ln
    return entry_text or '', exit_text or ''

def parse_dsl(text: str):
    entry_text, exit_text = parse_sections(text)
    entry_node = None
    exit_node = None
    if entry_text:
        toks = lex(entry_text)
        p = Parser(toks)
        entry_node = p.parse_or()
        if p.peek():
            raise ValueError(f"Extra tokens after expression: {p.peek()}")
    if exit_text:
        toks = lex(exit_text)
        p = Parser(toks)
        exit_node = p.parse_or()
        if p.peek():
            raise ValueError(f"Extra tokens after expression: {p.peek()}")
    return {'entry': entry_node, 'exit': exit_node}

if __name__ == '__main__':
    samples = [
        "ENTRY: CROSS_ABOVE_SMA(close,50)\nEXIT:",
        "ENTRY: close > sma(close,20) AND volume > 1000000\nEXIT: rsi(close,14) < 30",
    ]
    import json
    for s in samples:
        print("DSL:", s)
        print("AST:", json.dumps(parse_dsl(s), indent=2))
        print("-"*40)
