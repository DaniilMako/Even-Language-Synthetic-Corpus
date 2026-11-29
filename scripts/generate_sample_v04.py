# -*- coding: utf-8 -*-
"""
generate_sample_v04.py — шаг 3 пайплайна «Малоресурсные языки и нейросети»
(версия для грамматики even_v0.4.gram: чанк 5 — 13 падежей Таблицы 32
Бурыкина 2002 + алгоритм гармонии гласных + будущее время -ди-/-дин-).

Отличия от generate_sample_v03.py:
  1. 13 ПАДЕЖЕЙ: <Obj> (вин. п.) и новые <AdvLoc>/<AdvCom>/<AdvDest> —
     падежные обстоятельства (дат., направит., местн., продольный,
     напр.-местн., напр.-прод., отложит., исходн., совместный,
     назначительный). Формы читаются из ["lexicon"]["nouns"][i]
     ["case_forms"] — построены алгоритмом гармонии гласных (см.
     build_dictionary_v04.py). Веса: дат./местн. /1.0/, остальные /0.2/.
  2. БУДУЩЕЕ ВРЕМЯ: формы ["forms_future"]; селекторы времени 1:1:1
     (~33% наст., ~33% прош., ~33% буд.). Реестр FUTURE_FORMS используется
     валидатором долей и проверкой непересечения трёх времён.
  3. Словарь Бурыкина 2002 с восстановленными символами (ө, ӈ, ё, ө̄,
     знак долготы) — глоссы подстрочника падежных форм («в лесу»,
     «с оленем», «из дома» и т. д.) читаются из case_forms[n]["ru"].
  4. ДЕТЕРМИНИЗМ: как в v0.3 — JSGFTools в этом же процессе, random.seed
     один раз до генерации.

================================================================================
README: ЛОКАЛЬНЫЙ ЗАПУСК (входит в even_pipeline_v0.4.zip)
================================================================================
1. СОСТАВ ПАПКИ:

    even_v0.4.gram            грамматика v0.4 (падежи, гармония, будущее время)
    dictionary_v0.4.json      словарь v0.4 (case_forms, forms_future)
    generate_sample_v04.py    этот скрипт
    validate_corpus_v04.py    контроль долей, падежей и целостности корпуса
    count_grammar_capacity.py подсчёт ёмкости (по желанию)
    audit_burykin_2002.md     аудит Бурыкина 2002 — основа v0.4
    JSGFTools__/              генератор предложений (с патчем v0.3)
                              (github.com/GorbachevaTaisia/JSGFTools__, MIT)

2. ТРЕБОВАНИЯ: Python 3.8+ и pyparsing==3.3.2 (для воспроизводимости seed):

       pip install pyparsing==3.3.2

3. КОМАНДА РОВНО НА 10 000 ПРЕДЛОЖЕНИЙ:

       python3 generate_sample_v04.py --n 10000 --seed 42

   Результат: sample_corpus_v0.4.json
   {"meta": {...}, "sentences": [{"id", "even", "ru", "tokens"}...]}.
   В meta пишутся n, seed, версии pyparsing/python, доли времён и падежей.

4. ПРОВЕРКА ПЕРЕД ГЕНЕРАЦИЕЙ (без записи корпуса):

       python3 generate_sample_v04.py --check-only

   Проверяет: покрытие терминалов глоссами, непересечение наст./прош./буд.,
   ёмкость грамматики.

5. КОНТРОЛЬ ГОТОВОГО КОРПУСА:

       python3 validate_corpus_v04.py sample_corpus_v0.4.json

6. ЕСЛИ ЧТО-ТО НЕ ТАК: «нет глоссы для формы ...» — словарь и грамматика
   разошлись по версиям (нужен dictionary_v0.4.json к even_v0.4.gram).
================================================================================
"""
import argparse, json, os, random, re, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def find_file(candidates, what):
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return candidates[0]

def find_dir(candidates, what):
    for c in candidates:
        if c and os.path.isdir(c):
            return c
    return candidates[0]

