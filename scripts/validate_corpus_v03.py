# -*- coding: utf-8 -*-
"""validate_corpus_v03.py — контроль корпуса sample_corpus_v0.3.json.

Проверки:
  1. Структура: число предложений, обязательные поля, глоссы токенов.
  2. Доля прошедшего времени (сказуемое в PAST_FORMS) — цель ~50%.
  3. Доля притяжательных ИГ <PossNP> (смежная пара «притяжательное
     местоимение + притяжательная форма») — цель 8-12%; распределение
     по владельцам (7 лиц).
  4. НЕПЕРЕСЕЧЕНИЕ форм наст. и прош. времени — критично для
     однозначности подстрочника (требование v0.3: эмэнин vs эмрэн).
  5. Наличие аттестованных форм прош. времени в корпусе (иттив,
     нулгэрит, мялривун, эмурив, эмун, эмэнин, парадигма биси-).
  6. Дубликаты, длины, покрытие словаря.
  7. Схемы: лицо x время x наличие обстоятельства.

Запуск: python3 validate_corpus_v03.py [corpus.json] [--grammar ... --dict ...]
"""
import argparse, json, os, sys, re
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from generate_sample_v03 import (parse_gram, load_lexicon, collect_terminals,
                                 capacity, PAST_FORMS, PRES_FORMS,
                                 PERSON_FORMS, POSS_PRON_GLOSS,
                                 NOUN_POSS_FORMS, GLOSSES)

