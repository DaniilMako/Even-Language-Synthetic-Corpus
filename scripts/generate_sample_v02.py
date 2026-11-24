# -*- coding: utf-8 -*-
"""
generate_sample_v02.py — шаг 3 пайплайна «Малоресурсные языки и нейросети»
(версия для грамматики even_v0.2.gram: чанк 3 — лично-притяжательное
склонение существительных + расширенный словарь).

Отличия от generate_sample_v01.py:
  1. Поддержка притяжательных конструкций <PossNP> (мин орму «мой олень»,
     хин дюс «твой дом», ...): краткие притяжательные местоимения из
     dictionary_v0.2.json ["lexicon"]["possessive_pronouns"], притяжательные
     формы существительных — из ["lexicon"]["nouns"][i]["poss_forms"].
  2. Разрешение омонимии «ноӈан/мут/ноӈартан + форма» (личное местоимение
     или притяжательное): решение по лицу сказуемого и переходности —
     см. translate() и примечание в meta корпуса.
  3. ДЕТЕРМИНИЗМ: генератор JSGFTools запускается в этом же процессе
     (import), random.seed ставится один раз до генерации — корпус
     полностью воспроизводим при фиксированном seed (в v0.1 генератор
     работал в дочернем процессе и seed туда не передавался).
  4. ПРОВЕРКА ПОКРЫТИЯ: перед генерацией все терминалы грамматики
     сверяются со словарём — локальный запуск падает сразу с понятным
     списком недостающих глосс, а не KeyError на 7000-м предложении.
  5. TODO: capitalize — заглавная буква и точка (как в v0/v0.1).

================================================================================
README: ЛОКАЛЬНЫЙ ЗАПУСК (перенос генерации корпуса на локальный компьютер)
================================================================================
1. СОСТАВ ПАПКИ. Положите всё в один каталог (такой_layout входит в ZIP-архив
   even_pipeline_v0.2.zip):

       even_v0.2.gram            грамматика v0.2
       dictionary_v0.2.json      словарь v0.2
       generate_sample_v02.py    этот скрипт
       count_grammar_capacity.py подсчёт ёмкости грамматики (по желанию)
       JSGFTools__/              генератор предложений
                                 (github.com/GorbachevaTaisia/JSGFTools__, MIT;
                                 достаточно 4 файлов: JSGFParser.py,
                                 JSGFGrammar.py, ProbabilisticGenerator.py,
                                 DeterministicGenerator.py)

2. ТРЕБОВАНИЯ: Python 3.8+ и pyparsing. В песочнице корпус v0.1 собирался
   с pyparsing 3.3.2 — для воспроизводимости seed рекомендуем ту же версию:

       pip install pyparsing==3.3.2

3. КОМАНДА РОВНО НА 10 000 ПРЕДЛОЖЕНИЙ С ФИКСИРОВАННЫМ SEED:

       python3 generate_sample_v02.py --n 10000 --seed 42

   Результат: файл sample_corpus_v0.2.json в текущем каталоге —
   JSON {"meta": {...}, "sentences": [{"id", "even", "ru", "tokens"}...]}.
   В meta записываются n, seed, версия pyparsing и python — по ним корпус
   воспроизводим побитово (при той же версии pyparsing).

   Прогресс печатается в stderr каждые 1000 предложений.
   Ожидаемое время на обычном ноутбуке: около минуты (генератор O(n)),
   файл JSON ~12-15 МБ.

4. ПОЛНЫЙ СПИСОК АРГУМЕНТОВ (python3 generate_sample_v02.py --help):

       --n N            сколько предложений сгенерировать (по умолчанию 10000)
       --seed S         seed генератора случайных чисел (по умолчанию 42)
       --grammar FILE   путь к even_v0.2.gram (по умолчанию — поиск рядом
                        со скриптом и в ../download/)
       --dict FILE      путь к dictionary_v0.2.json (аналогично)
       --out FILE       имя результата (по умолчанию sample_corpus_v0.2.json)
       --tools-dir DIR  путь к папке JSGFTools__ (поиск рядом со скриптом,
                        в ../tools/JSGFTools__)
       --unique         отбрасывать повторы, добирая до N уникальных
                        (ёмкость грамматики 148026, при 10000 повторы редки:
                        ~300 шт., поэтому по умолчанию выключено)
       --compact        писать JSON без отступов (файл втрое меньше)
       --check-only     только проверка покрытия грамматики словарём,
                        без генерации

5. ПРОВЕРКА РЕЗУЛЬТАТА: в meta должно быть "n_generated": 10000 и
   "seed": 42; sentences — ровно 10000 объектов. Быстрый осмотр:

       python3 -c "import json; d=json.load(open('sample_corpus_v0.2.json')); \
print(len(d['sentences'])); [print(s['even'],'|',s['ru']) for s in d['sentences'][:10]]"

6. ЕСЛИ ЧТО-ТО НЕ ТАК: "ModuleNotFoundError: JSGFParser" — неверно указан
   --tools-dir; "ModuleNotFoundError: pyparsing" — pip install pyparsing;
   сообщение "нет глоссы для формы ..." — словарь и грамматика разошлись
   по версиям (словарь должен быть v0.2 к грамматике v0.2).
================================================================================
"""
import argparse, json, os, random, re, sys

