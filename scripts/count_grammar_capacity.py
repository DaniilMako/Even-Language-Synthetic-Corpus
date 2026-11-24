# -*- coding: utf-8 -*-
"""
count_grammar_capacity.py — точное число различных предложений, которые
может породить грамматика (объём пространства корпуса).

Разбирает .gram: правила <A> = alt | alt; альтернатива — последовательность
токенов <NT>, (a | b | ...) и литералов. Подходит для грамматик без рекурсии
(наш случай: дерево правил <S> -> ... -> терминалы ациклично).

Запуск: python3 scripts/count_grammar_capacity.py [path/to/file.gram]
"""
import re, sys, os

def strip_comments(text):
    out = []
    for line in text.splitlines():
        s = line.split("//")[0].rstrip()
        if s.strip():
            out.append(s.strip())
    return " ".join(out)

def split_top(s, sep="|"):
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch == "(": depth += 1
        elif ch == ")": depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(cur).strip()); cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur).strip())
    return [p for p in parts if p]

def seq_tokens(seq):
    toks, depth, cur = [], 0, []
    for ch in seq:
        if ch == "(":
            depth += 1; cur.append(ch)
        elif ch == ")":
            depth -= 1; cur.append(ch)
        elif ch == " " and depth == 0:
            if cur: toks.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    if cur: toks.append("".join(cur))
    return toks

def parse_gram(path):
    rules = {}
    text = strip_comments(open(path, encoding="utf-8").read())
    for m in re.finditer(r"<([\w]+)>\s*=\s*(.*?);", text):
        name, rhs = m.group(1), m.group(2)
        rules[name] = [seq_tokens(a) for a in split_top(rhs)]
    return rules

def opt_count(rules, tok, memo):
    m = re.fullmatch(r"<([\w]+)>", tok)
    if m:
        return count_rule(rules, m.group(1), memo)
    if tok.startswith("("):
        inner = tok[1:-1]
        return sum(opt_count(rules, o.strip(), memo) for o in split_top(inner))
    return 1  # литерал

def count_rule(rules, name, memo):
    if name in memo:
        return memo[name]
    assert rules.get(name), f"Правило <{name}> не определено"
    total = 0
    for seq in rules[name]:
        prod = 1
        for tok in seq:
            prod *= opt_count(rules, tok, memo)
        total += prod
    memo[name] = total
    return total

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "download", "even_v0.1.gram")
    rules = parse_gram(path)
    memo = {}
    total = count_rule(rules, "S", memo)
    print(f"Грамматика: {path}")
    print(f"Правил: {len(rules)}")
    for k in sorted(rules, key=len):
        print(f"  <{k}>: {count_rule(rules, k, memo)} вариантов(ов)")
    print(f"\nЁМКОСТЬ: {total} различных предложений")

if __name__ == "__main__":
    main()
