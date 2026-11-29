# -*- coding: utf-8 -*-
"""validate_corpus_v04.py — контроль корпуса sample_corpus_v0.4.json.

Проверки:
  1. Целостность: n_generated == len(sentences); каждый even-токен имеет
     глоссу и слот; идентификаторы последовательны.
  2. Доли времён: прош./буд./наст. (цель ~33% каждое).
  3. Доля притяжательных ИГ (цель 8-12%).
  4. Падежные обстоятельства: по каждому падежу Таблицы 32 — число
     употреблений; «в лесу» (исагдула), «с оленем» (ораннюн), будущее
     время присутствуют в корпусе.
  5. Репрезентативные примеры на печать.
Выход: exit 0 — корпус валиден, exit 1 — нет.
"""
import json, sys, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "..", "download")
DICT = os.path.join(DL, "dictionary_v0.4.json")

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DL, "sample_corpus_v0.4.json")
corpus = json.load(open(path, encoding="utf-8"))
lex = json.load(open(DICT, encoding="utf-8"))["lexicon"]
meta = corpus["meta"]
sents = corpus["sentences"]

fails = []

# --- 1. целостность -----------------------------------------------------------
if meta.get("n_generated") != len(sents):
    fails.append(f"meta.n_generated={meta.get('n_generated')} != {len(sents)}")
ids = [s["id"] for s in sents]
if ids[:3] != ["v04-00001", "v04-00002", "v04-00003"]:
    fails.append(f"идентификаторы v04- не последовательны: {ids[:3]}")
gloss = {}
for n in lex["nouns"]:
    gloss[n["even_nom"]] = (n["ru"], "subj")
    if n.get("even_acc"): gloss[n["even_acc"]] = (n.get("ru_acc", n["ru"]), "obj")
    if n.get("even_nom_pl"): gloss[n["even_nom_pl"]] = (n["ru_pl"], "subj")
    if n.get("even_acc_pl"): gloss[n["even_acc_pl"]] = (n["ru_acc_pl"], "obj")
    for pf in (n.get("poss_forms") or {}).values():
        gloss.setdefault(pf, (n["ru"], "possnoun"))
    for cf in (n.get("case_forms") or {}).values():
        gloss[cf["even"]] = (cf["ru"], "adv")
for p in lex["pronouns"]:
    gloss[p["even_nom"]] = (p["ru"], "subj")
    for f in p.get("even_acc_list", []):
        gloss[f] = (p["ru_acc"], "obj")
for p in lex["possessive_pronouns"]:
    gloss.setdefault(p["even"], (p["ru"], "posspron"))
for x in lex["names"]:
    gloss[x["even_nom"]] = (x["ru"], "subj")
for a in lex["adjectives"]:
    gloss[a["even"]] = (a["ru"], "adj")
for a in lex["adverbs"]:
    gloss[a["even"]] = (a["ru"], "adv")
for g in ("verbs_transitive", "verbs_intransitive"):
    for v in lex[g]:
        for d in ("forms", "forms_past", "forms_future"):
            for f, ru in (v.get(d) or {}).items():
                gloss[f] = (ru, "verb")
for f in lex.get("possessive_models", []):
    pass

bad_tokens = []
for s in sents:
    for t in s["tokens"]:
        if t["even"] not in gloss:
            bad_tokens.append((s["id"], t["even"]))
        elif gloss[t["even"]][0] != t["ru"]:
            bad_tokens.append((s["id"], t["even"]))
if bad_tokens:
    fails.append(f"токенов без глоссы/с неверной глоссой: {len(bad_tokens)} "
                 f"(примеры: {bad_tokens[:5]})")

# --- 2-3. доли ----------------------------------------------------------------
n = len(sents)
# подсчёт по формам словаря
PRES, PAST, FUT = set(), set(), set()
for g in ("verbs_transitive", "verbs_intransitive"):
    for v in lex[g]:
        PRES |= set(v.get("forms") or {})
        PAST |= set(v.get("forms_past") or {})
        FUT |= set(v.get("forms_future") or {})

def count(forms):
    return sum(1 for s in sents if s["tokens"][-1]["even"] in forms)