# ----------------------------------------------------------------------------
# Поиск файлов: рядом со скриптом, в ../download и ../tools (работает и в
# песочнице, и в локальной папке из ZIP-архива).
# ----------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def find_file(candidates, what):
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return candidates[0]  # для понятного сообщения об ошибке

def find_dir(candidates, what):
    for c in candidates:
        if c and os.path.isdir(c):
            return c
    return candidates[0]

def default_paths():
    gram = find_file([
        os.path.join(SCRIPT_DIR, "even_v0.2.gram"),
        os.path.join(SCRIPT_DIR, "..", "download", "even_v0.2.gram"),
        "/home/z/my-project/download/even_v0.2.gram",
    ], "грамматика even_v0.2.gram")
    dic = find_file([
        os.path.join(SCRIPT_DIR, "dictionary_v0.2.json"),
        os.path.join(SCRIPT_DIR, "..", "download", "dictionary_v0.2.json"),
        "/home/z/my-project/download/dictionary_v0.2.json",
    ], "словарь dictionary_v0.2.json")
    tools = find_dir([
        os.path.join(SCRIPT_DIR, "JSGFTools__"),
        os.path.join(SCRIPT_DIR, "..", "tools", "JSGFTools__"),
        "/home/z/my-project/tools/JSGFTools__",
    ], "папка генератора JSGFTools__")
    return gram, dic, tools

# ----------------------------------------------------------------------------
# Разбор .gram (тот же алгоритм, что в count_grammar_capacity.py):
# нужен для (а) проверки покрытия словарём, (б) определения лица сказуемого.
# ----------------------------------------------------------------------------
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
        rules[m.group(1)] = [seq_tokens(a) for a in split_top(m.group(2))]
    return rules

def collect_terminals(rules, name, memo=None):
    """Все терминальные (лексические) токены, входящие в правило <name>."""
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
    """Число различных предложений грамматики (без рекурсии)."""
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
PLURAL_EVEN = set()   # эвенские формы мн. ч. существительных (им. п.)
ADJ_PL_RU = {}        # прилагательное -> русская глосса мн. ч.
POSS_PRON_GLOSS = {}  # притяжательное местоимение -> «мой», «твой», ...
NOUN_POSS_FORMS = set()  # притяжательные формы существительных
NOUN_POSS_META = {}   # притяж. форма -> (номинатив перевода, род рус. слова)
ACC_FORMS = set()     # формы, способные стоять в позиции прямого дополнения
PERSONAL_GLOSS = {}   # личное местоимение -> «я», «ты», ...

# Русские притяжательные местоимения согласуются с родом русского перевода
# существительного (в эвенском рода нет): мин книгав -> моя книга.
# мун и мут оба переводятся наш/наша/наше (как бу/мут -> мы в v0.1):
# различие исключительности сохраняется в эвенской стороне корпуса.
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
PERSON_FORMS = {k: set() for k in PERSON_KEYS}  # лицо -> формы глагола