def default_paths():
    gram = find_file([
        os.path.join(SCRIPT_DIR, "even_v0.4.gram"),
        os.path.join(SCRIPT_DIR, "..", "download", "even_v0.4.gram"),
        "/home/z/my-project/download/even_v0.4.gram",
    ], "грамматика even_v0.4.gram")
    dic = find_file([
        os.path.join(SCRIPT_DIR, "dictionary_v0.4.json"),
        os.path.join(SCRIPT_DIR, "..", "download", "dictionary_v0.4.json"),
        "/home/z/my-project/download/dictionary_v0.4.json",
    ], "словарь dictionary_v0.4.json")
    tools = find_dir([
        os.path.join(SCRIPT_DIR, "JSGFTools__"),
        os.path.join(SCRIPT_DIR, "..", "tools", "JSGFTools__"),
        "/home/z/my-project/tools/JSGFTools__",
    ], "папка генератора JSGFTools__")
    return gram, dic, tools

# ----------------------------------------------------------------------------
# Разбор .gram (веса /N.N/ исключаются из токенов)
# ----------------------------------------------------------------------------
WEIGHT_RE = re.compile(r"/\d+(?:\.\d+)?/")

def strip_comments(text):
    out = []
    for line in text.splitlines():
        s = line.split("//")[0].rstrip()
        if s.strip():
            out.append(s.strip())
    return " ".join(out)

def strip_outer(s):
    """Снимает внешние скобки, охватывающие всё выражение: (A | B) -> A | B."""
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            if ch == "(": depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i != len(s) - 1:
                    ok = False
                    break
        if ok:
            s = s[1:-1].strip()
        else:
            break
    return s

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
    out = [p for p in parts if p]
    # одна «альтернатива» — это внешние скобки вокруг всех альтернатив
    if len(out) == 1:
        stripped = strip_outer(out[0])
        if stripped != out[0]:
            return split_top(stripped, sep)
    return out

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
    return [t for t in toks if not WEIGHT_RE.fullmatch(t)]

def parse_gram(path):
    rules = {}
    text = strip_comments(open(path, encoding="utf-8").read())
    for m in re.finditer(r"<([\w]+)>\s*=\s*(.*?);", text):
        rules[m.group(1)] = [seq_tokens(a) for a in split_top(m.group(2))]
    return rules

def collect_terminals(rules, name, memo=None):
    if memo is None: memo = {}
    if name in memo: return memo[name]
    res = set(); memo[name] = res
    for seq in rules.get(name, []):
        for tok in seq:
            m = re.fullmatch(r"<([\w]+)>", tok)
            if m:
                res |= collect_terminals(rules, m.group(1), memo)
            elif tok.startswith("("):
                for o in split_top(tok[1:-1]):
                    o = o.strip()
                    m2 = re.fullmatch(r"<([\w]+)>", o)
                    if m2:
                        res |= collect_terminals(rules, m2.group(1), memo)
                    else:
                        res.add(o)
            else:
                res.add(tok)
    return res

def capacity(rules):
    def cnt(name, memo):
        if name in memo: return memo[name]
        total = 0
        for seq in rules[name]:
            prod = 1
            for tok in seq:
                m = re.fullmatch(r"<([\w]+)>", tok)
                if m: prod *= cnt(m.group(1), memo)
                elif tok.startswith("("):
                    prod *= sum(
                        cnt(m2.group(1), memo) if (m2 := re.fullmatch(r"<([\w]+)>", o.strip()))
                        else 1
                        for o in split_top(tok[1:-1]))
            total += prod
        memo[name] = total
        return total
    return cnt("S", {})

# ----------------------------------------------------------------------------
# Лексикон и глоссы
# ----------------------------------------------------------------------------
GLOSSES = {}          # форма -> (русская глосса, слот)
PLURAL_EVEN = set()
ADJ_PL_RU = {}
POSS_PRON_GLOSS = {}
NOUN_POSS_FORMS = set()
NOUN_POSS_META = {}
ACC_FORMS = set()
PERSONAL_GLOSS = {}
PAST_FORMS = set()    # формы прошедшего времени
PRES_FORMS = set()    # формы наст.-буд. времени
FUTURE_FORMS = set()  # формы будущего времени (v0.4)
CASE_FORM_META = {}   # падежная форма -> (even-им.п., падеж, ru-глосса)