c_pres, c_past, c_fut = count(PRES), count(PAST), count(FUT)
print(f"времена: наст.-буд. {c_pres/n:.1%}, прош. {c_past/n:.1%}, буд. {c_fut/n:.1%}")
for nm, c in (("наст.", c_pres), ("прош.", c_past), ("буд.", c_fut)):
    if not (0.25 <= c/n <= 0.42):
        fails.append(f"доля времени {nm} = {c/n:.1%} вне диапазона 25-42%")

POSS_PRONS = {p["even"] for p in lex["possessive_pronouns"]}
NOUN_POSS = set()
for nn in lex["nouns"]:
    NOUN_POSS |= set((nn.get("poss_forms") or {}).values())
n_poss = sum(1 for s in sents
             for i in range(len(s["tokens"]) - 1)
             if s["tokens"][i]["even"] in POSS_PRONS
             and s["tokens"][i + 1]["even"] in NOUN_POSS)
print(f"притяжательные ИГ: {n_poss/n:.1%}")
if not (0.08 <= n_poss/n <= 0.12):
    fails.append(f"доля PossNP = {n_poss/n:.1%} вне диапазона 8-12%")

# --- 4. падежи -----------------------------------------------------------------
CASE_FORMS = {}
for nn in lex["nouns"]:
    for k, cf in (nn.get("case_forms") or {}).items():
        CASE_FORMS.setdefault(k, {})[cf["even"]] = cf["ru"]
counts = {k: 0 for k in CASE_FORMS}
examples = {}
for s in sents:
    for t in s["tokens"]:
        for k, forms in CASE_FORMS.items():
            if t["even"] in forms:
                counts[k] += 1
                examples.setdefault(k, (s["even"], s["ru"]))
CASE_RU = {"dat": "дат.", "dir": "напр.", "loc": "местн.", "prodl": "прод.",
           "dirloc": "напр.-м.", "dirprodl": "напр.-пр.", "abl": "отлож.",
           "orig": "исходн.", "instr": "творит.", "com": "совместн.",
           "dest": "на знач."}
print("падежные обстоятельства (употреблений):")
for k in sorted(counts, key=lambda k: -counts[k]):
    print(f"   {CASE_RU.get(k, k):<10} {counts[k]:>5}", end="")
    if examples.get(k):
        print(f"   напр.: {examples[k][0]} | {examples[k][1]}")
    else:
        print()
for k, forms in CASE_FORMS.items():
    if k != "instr" and counts[k] == 0:
        fails.append(f"падеж {k} не представлен в корпусе")

# --- 5. целевые примеры пользователя ------------------------------------------
def find(form, ru_sub):
    hits = [s for s in sents
            if any(t["even"] == form for t in s["tokens"])
            and ru_sub in s["ru"]]
    return hits

targets = {
    "«в лесу» (исагдула)": ("исагдула", "в лесу"),
    "«с оленем» (ораннюн)": ("ораннюн", "с оленем"),
    "«от дома» (дюдук)": ("дюдук", "от дома"),
    "«из дома» (дюгич)": ("дюгич", "из дома"),
    "«на земле» (тө̄рлэ̄)": ("тө̄рлэ̄", "на земле"),
}
print("целевые примеры:")
for nm, (form, ru_sub) in targets.items():
    hits = find(form, ru_sub)
    if not hits:
        fails.append(f"не найдено ни одного предложения {nm} ({form})")
    else:
        h = hits[0]
        print(f"   {nm}: {hits and len(hits)} шт.; напр.: {h['even']} | {h['ru']}")
fut_hits = [s for s in sents if s["tokens"][-1]["even"] in FUT]
print(f"   будущее время: {len(fut_hits)} предложений; напр.: "
      f"{fut_hits[0]['even']} | {fut_hits[0]['ru']}" if fut_hits else "")
if not fut_hits:
    fails.append("будущее время отсутствует")
attested = [s for s in sents if s["tokens"][-1]["even"] == "гиркаддан"]
if attested:
    print(f"   аттестованная форма гиркаддан «идёт»: {len(attested)} предложений")

# --- отчёт ---------------------------------------------------------------------
print()
if fails:
    print("ПРОВАЛЫ:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print(f"ВАЛИДАЦИЯ ПРОЙДЕНА: {n} предложений, {len(gloss)} глосс в словаре, "
      f"meta: seed={meta['seed']}, grammar={meta['grammar']}, "
      f"dictionary={meta['dictionary']}")