def load_lexicon(dict_path, rules):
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
            # притяжательная форма глоссируется номинативом предмета:
            # мин орму -> «мой олень»
            # глоссу вин. п. (если форма омонимична, как книгав/куӈав/
            # тэвтэв/туркив) не перезаписываем: прочтение выбирается
            # по контексту в translate()
            GLOSSES.setdefault(form, (noun["ru"], "possnoun"))
            NOUN_POSS_META[form] = (noun["ru"], noun.get("g_ru", "м"))
    for p in lex["pronouns"]:
        PERSONAL_GLOSS[p["even_nom"]] = p["ru"]
        GLOSSES[p["even_nom"]] = (p["ru"], "subj")
        for f in p.get("even_acc_list", []):
            GLOSSES[f] = (p["ru_acc"], "obj")
            ACC_FORMS.add(f)
    for p in lex["possessive_pronouns"]:
        POSS_PRON_GLOSS[p["even"]] = p["ru"]
        # хин/мун/хун не имеют личных номинативов — даём им притяжательную
        # глоссу; омонимичные личные формы (мин/ноӈан/мут/ноӈартан) не
        # перезаписываем: их прочтение выбирается по контексту в translate()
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
            for form, ru in v["forms"].items():
                GLOSSES[form] = (ru, "verb")
    # Лица сказуемого — из правил грамматики (PredTrans*/PredIntrans*):
    suffix_map = {"1sg": "1sg", "2sg": "2sg", "3sg": "3sg", "Bu": "1pl_bu",
                  "Mut": "1pl_mut", "2pl": "2pl", "3pl": "3pl"}
    for rule_name in rules:
        m = re.fullmatch(r"Pred(?:Trans|Intrans)(\w+)", rule_name)
        if m and m.group(1) in suffix_map:
            PERSON_FORMS[suffix_map[m.group(1)]] |= collect_terminals(rules, rule_name)

VERB_FIRST_RU = {"быстро"}  # наречия образа действия в русском — перед глаголом

def ru_cap(s):
    # заглавная буква русской строки подстрочника
    return s[0].upper() + s[1:] if s else s

def capitalize_and_period(sent):
    """TODO: capitalize — постобработка готовых предложений генератора."""
    s = sent.strip()
    return s[0].upper() + s[1:] + "."

