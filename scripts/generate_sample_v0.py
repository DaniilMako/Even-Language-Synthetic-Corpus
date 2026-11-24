# -*- coding: utf-8 -*-
"""
generate_sample_v0.py — шаг 2 пайплайна:
1) генерирует предложения из even_v0.gram (через ProbabilisticGenerator JSGFTools);
2) выполняет TODO: capitalize — добавляет заглавную букву и точку;
3) строит русские подстрочники по словарю dictionary_v0.json (выравнивание по слотам);
4) сохраняет пробный параллельный корпус в sample_corpus_v0.json.
"""
import json, sys, os, random, subprocess

ROOT = "/home/z/my-project"
TOOLS = os.path.join(ROOT, "tools", "JSGFTools__")
GRAM = os.path.join(ROOT, "download", "even_v0.gram")
DICT = os.path.join(ROOT, "download", "dictionary_v0.json")
OUT = os.path.join(ROOT, "download", "sample_corpus_v0.json")

# --- словарь: форма -> (русская глосса, тип слота) ---
GLOSSES = {}
for cat, items in json.load(open(DICT, encoding="utf-8"))["lexicon"].items():
    for it in items:
        if "even_nom" in it:  # существительное/местоимение/имя
            GLOSSES[it["even_nom"]] = (it["ru"], "subj")
            if "even_acc" in it:
                GLOSSES[it["even_acc"]] = (it.get("ru_acc", it["ru"]), "obj")
        elif "even_acc" in it and "even_nom" not in it:
            GLOSSES[it["even_acc"]] = (it["ru"], "obj")
        elif "even" in it:
            t = "verb" if cat.startswith("verbs") else ("adv" if cat == "adverbs" else "adj")
            GLOSSES[it["even"]] = (it["ru"], t)

VERB_FIRST_RU = {"быстро"}  # наречия образа действия в русском ставятся перед глаголом

def capitalize_and_period(sent):
    """TODO: capitalize — постобработка готовых предложений генератора."""
    s = sent.strip()[0].upper() + sent.strip()[1:]
    return s + "."

def translate(tokens):
    """Русский подстрочник: SOV эвенского -> SVO русского, слоты по словарю."""
    verb = tokens[-1]
    verb_ru = GLOSSES[verb][0]
    rest = tokens[:-1]
    subj, obj, advs, adj = [], [], [], None
    for t in rest:
        gloss, slot = GLOSSES[t]
        if slot == "subj":
            subj.append((t, gloss, slot))
        elif slot == "obj":
            obj.append((t, gloss, slot))
        else:  # adv или adj
            if slot == "adj":
                adj = gloss
            else:
                advs.append((t, gloss, slot))
    # подлежащее с прилагательным: аиӈ оран -> резвый олень (в ном. падеже)
    subj_glosses = [g for _, g, _ in subj]
    subj_ru = (adj.capitalize() + " " + " ".join(subj_glosses)) if adj else " ".join(subj_glosses)
    obj_ru = " ".join(g for _, g, _ in obj).replace(" (ягоды)", "").replace(" (ягода)", "") if obj else ""
    # русский порядок: подлежащее — глагол — дополнение — обстоятельство
    pre = [g for _, g, slot in advs if g in VERB_FIRST_RU]
    post = [g for _, g, slot in advs if g not in VERB_FIRST_RU]
    parts = [p for p in [subj_ru, pre[0] if pre else "", verb_ru, obj_ru, " ".join(post).strip()] if p]
    return " ".join(parts)

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 42
    random.seed(seed)
    res = subprocess.run(
        [sys.executable, os.path.join(TOOLS, "ProbabilisticGenerator.py"), GRAM, str(n)],
        capture_output=True, text=True, check=True)
    raw = [l.strip() for l in res.stdout.splitlines() if l.strip()]

    corpus = {"meta": {
        "grammar": "even_v0.gram",
        "generator": "JSGFTools ProbabilisticGenerator (GorbachevaTaisia)",
        "pyparsing": "2.4.7",
        "postprocessing": "capitalize + точка (TODO: capitalize из .gram)",
        "translation": "машинный подстрочник по слотам (для v0; требует лингвистической выверки)",
        "note": "Грамматически корректные, семантически свободные предложения — по замыслу ablation-эксперимента на псевдоязыке"
    }, "sentences": []}

    for i, sent in enumerate(raw, 1):
        tokens = sent.split()
        ru = translate(tokens)
        corpus["sentences"].append({
            "id": f"v0-{i:04d}",
            "even": capitalize_and_period(sent),
            "ru": ru,
            "tokens": [{"even": t, "ru": GLOSSES[t][0], "slot": GLOSSES[t][1]} for t in tokens]
        })

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)
    print(f"Сгенерировано {len(corpus['sentences'])} предложений -> {OUT}")
    for s in corpus["sentences"][:6]:
        print(f"  {s['even']}  |  {s['ru']}")

if __name__ == "__main__":
    main()