RU_POSS = {
    "мин": {"м": "мой", "ж": "моя", "с": "моё"},
    "хин": {"м": "твой", "ж": "твоя", "с": "твоё"},
    "ноӈан": {"м": "его", "ж": "его", "с": "его"},
    "мун": {"м": "наш", "ж": "наша", "с": "наше"},
    "мут": {"м": "наш", "ж": "наша", "с": "наше"},
    "хун": {"м": "ваш", "ж": "ваша", "с": "ваше"},
    "ноӈартан": {"м": "их", "ж": "их", "с": "их"},
}

PERSON_KEYS = ["1sg", "2sg", "3sg", "1pl_bu", "1pl_mut", "2pl", "3pl"]
PERSON_FORMS = {k: set() for k in PERSON_KEYS}

def load_lexicon(dict_path, rules):
    global PAST_FORMS, PRES_FORMS, FUTURE_FORMS
    lex = json.load(open(dict_path, encoding="utf-8"))["lexicon"]
    for noun in lex["nouns"]:
        GLOSSES[noun["even_nom"]] = (noun["ru"], "subj")
        if noun.get("even_acc"):
            GLOSSES[noun["even_acc"]] = (noun.get("ru_acc", noun["ru"]), "obj")
            ACC_FORMS.add(noun["even_acc"])
        if noun.get("even_nom_pl"):
            GLOSSES[noun["even_nom_pl"]] = (noun["ru_pl"], "subj")
            PLURAL_EVEN.add(noun["even_nom_pl"])
        if noun.get("even_acc_pl"):
            GLOSSES[noun["even_acc_pl"]] = (noun["ru_acc_pl"], "obj")
            ACC_FORMS.add(noun["even_acc_pl"])
        for pron, form in noun.get("poss_forms", {}).items():
            NOUN_POSS_FORMS.add(form)
            GLOSSES.setdefault(form, (noun["ru"], "possnoun"))
            NOUN_POSS_META[form] = (noun["ru"], noun.get("g_ru", "м"))
        # v0.4: падежные формы модельных существительных (слот «обстоятельство»)
        for case_key, cf in (noun.get("case_forms") or {}).items():
            if case_key in ("nom",):
                continue
            GLOSSES[cf["even"]] = (cf["ru"], "obj" if case_key == "acc" else "adv")
            CASE_FORM_META[cf["even"]] = (noun["even_nom"], case_key, cf["ru"])
    for p in lex["pronouns"]:
        PERSONAL_GLOSS[p["even_nom"]] = p["ru"]
        GLOSSES[p["even_nom"]] = (p["ru"], "subj")
        for f in p.get("even_acc_list", []):
            GLOSSES[f] = (p["ru_acc"], "obj")
            ACC_FORMS.add(f)
    for p in lex["possessive_pronouns"]:
        POSS_PRON_GLOSS[p["even"]] = p["ru"]
        GLOSSES.setdefault(p["even"], (p["ru"], "posspron"))
    for name in lex["names"]:
        GLOSSES[name["even_nom"]] = (name["ru"], "subj")
    for adj in lex["adjectives"]:
        GLOSSES[adj["even"]] = (adj["ru"], "adj")
        ADJ_PL_RU[adj["even"]] = adj["ru_pl"]
    for adv in lex["adverbs"]:
        GLOSSES[adv["even"]] = (adv["ru"], "adv")
    for group in ("verbs_transitive", "verbs_intransitive"):
        for v in lex.get(group, []):
            for form, ru in v.get("forms", {}).items():
                GLOSSES[form] = (ru, "verb")
            for form, ru in v.get("forms_past", {}).items():
                GLOSSES[form] = (ru, "verb")
            # v0.4: формы будущего времени
            for form, ru in v.get("forms_future", {}).items():
                GLOSSES[form] = (ru, "verb")
    # Лица сказуемого — из правил грамматики (селекторы PredTrans*/PredIntrans*);
    # время — из подправил <...Pres*>/<...Past*>/<...Fut*>.
    suffix_map = {"1sg": "1sg", "2sg": "2sg", "3sg": "3sg", "Bu": "1pl_bu",
                  "Mut": "1pl_mut", "2pl": "2pl", "3pl": "3pl"}
    for rule_name in rules:
        m = re.fullmatch(r"Pred(?:Trans|Intrans)(\w+)", rule_name)
        if m and m.group(1) in suffix_map:
            PERSON_FORMS[suffix_map[m.group(1)]] |= collect_terminals(rules, rule_name)
        m = re.fullmatch(r"Pred(?:Trans|Intrans)Past(\w+)", rule_name)
        if m:
            PAST_FORMS |= collect_terminals(rules, rule_name)
        m = re.fullmatch(r"Pred(?:Trans|Intrans)Pres(\w+)", rule_name)
        if m:
            PRES_FORMS |= collect_terminals(rules, rule_name)
        # v0.4: блоки будущего времени
        m = re.fullmatch(r"Pred(?:Trans|Intrans)Fut(\w+)", rule_name)
        if m:
            FUTURE_FORMS |= collect_terminals(rules, rule_name)