def find_default(name):
    for c in (os.path.join(SCRIPT_DIR, name),
              os.path.join(SCRIPT_DIR, "..", "download", name),
              os.path.join("/home/z/my-project/download", name)):
        if os.path.isfile(c):
            return c
    return name

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus", nargs="?", default=None)
    ap.add_argument("--grammar", default=None)
    ap.add_argument("--dict", dest="dict_path", default=None)
    args = ap.parse_args()

    corpus_path = args.corpus or find_default("sample_corpus_v0.3.json")
    gram = args.grammar or find_default("even_v0.3.gram")
    dic = args.dict_path or find_default("dictionary_v0.3.json")

    rules = parse_gram(gram)
    load_lexicon(dic, rules)
    POSS_PRONS = set(POSS_PRON_GLOSS)

    d = json.load(open(corpus_path, encoding="utf-8"))
    meta, sents = d["meta"], d["sentences"]
    n = len(sents)
    print(f"Корпус: {corpus_path}")
    print(f"meta: n={meta.get('n_generated')}, seed={meta.get('seed')}, "
          f"грамматика={meta.get('grammar')}, ёмкость={meta.get('grammar_capacity')}")
    print(f"{'='*72}")

    problems = []

    # --- 1. структура
    for s in sents:
        for k in ("id", "even", "ru", "tokens"):
            if k not in s:
                problems.append(f"{s.get('id')}: нет поля {k}")
        for t in s["tokens"]:
            if t["even"] not in GLOSSES:
                problems.append(f"{s['id']}: нет глоссы для {t['even']}")
        if not s["even"].endswith(".") or not s["even"][0].isupper():
            problems.append(f"{s['id']}: капитализация/точка")
    if n != meta.get("n_generated"):
        problems.append("meta.n_generated != len(sentences)")
    print(f"[1] структура: {'OK' if not problems else 'ПРОБЛЕМЫ: ' + str(problems[:3])}")

    # --- 2. прошедшее время
    past = [s for s in sents if s["tokens"][-1]["even"] in PAST_FORMS]
    share_past = len(past) / n
    print(f"[2] прошлое время: {len(past)}/{n} = {share_past:.1%} (цель ~50%) "
          f"{'OK' if 0.45 <= share_past <= 0.55 else 'ВНЕ ДИАПАЗОНА'}")
    if not 0.45 <= share_past <= 0.55:
        problems.append("доля прош. времени вне 45-55%")
    by_verb = Counter(s["tokens"][-1]["even"] for s in past)
    print(f"    форм прош. в корпусе: {len(by_verb)} из {len(PAST_FORMS)} возможных")

    # --- 3. притяжательные ИГ
    poss, owners = [], Counter()
    for s in sents:
        toks = [t["even"] for t in s["tokens"]]
        for i in range(len(toks) - 1):
            if toks[i] in POSS_PRONS and toks[i + 1] in NOUN_POSS_FORMS:
                poss.append(s); owners[toks[i]] += 1
                break
    share_poss = len(poss) / n
    print(f"[3] притяжательные ИГ: {len(poss)}/{n} = {share_poss:.1%} "
          f"(цель 8-12%) {'OK' if 0.08 <= share_poss <= 0.12 else 'ВНЕ ДИАПАЗОНА'}")
    if not 0.08 <= share_poss <= 0.12:
        problems.append("доля PossNP вне 8-12%")
    print(f"    владельцы: {dict(owners.most_common())}")

    # --- 4. непересечение наст./прош. (эмэнин vs эмрэн)
    clash = sorted(PAST_FORMS & PRES_FORMS)
    print(f"[4] пересечение форм наст./прош.: {len(clash)} "
          f"{'OK' if not clash else 'КРИТИЧНО: ' + str(clash)}")
    if clash:
        problems.append(f"пересечение наст./прош.: {clash}")
    # контрольные пары 3 л. ед. ч.
    for pres, past in (("эмрэн", "эмэнин"), ("туттэн", "туттин"),
                       ("икэн", "икэрин"), ("гөнни", "гөнин"),
                       ("бирэни", "бисин"), ("хан", "харин")):
        ok = (past in PAST_FORMS) and (pres in PRES_FORMS)
        print(f"    {pres} (наст.) vs {past} (прош.): {'различны, OK' if ok else 'ПРОБЛЕМА'}")
        if not ok:
            problems.append(f"контрольная пара {pres}/{past}")

    # --- 5. аттестованные формы в корпусе
    attested = ["иттив", "нулгэрит", "мялривун", "эмурив", "эмун", "эмэнин",
                "бисив", "бисис", "бисин", "бисивун", "бисит", "бисисэн", "биситэн"]
    missing_att = [f for f in attested if f not in by_verb]
    print(f"[5] аттестованные формы прош. в корпусе: "
          f"{len(attested) - len(missing_att)}/{len(attested)}")
    if missing_att:
        print(f"    не встретились (статистически допустимо, ёмкость велика): "
              f"{missing_att}")

    # --- 6. дубликаты и распределение
    ev = [s["even"] for s in sents]
    dup = len(ev) - len(set(ev))
    uniq = len(set(ev))
    lens = Counter(len(s["tokens"]) for s in sents)
    print(f"[6] уникальных предложений: {uniq}/{n} (повторов: {dup}); "
          f"длины: {dict(sorted(lens.items()))}")

    # --- 7. лицо x время
    person_key = {}
    for p, forms in PERSON_FORMS.items():
        for f in forms:
            person_key[f] = p
    pt = Counter()
    for s in sents:
        v = s["tokens"][-1]["even"]
        pt[(person_key.get(v, "?"), "прош" if v in PAST_FORMS else "наст")] += 1
    print(f"[7] лицо x время:")
    for p in ("1sg", "2sg", "3sg", "1pl_bu", "1pl_mut", "2pl", "3pl"):
        pr = pt.get((p, "прош"), 0); ps = pt.get((p, "наст"), 0)
        tot = pr + ps
        print(f"    {p:8}: наст. {ps:5} | прош. {pr:5} | доля прош. {pr/tot:.0%}")

    print(f"{'='*72}")
    if problems:
        print("ИТОГ: ЕСТЬ ПРОБЛЕМЫ:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("ИТОГ: все проверки пройдены.")

if __name__ == "__main__":
    main()