def translate(tokens):
    """Русский подстрочник: SOV эвенского -> SVO русского.

    Притяжательные конструкции <PossNP> (притяжательное местоимение +
    притяжательная форма существительного) разрешаются так:
      - если форма существительного НЕ встречается в позиции дополнения
        (вин. п.) — притяжательное прочтение единственно возможное;
      - если сказуемое непереходное — тоже (у непереходного нет объекта);
      - если лицо сказуемого не 3-е ед. — PossNP грамматически невозможен
        (он всегда подлежащее 3 л. ед. ч.), читаем лично;
      - иначе (переходное сказуемое 3 л. ед. ч. и форма омонимична вин. п.:
        куӈав/книгав/тэвтэв/туркив) прочтения неразличимы на уровне токенов;
        для корпуса выбираем детерминированно ЛИЧНОЕ прочтение
        («он берёт ребёнка»), оно фиксируется в meta корпуса.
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
        # --- притяжательная конструкция: POSS_PRON + poss-форма существительного
        if t in POSS_PRON_GLOSS and nxt is not None and nxt in NOUN_POSS_FORMS:
            poss_ok = (person == "3sg")           # PossNP — подлежащее 3 л. ед. ч.
            personal_ok = t in PERSONAL_GLOSS and (
                (t == "ноӈан" and person == "3sg") or
                (t == "мут" and person == "1pl_mut") or
                (t == "ноӈартан" and person == "3pl"))
            poss_forced = (nxt not in ACC_FORMS) or (not is_trans)
            if poss_ok and (poss_forced or not personal_ok):
                subj.append(RU_POSS[t][NOUN_POSS_META[nxt][1]])   # «мой/твой/его/...»
                subj.append(NOUN_POSS_META[nxt][0])      # номинатив предмета
                i += 2
                continue
            if personal_ok:
                subj.append(PERSONAL_GLOSS.get(t, GLOSSES[t][0]))
                i += 1
                continue
            # грамматически невозможных сочетаний генератор не даёт;
            # на всякий случай — притяжательное прочтение
            subj.append(RU_POSS[t][NOUN_POSS_META[nxt][1]])
            subj.append(NOUN_POSS_META[nxt][0])
            i += 2
            continue
        gloss, slot = GLOSSES[t]
        if slot == "adj":
            # прилагательное всегда в составе подлежащего, стоит перед
            # определяемым; по числу не согласуется, но в русском подстрочнике
            # согласуем с формой мн. ч. следующего существительного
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

# Реестр переходных глаголов для disambiguation: формы переходных глаголов
# из словаря (verbs_transitive) — заполняется в load_lexicon.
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
    pg.grammar = grammar_obj               # processNonTerminal читает глобальную grammar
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
        description="Генерация синтетического корпуса эвенского языка v0.2 "
                    "(грамматика even_v0.2.gram + JSGFTools, seed-детерминизм, "
                    "русский подстрочник SOV->SVO, притяжательные конструкции). "
                    "Для корпуса на 10000 предложений: "
                    "python3 generate_sample_v02.py --n 10000 --seed 42")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--grammar", default=None)
    ap.add_argument("--dict", dest="dict_path", default=None)
    ap.add_argument("--out", default="sample_corpus_v0.2.json")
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
    # переходные формы — из словаря verbs_transitive
    lex = json.load(open(dict_path, encoding="utf-8"))["lexicon"]
    for v in lex["verbs_transitive"]:
        _TRANS_FORMS.update(v["forms"].keys())

    # --- проверка покрытия: каждый терминал грамматики должен иметь глоссу
    missing = sorted(t for t in collect_terminals(rules, "S") if t not in GLOSSES)
    if missing:
        print("ОШИБКА: в словаре нет глосс для форм грамматики:")
        for t in missing:
            print("   ", t)
        sys.exit(2)
    print(f"Покрытие: все {len(collect_terminals(rules, 'S'))} терминалов "
          f"грамматики имеют глоссы.", file=sys.stderr)
    cap = capacity(rules)
    print(f"Ёмкость грамматики: {cap} различных предложений.", file=sys.stderr)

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
            "id": f"v02-{i:05d}",
            "even": capitalize_and_period(sent),
            "ru": ru_cap(translate(tokens)),
            "tokens": [{"even": t, "ru": GLOSSES[t][0], "slot": GLOSSES[t][1]}
                       for t in tokens],
        })

    try:
        import pyparsing
        pyparsing_version = pyparsing.__version__
    except Exception:
        pyparsing_version = "unknown"

    corpus = {"meta": {
        "language": "even (эвенский, камчатская норма письма)",
        "grammar": os.path.basename(gram_path),
        "dictionary": os.path.basename(dict_path),
        "generator": "JSGFTools ProbabilisticGenerator "
                     "(github.com/GorbachevaTaisia/JSGFTools__, MIT)",
        "pyparsing": pyparsing_version,
        "python": sys.version.split()[0],
        "n_requested": args.n,
        "n_generated": len(sentences),
        "unique_only": args.unique,
        "attempts": attempts,
        "seed": args.seed,
        "grammar_capacity": cap,
        "postprocessing": "capitalize + точка (TODO: capitalize из .gram)",
        "translation": "машинный подстрочник по слотам, SOV->SVO; лицо/число "
                       "зашиты в глоссы глагольных форм; притяжательные "
                       "конструкции разрешаются по лицу сказуемого и "
                       "переходности; при неразличимой омонимии "
                       "(переходное 3 л. ед. ч. + форма омонимична вин. п.) "
                       "выбирается личное прочтение — требует лингвистической "
                       "выверки",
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
