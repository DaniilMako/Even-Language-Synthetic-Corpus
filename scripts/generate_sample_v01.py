# -*- coding: utf-8 -*-
"""
generate_sample_v01.py — шаг 2 пайплайна «Малоресурсные языки и нейросети»
(версия для грамматики even_v0.1.gram, чанк 2).

Отличия от generate_sample_v0.py:
  1. Поддержка всех личных форм: би/хи/ноӈан/бу/мут/ху/ноӈартан — лицо и
     число подстрочника зашиты в глоссы глагольных форм («беру», «берёшь»,
     «берём», «берёте», «берут»), поэтому русское предложение согласуется
     автоматически при любом подлежащем.
  2. Поддержка местоимённых дополнений (мину, хину, муну, муту, хунду,
     ноӈман, ноӈарбутан) и краткой формы «мин».
  3. Поддержка множественного числа существительных (орар/орарбу,
     куӈал/куӈалбу, журналал/журналалбу); прилагательное в русском
     подстрочнике согласуется по числу (резвый олень -> резвые олени).
  4. TODO: capitalize — заглавная буква и точка (как в v0).

Запуск: python3 scripts/generate_sample_v01.py [N] [seed]
Выход:  download/sample_corpus_v0.1.json
"""
import json, sys, os, random, subprocess

ROOT = "/home/z/my-project"
TOOLS = os.path.join(ROOT, "tools", "JSGFTools__")
GRAM = os.path.join(ROOT, "download", "even_v0.1.gram")
DICT = os.path.join(ROOT, "download", "dictionary_v0.1.json")
OUT = os.path.join(ROOT, "download", "sample_corpus_v0.1.json")

GLOSSES = {}        # форма -> (русская глосса, слот)
PLURAL_EVEN = set() # эвенские формы мн. ч. существительных
ADJ_PL_RU = {}      # прилагательное: эвенская форма -> русская глосса мн. ч.

def load_lexicon():
    lex = json.load(open(DICT, encoding="utf-8"))["lexicon"]
    for noun in lex["nouns"]:
        GLOSSES[noun["even_nom"]] = (noun["ru"], "subj")
        if noun.get("even_acc"):
            GLOSSES[noun["even_acc"]] = (noun.get("ru_acc", noun["ru"]), "obj")
        if noun.get("even_nom_pl"):
            GLOSSES[noun["even_nom_pl"]] = (noun["ru_pl"], "subj")
            PLURAL_EVEN.add(noun["even_nom_pl"])
        if noun.get("even_acc_pl"):
            GLOSSES[noun["even_acc_pl"]] = (noun["ru_acc_pl"], "obj")
    for p in lex["pronouns"]:
        GLOSSES[p["even_nom"]] = (p["ru"], "subj")
        for f in p.get("even_acc_list", []):
            GLOSSES[f] = (p["ru_acc"], "obj")
    for name in lex["names"]:
        GLOSSES[name["even_nom"]] = (name["ru"], "subj")
    for adj in lex["adjectives"]:
        GLOSSES[adj["even"]] = (adj["ru"], "adj")
        ADJ_PL_RU[adj["even"]] = adj["ru_pl"]
    for adv in lex["adverbs"]:
        GLOSSES[adv["even"]] = (adv["ru"], "adv")
    for group in ("verbs_transitive", "verbs_intransitive"):
        for v in lex.get(group, []):
            for form, ru in v["forms"].items():
                GLOSSES[form] = (ru, "verb")

VERB_FIRST_RU = {"быстро"}  # наречия образа действия в русском ставятся перед глаголом

def capitalize_and_period(sent):
    """TODO: capitalize — постобработка готовых предложений генератора."""
    s = sent.strip()[0].upper() + sent.strip()[1:]
    return s + "."

def translate(tokens):
    """Русский подстрочник: SOV эвенского -> SVO русского, слоты по словарю.
    Лицо/число берутся из глоссы глагольной формы, поэтому подлежащее
    любого лица согласуется автоматически."""
    verb = tokens[-1]
    verb_ru = GLOSSES[verb][0]
    subj, obj, advs, adj, subj_pl = [], [], [], None, False
    for t in tokens[:-1]:
        gloss, slot = GLOSSES[t]
        if slot == "subj":
            subj.append(gloss)
            if t in PLURAL_EVEN:
                subj_pl = True
        elif slot == "obj":
            obj.append(gloss)
        elif slot == "adj":
            adj = ADJ_PL_RU.get(t, gloss) if subj_pl else gloss
        else:
            advs.append(gloss)
    subj_ru = " ".join(subj)
    if adj:
        subj_ru = adj.capitalize() + " " + subj_ru
    pre = [g for g in advs if g in VERB_FIRST_RU]
    post = [g for g in advs if g not in VERB_FIRST_RU]
    parts = [p for p in [subj_ru, pre[0] if pre else "", verb_ru,
                         " ".join(obj), " ".join(post).strip()] if p]
    return " ".join(parts)

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 42
    load_lexicon()
    random.seed(seed)
    res = subprocess.run(
        [sys.executable, os.path.join(TOOLS, "ProbabilisticGenerator.py"), GRAM, str(n)],
        capture_output=True, text=True, check=True)
    raw = [l.strip() for l in res.stdout.splitlines() if l.strip()]

    corpus = {"meta": {
        "grammar": "even_v0.1.gram",
        "generator": "JSGFTools ProbabilisticGenerator (GorbachevaTaisia)",
        "pyparsing": "3.3.2",
        "postprocessing": "capitalize + точка (TODO: capitalize из .gram)",
        "translation": "машинный подстрочник по слотам; лицо/число зашиты в глоссы глагольных форм (требует лингвистической выверки)",
        "note": "Грамматически корректные, семантически свободные предложения — по замыслу ablation-эксперимента на псевдоязыке"
    }, "sentences": []}

    for i, sent in enumerate(raw, 1):
        tokens = sent.split()
        ru = translate(tokens)
        corpus["sentences"].append({
            "id": f"v01-{i:04d}",
            "even": capitalize_and_period(sent),
            "ru": ru,
            "tokens": [{"even": t, "ru": GLOSSES[t][0], "slot": GLOSSES[t][1]} for t in tokens]
        })

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)
    print(f"Сгенерировано {len(corpus['sentences'])} предложений -> {OUT}")
    for s in corpus["sentences"][:8]:
        print(f"  {s['even']}  |  {s['ru']}")

if __name__ == "__main__":
    main()