# Наречия, которые в русском подстрочнике ставятся ПЕРЕД сказуемым:
# образа действия (хинмач), времени (v0.3) и эчин «так» (v0.4, Бурыкин).
# Наречия направления (дюлай «домой») и падежные обстоятельства («в лесу»,
# «с оленем», «из дома») — после глагола (естественный порядок русского).
VERB_FIRST_RU = {"быстро", "утром", "днём", "вечером", "ночью",
                 "вчера", "сейчас", "тогда", "так"}

def ru_cap(s):
    return s[0].upper() + s[1:] if s else s

def capitalize_and_period(sent):
    s = sent.strip()
    return s[0].upper() + s[1:] + "."

def translate(tokens):
    """Русский подстрочник: SOV эвенского -> SVO русского.

    v0.4: падежные обстоятельства (слот adv) после сказуемого («Мико
    пришёл с оленем»), время глагола несут глоссы форм наст./прош./буд.
    """
    verb = tokens[-1]
    verb_ru = GLOSSES[verb][0]
    person = next((p for p in PERSON_KEYS if verb in PERSON_FORMS[p]), "3sg")
    is_trans = _is_trans(verb)
    toks = tokens[:-1]
    subj, obj, advs, adj = [], [], [], None
    i = 0
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if t in POSS_PRON_GLOSS and nxt is not None and nxt in NOUN_POSS_FORMS:
            poss_ok = (person == "3sg")
            personal_ok = t in PERSONAL_GLOSS and (
                (t == "ноӈан" and person == "3sg") or
                (t == "мут" and person == "1pl_mut") or
                (t == "ноӈартан" and person == "3pl"))
            poss_forced = (nxt not in ACC_FORMS) or (not is_trans)
            if poss_ok and (poss_forced or not personal_ok):
                subj.append(RU_POSS[t][NOUN_POSS_META[nxt][1]])
                subj.append(NOUN_POSS_META[nxt][0])
                i += 2
                continue
            if personal_ok:
                subj.append(PERSONAL_GLOSS.get(t, GLOSSES[t][0]))
                i += 1
                continue
            subj.append(RU_POSS[t][NOUN_POSS_META[nxt][1]])
            subj.append(NOUN_POSS_META[nxt][0])
            i += 2
            continue
        gloss, slot = GLOSSES[t]
        if slot == "adj":
            ru = ADJ_PL_RU.get(t, gloss) if (nxt is not None and nxt in PLURAL_EVEN) else gloss
            adj = ru
        elif slot == "subj" or slot == "possnoun" or slot == "posspron":
            subj.append(gloss)
        elif slot == "obj":
            obj.append(gloss)
        else:
            advs.append(gloss)
        i += 1
    subj_ru = " ".join(subj)
    if adj:
        subj_ru = adj.capitalize() + " " + subj_ru
    pre = [g for g in advs if g in VERB_FIRST_RU]
    post = [g for g in advs if g not in VERB_FIRST_RU]
    parts = [p for p in [subj_ru, pre[0] if pre else "", verb_ru,
                         " ".join(obj), " ".join(post).strip()] if p]
    return " ".join(parts)

_TRANS_FORMS = set()

def _is_trans(verb):
    return verb in _TRANS_FORMS

# ----------------------------------------------------------------------------
# Генерация: JSGFTools ProbabilisticGenerator в этом же процессе
# ----------------------------------------------------------------------------
def generate_raw(grammar_path, tools_dir, n, seed, unique, log_every=1000):
    sys.path.insert(0, tools_dir)
    import JSGFParser as parser            # noqa: E402
    import ProbabilisticGenerator as pg    # noqa: E402
    import JSGFGrammar as gram_mod         # noqa: E402

    random.seed(seed)  # ЕДИНСТВЕННЫЙ seed на весь прогон — детерминизм
    with open(grammar_path, encoding="utf-8") as fs:
        grammar_obj = parser.getGrammarObject(fs)
    pg.grammar = grammar_obj
    if len(grammar_obj.publicRules) != 1:
        start = gram_mod.Disjunction([r.rhs for r in grammar_obj.publicRules])
    else:
        start = grammar_obj.publicRules[0].rhs

    out, seen = [], set()
    max_attempts = (n * 40 if unique else n) + 100
    attempts = 0
    while len(out) < n and attempts < max_attempts:
        attempts += 1
        s = pg.processRHS(start).strip()
        if not s:
            continue
        if unique and s in seen:
            continue
        if unique:
            seen.add(s)
        out.append(s)
        if len(out) % log_every == 0:
            print(f"  [{len(out)}/{n}] предложений сгенерировано", file=sys.stderr)
    if len(out) < n:
        print(f"  ВНИМАНИЕ: получено {len(out)} из {n} (исчерпана ёмкость грамматики?)",
              file=sys.stderr)
    return out, attempts

# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Генерация синтетического корпуса эвенского языка v0.4 "
                    "(грамматика even_v0.4.gram + JSGFTools: 13 падежей "
                    "Таблицы 32 Бурыкина с алгоритмом гармонии гласных, "
                    "будущее время -ди-/-дин-, веса падежей, seed-детерминизм, "
                    "русский подстрочник SOV->SVO). Для корпуса на 10000 "
                    "предложений: python3 generate_sample_v04.py --n 10000 --seed 42")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--grammar", default=None)
    ap.add_argument("--dict", dest="dict_path", default=None)
    ap.add_argument("--out", default="/home/z/my-project/download/sample_corpus_v0.4.json")
    ap.add_argument("--tools-dir", default=None)
    ap.add_argument("--unique", action="store_true")
    ap.add_argument("--compact", action="store_true")
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()

    gram_path, dict_def, tools_def = default_paths()
    gram_path = args.grammar or gram_path
    dict_path = args.dict_path or dict_def
    tools_dir = args.tools_dir or tools_def

    rules = parse_gram(gram_path)
    load_lexicon(dict_path, rules)
    lex = json.load(open(dict_path, encoding="utf-8"))["lexicon"]
    for v in lex["verbs_transitive"]:
        _TRANS_FORMS.update(v.get("forms", {}).keys())
        _TRANS_FORMS.update(v.get("forms_past", {}).keys())
        _TRANS_FORMS.update(v.get("forms_future", {}).keys())

    # --- проверка покрытия: каждый терминал грамматики должен иметь глоссу
    terminals = collect_terminals(rules, "S")
    missing = sorted(t for t in terminals if t not in GLOSSES)
    if missing:
        print("ОШИБКА: в словаре нет глосс для форм грамматики:")
        for t in missing:
            print("   ", t)
        sys.exit(2)
    print(f"Покрытие: все {len(terminals)} терминалов грамматики имеют глоссы.",
          file=sys.stderr)
    cap = capacity(rules)
    print(f"Ёмкость грамматики: {cap} различных предложений.", file=sys.stderr)

    # --- v0.4: формы трёх времён не должны пересекаться
    for a, b_, nm in ((PAST_FORMS, PRES_FORMS, "наст./прош."),
                      (PAST_FORMS, FUTURE_FORMS, "прош./буд."),
                      (PRES_FORMS, FUTURE_FORMS, "наст./буд.")):
        clash = sorted(a & b_)
        if clash:
            print(f"ОШИБКА: пересечение форм {nm}:")
            for t in clash:
                print("   ", t)
            sys.exit(3)
    print(f"Времена: наст.-буд. {len(PRES_FORMS)} форм, прош. {len(PAST_FORMS)}, "
          f"буд. {len(FUTURE_FORMS)}; пересечений нет.", file=sys.stderr)
    in_pred = set().union(*PERSON_FORMS.values()) if PERSON_FORMS else set()
    unclassified = sorted(in_pred - PAST_FORMS - PRES_FORMS - FUTURE_FORMS)
    if unclassified:
        print(f"Вне временных блоков (аттестованные носители): {unclassified}",
              file=sys.stderr)

    # --- v0.4: падежные формы в грамматике
    case_stats = {}
    for name in rules:
        m = re.fullmatch(r"Case(\w+)", name)
        if m:
            case_stats[m.group(1)] = collect_terminals(rules, name)
    n_case_forms = sum(len(v) for v in case_stats.values())
    print(f"Падежные формы в <Case*>: {n_case_forms} "
          f"({', '.join(f'{k}:{len(v)}' for k, v in case_stats.items())})",
          file=sys.stderr)

    if args.check_only:
        print("Проверка пройдена, генерация не запускалась (--check-only).")
        return

    print(f"Генерация: n={args.n}, seed={args.seed}, "
          f"грамматика={os.path.basename(gram_path)}, "
          f"словарь={os.path.basename(dict_path)}", file=sys.stderr)
    raw, attempts = generate_raw(gram_path, tools_dir, args.n, args.seed, args.unique)

    sentences = []
    for i, sent in enumerate(raw, 1):
        tokens = sent.split()
        sentences.append({
            "id": f"v04-{i:05d}",
            "even": capitalize_and_period(sent),
            "ru": ru_cap(translate(tokens)),
            "tokens": [{"even": t, "ru": GLOSSES[t][0], "slot": GLOSSES[t][1]}
                       for t in tokens],
        })

    # --- фактические доли конструкций в корпусе
    n_past = sum(1 for s in sentences
                 if s["tokens"] and s["tokens"][-1]["even"] in PAST_FORMS)
    n_fut = sum(1 for s in sentences
                if s["tokens"] and s["tokens"][-1]["even"] in FUTURE_FORMS)
    n_pres = sum(1 for s in sentences
                 if s["tokens"] and s["tokens"][-1]["even"] in PRES_FORMS)
    POSS_PRONS = set(POSS_PRON_GLOSS)
    n_poss = sum(1 for s in sentences
                 for i in range(len(s["tokens"]) - 1)
                 if s["tokens"][i]["even"] in POSS_PRONS
                 and s["tokens"][i + 1]["even"] in NOUN_POSS_FORMS)
    all_case_forms = set().union(*case_stats.values()) if case_stats else set()
    n_case = sum(1 for s in sentences
                 if any(t["even"] in all_case_forms for t in s["tokens"]))
    case_counts = {}
    for s in sentences:
        for t in s["tokens"]:
            if t["even"] in CASE_FORM_META:
                key = CASE_FORM_META[t["even"]][1]
                case_counts[key] = case_counts.get(key, 0) + 1

    print(f"Доля прош. времени: {n_past/len(sentences):.1%}", file=sys.stderr)
    print(f"Доля буд. времени:  {n_fut/len(sentences):.1%}", file=sys.stderr)
    print(f"Доля наст.-буд.:    {n_pres/len(sentences):.1%}", file=sys.stderr)
    print(f"Доля притяжательных ИГ: {n_poss/len(sentences):.1%} (цель 8-12%)",
          file=sys.stderr)
    print(f"Предложения с падежными обстоятельствами: {n_case/len(sentences):.1%}",
          file=sys.stderr)
    CASE_RU = {"Dat": "дат.", "Dir": "напр.", "Loc": "местн.", "Prodl": "прод.",
               "DirLoc": "напр.-м.", "DirProdl": "напр.-пр.", "Abl": "отлож.",
               "Orig": "исходн.", "Com": "совместн.", "Dest": "на знач."}
    for k in sorted(case_counts, key=lambda k: -case_counts[k]):
        print(f"   {CASE_RU.get(k, k):<10} {case_counts[k]:>5} употреблений",
              file=sys.stderr)

    try:
        import pyparsing
        pyparsing_version = pyparsing.__version__
    except Exception:
        pyparsing_version = "unknown"

    corpus = {"meta": {
        "language": "even (эвенский, камчатская норма письма)",
        "version": "0.4",
        "grammar": os.path.basename(gram_path),
        "dictionary": os.path.basename(dict_path),
        "generator": "JSGFTools ProbabilisticGenerator "
                     "(github.com/GorbachevaTaisia/JSGFTools__, MIT; "
                     "патч v0.3: JSGFParser.py стр. 103 удалена, см. README)",
        "pyparsing": pyparsing_version,
        "python": sys.version.split()[0],
        "n_requested": args.n,
        "n_generated": len(sentences),
        "unique_only": args.unique,
        "attempts": attempts,
        "seed": args.seed,
        "grammar_capacity": cap,
        "weighted_grammar": True,
        "weights": {
            "tense": "<PredTrans*|PredIntrans*> = /1.0/ <...Pres> | /1.0/ "
                     "<...Past> | /1.0/ <...Fut> (~33% на каждое время)",
            "cases": "<AdvLoc>: дат. /1.0/, местн. /1.0/, напр./прод./"
                     "напр.-м./напр.-пр./отлож./исходн. /0.2/; "
                     "<AdvCom> (совместный) /0.2/; <AdvDest> (назначительный) "
                     "— rare-шаблон",
            "possessive": "<Subj3sg>: /28.0/ <PossNP> из суммы весов 40; "
                          "P = 4/28 x 28/40 = 0.10 (~10% PossNP)",
        },
        "harmony": "алгоритм гармонии гласных: выбор варианта падежного "
                   "суффикса (-ла/-лэ, -дула/-дулэ, -таки/-тэки, -кла/-клэ, "
                   "-акла/-экла, -акли/-экли, -га/-гэ) по последней гласной "
                   "основы; распределение алломорфов — Таблица 33 Бурыкина; "
                   "см. meta словаря (note_harmony)",
        "shares_measured": {
            "past_tense": round(n_past / len(sentences), 4),
            "future_tense": round(n_fut / len(sentences), 4),
            "present_tense": round(n_pres / len(sentences), 4),
            "possessive_np": round(n_poss / len(sentences), 4),
            "case_adverbials": round(n_case / len(sentences), 4),
            "case_token_counts": case_counts,
        },
        "postprocessing": "capitalize + точка; наречия времени и эчин в "
                          "подстрочнике перед сказуемым; направление и "
                          "падежные обстоятельства — после",
        "translation": "машинный подстрочник по слотам, SOV->SVO; лицо/число/"
                       "время зашиты в глоссы глагольных форм; формы прош. "
                       "времени в мужском роде (род не моделируется); "
                       "падежные обстоятельства («в лесу», «с оленем», "
                       "«из дома») — из case_forms словаря",
        "note": "Грамматически корректные, семантически свободные предложения — "
                "по замыслу ablation-эксперимента на псевдоязыке"
    }, "sentences": sentences}

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False,
                  indent=None if args.compact else 2)
    size_mb = os.path.getsize(args.out) / 1e6
    print(f"Готово: {len(sentences)} предложений -> {args.out} ({size_mb:.1f} МБ)",
          file=sys.stderr)
    for s in sentences[:10]:
        print(f"  {s['even']}  |  {s['ru']}")

if __name__ == "__main__":
    main()
