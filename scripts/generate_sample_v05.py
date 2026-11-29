# -*- coding: utf-8 -*-
"""
generate_sample_v05.py — шаг 3 пайплайна «Малоресурсные языки и нейросети»
(версия для грамматики even_v0.5.gram: «Финальный аккорд морфологии» —
творительный падеж (-ч), косвенные падежи мн. ч. (дат., местн.),
числительные дө̄р «два», илан «три»).

Отличия от generate_sample_v04.py:
  1. ЧИСЛИТЕЛЬНЫЕ: <NumNP> = <Numeral> <NounNom> (дө̄р/илан + существительное
     в ед. ч., эвенская норма). Слоты: подлежащее 3 л. ед. (/8.0/ из суммы 48)
     и дополнение (<Obj>: /0.5/ из суммы 2.5). Подстрочник ИГ с числительным —
     русская форма счёта (ru_count словаря): «два оленя», «три дома», для
     ж. р. «две» (две сети, две земли). Сказуемое при числительной ИГ —
     ед. ч. (rule_derived), в подстрочнике — мн. ч. глагола (рус. норма):
     «Два оленя идут».
  2. ТВОРИТЕЛЬНЫЙ (-ч): <AdvInstr> = <CaseInstr>, вес /0.2/ — обстоятельство
     образа действия/орудия («резать ножом»). Формы — case_forms['instr']
     9 модельных существительных (дюч, оранч, адалч, куӈач, тэвтэч, книгач,
     туркич, исагч, тө̄рч).
  3. КОСВЕННЫЕ ПАДЕЖИ МН. Ч.: <CaseDatPl> («к оленям» = орарду),
     <CaseLocPl> («в лесах» = исагардула) — модель «основа мн. ч. +
     падежный суффикс» (аттестация: ял-ду/ял-дула Таблицы 33, примечание
     к Таблице 62 Бурыкина; основы орар/куӈал/туркил/журналал — [2],
     Задание 9). Вес /0.5/ на уровне <AdvLoc>.
  4. Наследует всё из v0.4: 13 падежей Таблицы 32 (дат./местн. /1.0/,
     остальные /0.2/; совместный, назначительный /0.2/), гармония гласных,
     будущее время -ди-/-дин- (веса времени 1:1:1 ~33%), притяжательные ИГ
     (~10%), словарь дешифрованного слоя Бурыкина 2002.
  5. ДЕТЕРМИНИЗМ: JSGFTools в этом же процессе, random.seed один раз.

v0.5.1 (ревизия русского подстрочника — правка трёх багов; эвенский текст,
грамматика и состав корпуса не меняются — те же 100 000 предложений,
seed 42, все эвенские предложения совпадают с v0.5 побитово):

  1. СЛОВАРЬ: род инӈат «шерсть» исправлен с «с» на «ж» (GENDER_RU_FIX
     в build_dictionary_v05.py; русское слово «шерсть» — ж. р.).
     Следствие: подстрочник «две шерсти» вместо «два шерсти».
  2. ЧИСЛИТЕЛЬНЫЕ: дө̄р согласуется с родом существительного по полю
     g_ru словаря — теперь через ПОЛНЫЙ словарь родов NOUN_GENDER_ALL
     (раньше род брали только у существительных с ru_count): «две сети»,
     «две шерсти» (ж. р.), но «два письма» (с. р.), «два оленя» (м. р.).
  3. СОГЛАСОВАНИЕ ГЛАГОЛА ПРОШ. ВРЕМЕНИ (3 л. ед.) с родом и числом
     подлежащего: ж. р. -> «-ла» («сеть ставила»), с. р. -> «-ло»
     («письмо ставило»); при числительной ИГ и во мн. ч. — мн. ч.
     («два оленя ставили», «две сети принесли»). Настоящее и будущее
     время не меняются (рус. глагол не согласуется по роду). Правила:
     -л -> -ла/-ло; -лся -> -лась/-лось; аттестованное «принёс» —
     принесла/принесло (супплетивная основа, ручная карта
     PAST_GENDER_MANUAL). Роду не согласуются формы 1-2 л.
     («я/ты ставил» — род говорящего не моделируется).

================================================================================
README: ЛОКАЛЬНЫЙ ЗАПУСК (входит в even_pipeline_v0.5.1.zip)
================================================================================
1. СОСТАВ ПАПКИ:

    even_v0.5.gram            грамматика v0.5 (= v0.5, не менялась)
                              (числительные, творительный, мн. ч. косвенных)
    dictionary_v0.5.json      словарь v0.5.1 (numerals, case_forms_pl,
                              ru_count; v0.5.1: род инӈат = «ж»)
    generate_sample_v05.py    этот скрипт (v0.5.1: согласование подстрочника)
    validate_corpus_v05.py    контроль долей, падежей, согласования
                              (v0.5.1) и целостности корпуса
    count_grammar_capacity.py подсчёт ёмкости (v0.5.1: верный учёт весов)
    audit_burykin_2002.md     аудит Бурыкина 2002 — основа v0.4/v0.5
    JSGFTools__/              генератор предложений (с патчами v0.3/v0.4)
                              (github.com/GorbachevaTaisia/JSGFTools__, MIT)

2. ТРЕБОВАНИЯ: Python 3.8+ и pyparsing==3.3.2 (для воспроизводимости seed):

       pip install pyparsing==3.3.2

3. КОМАНДА РОВНО НА 100 000 ПРЕДЛОЖЕНИЙ:

       python3 generate_sample_v05.py --n 100000 --seed 42 --compact

   Результат: sample_corpus_v0.5.1.json
   {"meta": {...}, "sentences": [{"id", "even", "ru", "tokens"}...]}.
   В meta пишутся n, seed, версии pyparsing/python, доли времён, падежей,
   числительных, творительного, мн. ч. и согласования прош. времени.

4. ПРОВЕРКА ПЕРЕД ГЕНЕРАЦИЕЙ (без записи корпуса):

       python3 generate_sample_v05.py --check-only

   Проверяет: покрытие терминалов глоссами, непересечение наст./прош./буд.,
   присутствие новых правил (instr/мн. ч./числительные), покрытие форм
   3 л. ед. русскими мн.ч. глоссами, родовые формы прош. времени (v0.5.1),
   «две» у дө̄р, ёмкость грамматики.

5. КОНТРОЛЬ ГОТОВОГО КОРПУСА:

       python3 validate_corpus_v05.py sample_corpus_v0.5.1.json

6. ЕСЛИ ЧТО-ТО НЕ ТАК: «нет глоссы для формы ...» — словарь и грамматика
   разошлись по версиям (нужен dictionary_v0.5.json к even_v0.5.gram).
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
        os.path.join(SCRIPT_DIR, "even_v0.5.gram"),
        os.path.join(SCRIPT_DIR, "..", "download", "even_v0.5.gram"),
        "/home/z/my-project/download/even_v0.5.gram",
    ], "грамматика even_v0.5.gram")
    dic = find_file([
        os.path.join(SCRIPT_DIR, "dictionary_v0.5.json"),
        os.path.join(SCRIPT_DIR, "..", "download", "dictionary_v0.5.json"),
        "/home/z/my-project/download/dictionary_v0.5.json",
    ], "словарь dictionary_v0.5.json")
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
# v0.5:
NUMERALS = set()      # числительные (дө̄р, илан)
NOUN_NOM = set()      # существительные им. п. (для пары с числительным)
NOUN_GENDER = {}      # even_nom -> g_ru (м/ж/с) — для «два/две»
NOUN_GENDER_ALL = {}  # v0.5.1: полный словарь родов (все существительные)
RU_COUNT = {}         # even_nom -> русская форма счёта («оленЯ», «дома»)
NUM_GENDER_RU = {}    # even_num -> {"м": ..., "ж": ..., "с": ...}
RU_3PL = {}           # форма 3 л. ед. -> русская глосса мн. ч. (подстрочник)
PAST_FEM = {}         # v0.5.1: форма прош. вр. -> ж. р. («ставила»)
PAST_NEUT = {}        # v0.5.1: форма прош. вр. -> с. р. («ставило»)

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

# Аттестованные/особые формы 3 л. ед. без полной парадигмы в словаре:
# русские глоссы мн. ч. для подстрочника при числительной ИГ (эвенская
# форма остаётся ед. ч. — правило согласования v0.5).
RU_3PL_MANUAL = {
    "эмурэн": "приносят",   # эмэй (переходное «принести»)
    "эмун": "принесли",     # эмэй, прош., аттестация [1] с. 9
    "эмэнин": "принесли",   # эмэй, прош., аттестация [1] упр. 6
    "гиркаддан": "идут",    # гиркаддай, аттестация v0.4 ([3])
    "дурурэн": "держат",    # аттестованная одиночная форма «держит»
                            # (словарь: эмэй/эмурдэй, отдельные формы)
    "эмрэн": "приходят",    # эмэй: в словарной парадигме 6 форм (нет 1pl_mut
                            # «эмрэп»), 3 л. мн. ч. эмрэ «приходят»
}

# v0.5.1: формы прош. времени с нерегулярной русской основой — автоматическое
# правило «-л -> -ла/-ло» к ним неприменимо (супплетивный корень):
# принёс -> принесла/принесло (не «принёсла»/«принёсло»).
PAST_GENDER_MANUAL = {
    "принёс": ("принесла", "принесло"),
}

def _ru_past_fem(masc):
    """Женский род формы прош. времени: ставил -> ставила."""
    if masc in PAST_GENDER_MANUAL:
        return PAST_GENDER_MANUAL[masc][0]
    if masc.endswith("лся"):            # возвратный: смеялся -> смеялась
        return masc[:-2] + "ась"
    if masc.endswith("л"):              # регулярный: ставил -> ставила
        return masc + "а"
    return masc

def _ru_past_neut(masc):
    """Средний род формы прош. времени: ставил -> ставило."""
    if masc in PAST_GENDER_MANUAL:
        return PAST_GENDER_MANUAL[masc][1]
    if masc.endswith("лся"):            # смеялся -> смеялось
        return masc[:-2] + "ось"
    if masc.endswith("л"):              # ставил -> ставило
        return masc + "о"
    return masc

def load_lexicon(dict_path, rules):
    global PAST_FORMS, PRES_FORMS, FUTURE_FORMS
    lex = json.load(open(dict_path, encoding="utf-8"))["lexicon"]
    for noun in lex["nouns"]:
        GLOSSES[noun["even_nom"]] = (noun["ru"], "subj")
        NOUN_GENDER_ALL[noun["even_nom"]] = noun.get("g_ru", "м")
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
        # v0.5: косвенные падежи мн. ч. (основа мн. ч. + падежный суффикс)
        for case_key, cf in (noun.get("case_forms_pl") or {}).items():
            GLOSSES[cf["even"]] = (cf["ru"], "adv")
            CASE_FORM_META[cf["even"]] = (noun["even_nom"],
                                          case_key + "pl", cf["ru"])
        # v0.5: русская форма счёта и род (для «два/две»)
        if noun.get("ru_count"):
            NOUN_NOM.add(noun["even_nom"])
            NOUN_GENDER[noun["even_nom"]] = NOUN_GENDER_ALL[noun["even_nom"]]
            RU_COUNT[noun["even_nom"]] = noun["ru_count"]
    # v0.5: числительные
    for num in lex.get("numerals", []):
        NUMERALS.add(num["even"])
        GLOSSES[num["even"]] = (num["ru"], "num")
        NUM_GENDER_RU[num["even"]] = num.get("gender_ru",
                                             {"м": num["ru"], "ж": num["ru"],
                                              "с": num["ru"]})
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
        m = re.fullmatch(r"Pred(?:Trans|Intrans)Fut(\w+)", rule_name)
        if m:
            FUTURE_FORMS |= collect_terminals(rules, rule_name)
    # v0.5: карта «форма 3 л. ед. -> русская глосса мн. ч.» из словарных
    # парадигм (порядок лиц в формах словаря: 1sg, 2sg, 3sg, 1pl_bu,
    # 1pl_mut, 2pl, 3pl — как построено в v0.2).
    for group in ("verbs_transitive", "verbs_intransitive"):
        for v in lex.get(group, []):
            for dk in ("forms", "forms_past", "forms_future"):
                fd = v.get(dk) or {}
                keys = list(fd.keys())
                if len(keys) == 7:
                    RU_3PL[keys[2]] = fd[keys[6]]
    RU_3PL.update(RU_3PL_MANUAL)
    # v0.5.1: формы прош. времени по родам (согласование с подлежащим;
    # наст./буд. время не входит — рус. глагол не согласуется по роду)
    for form in PAST_FORMS:
        gl = GLOSSES.get(form)
        if gl:
            PAST_FEM[form] = _ru_past_fem(gl[0])
            PAST_NEUT[form] = _ru_past_neut(gl[0])

# Наречия, которые в русском подстрочнике ставятся ПЕРЕД сказуемым:
# образа действия (хинмач), времени (v0.3) и эчин «так» (v0.4, Бурыкин).
# Наречия направления (дюлай «домой»), падежные обстоятельства («в лесу»,
# «с оленем», «из дома»), творительного (-ч, v0.5) и мн. ч. (v0.5) —
# после глагола (естественный порядок русского).
VERB_FIRST_RU = {"быстро", "утром", "днём", "вечером", "ночью",
                 "вчера", "сейчас", "тогда", "так"}

def ru_cap(s):
    return s[0].upper() + s[1:] if s else s

def capitalize_and_period(sent):
    s = sent.strip()
    return s[0].upper() + s[1:] + "."

def num_phrase_ru(num_even, noun_even):
    """Русская ИГ с числительным: «два оленя», «две сети», «три дома».

    v0.5.1: род существительного берётся из ПОЛНОГО словаря родов
    NOUN_GENDER_ALL (поле g_ru словаря, все существительные, а не только
    с ru_count): «две шерсти» (инӈат — ж. р.), «два письма» (с. р.).
    """
    g = NOUN_GENDER_ALL.get(noun_even, "м")
    num_ru = NUM_GENDER_RU.get(num_even, {}).get(g, GLOSSES[num_even][0])
    return num_ru + " " + RU_COUNT[noun_even]

def translate(tokens):
    """Русский подстрочник: SOV эвенского -> SVO русского.

    v0.5: ИГ с числительным («два оленя») — первая именная группа до
    сказуемого = подлежащее, последующая = дополнение; при числительном
    подлежащем глагол в подстрочнике — мн. ч. (рус. норма; эвенская форма
    остаётся ед. ч.). Падежные обстоятельства (слот adv), включая
    творительный (-ч) и мн. ч. (дат./местн.), — после сказуемого.
    v0.5.1: род подлежащего (существительное — g_ru, притяжательная ИГ —
    род обладаемого) согласует глагол ПРОШ. времени 3 л. ед.: ж. р. «-ла»,
    с. р. «-ло»; числительное подлежащее и мн. ч. — глагол во мн. ч.
    (RU_3PL). Наст./буд. время не меняются.
    """
    verb = tokens[-1]
    verb_ru = GLOSSES[verb][0]
    person = next((p for p in PERSON_KEYS if verb in PERSON_FORMS[p]), "3sg")
    is_trans = _is_trans(verb)
    toks = tokens[:-1]
    subj, obj, advs, adj = [], [], [], None
    numeral_subj = False
    subj_gender = None  # v0.5.1: род подлежащего (ж/с; None = м. р./не моделируется)
    i = 0
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        # v0.5: пара «числительное + существительное в ед. ч.»
        if t in NUMERALS and nxt is not None and nxt in NOUN_NOM:
            phrase = num_phrase_ru(t, nxt)
            if not subj and adj is None:
                subj.append(phrase)
                numeral_subj = True
            else:
                obj.append(phrase)
            i += 2
            continue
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
                # v0.5.1: род подлежащего = род обладаемого существительного
                subj_gender = NOUN_POSS_META[nxt][1]
                i += 2
                continue
            if personal_ok:
                subj.append(PERSONAL_GLOSS.get(t, GLOSSES[t][0]))
                i += 1
                continue
            subj.append(RU_POSS[t][NOUN_POSS_META[nxt][1]])
            subj.append(NOUN_POSS_META[nxt][0])
            subj_gender = NOUN_POSS_META[nxt][1]  # v0.5.1
            i += 2
            continue
        gloss, slot = GLOSSES[t]
        if slot == "adj":
            ru = ADJ_PL_RU.get(t, gloss) if (nxt is not None and nxt in PLURAL_EVEN) else gloss
            adj = ru
        elif slot == "subj" or slot == "possnoun" or slot == "posspron":
            subj.append(gloss)
            # v0.5.1: род подлежащего — существительное (g_ru) или
            # самостоятельная притяжательная форма (род обладаемого);
            # имена и личные местоимения не в словаре родов -> м. р.
            if t in NOUN_GENDER_ALL:
                subj_gender = NOUN_GENDER_ALL[t]
            elif t in NOUN_POSS_META:
                subj_gender = NOUN_POSS_META[t][1]
        elif slot == "obj":
            obj.append(gloss)
        else:
            advs.append(gloss)
        i += 1
    subj_ru = " ".join(subj)
    if adj:
        subj_ru = adj.capitalize() + " " + subj_ru
    # v0.5: при числительной ИГ-подлежащем — русский глагол во мн. ч.
    if numeral_subj:
        verb_ru = RU_3PL.get(verb, verb_ru)
    elif verb in PAST_FORMS and person == "3sg":
        # v0.5.1: согласование глагола ПРОШ. времени 3 л. ед. с родом
        # подлежащего («сеть ставила», «письмо ставило»); наст./буд.
        # время не меняются (рус. глагол не согласуется по роду);
        # формы 1-2 л. (person != 3sg) — род говорящего не моделируется
        if subj_gender == "ж":
            verb_ru = PAST_FEM.get(verb, verb_ru)
        elif subj_gender == "с":
            verb_ru = PAST_NEUT.get(verb, verb_ru)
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
        description="Генерация синтетического корпуса эвенского языка v0.5.1 "
                    "(грамматика even_v0.5.gram + JSGFTools: числительные "
                    "дө̄р/илан, творительный падеж -ч, косвенные падежи мн. ч.; "
                    "согласование подстрочника: два/две по роду, глагол прош. "
                    "времени -ла/-ло/-ли. Для корпуса на 100000 предложений: "
                    "python3 generate_sample_v05.py --n 100000 --seed 42 "
                    "--compact")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--grammar", default=None)
    ap.add_argument("--dict", dest="dict_path", default=None)
    ap.add_argument("--out", default="/home/z/my-project/download/sample_corpus_v0.5.1.json")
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

    # --- v0.5: новые правила в грамматике
    instr_forms = sorted(collect_terminals(rules, "CaseInstr")) \
        if "CaseInstr" in rules else []
    if not instr_forms:
        print("ОШИБКА: правило <CaseInstr> не найдено или пусто", file=sys.stderr)
        sys.exit(4)
    datpl = sorted(collect_terminals(rules, "CaseDatPl")) \
        if "CaseDatPl" in rules else []
    locpl = sorted(collect_terminals(rules, "CaseLocPl")) \
        if "CaseLocPl" in rules else []
    nums = sorted(collect_terminals(rules, "Numeral")) \
        if "Numeral" in rules else []
    print(f"Творительный (-ч): {len(instr_forms)} форм в <CaseInstr>: "
          f"{' '.join(instr_forms)}", file=sys.stderr)
    print(f"Мн. ч. косвенных падежей: <CaseDatPl> {datpl}; <CaseLocPl> {locpl}",
          file=sys.stderr)
    print(f"Числительные: <Numeral> {nums}; <NumNP> в <Subj3sg> и <Obj>",
          file=sys.stderr)
    if not set(nums) <= NUMERALS:
        print(f"ОШИБКА: числительные грамматики {set(nums) - NUMERALS} "
              f"отсутствуют в словаре", file=sys.stderr)
        sys.exit(4)
    subj3_has_num = any("<NumNP>" in seq for seq in rules.get("Subj3sg", []))
    obj_has_num = any("<NumNP>" in seq for seq in rules.get("Obj", []))
    if not (subj3_has_num and obj_has_num):
        print("ОШИБКА: <NumNP> не входит в <Subj3sg>/<Obj>", file=sys.stderr)
        sys.exit(4)

    # --- v0.5: русские глоссы мн. ч. для всех форм 3 л. ед. (подстрочник
    #     при числительной ИГ); пропуски не фатальны — глосса ед. ч.
    sg3 = sorted(collect_terminals(rules, "PredTrans3sg")
                 | collect_terminals(rules, "PredIntrans3sg"))
    no3pl = [f for f in sg3 if f not in RU_3PL]
    if no3pl:
        print(f"ВНИМАНИЕ: для {len(no3pl)} форм 3 л. ед. нет русской глоссы "
              f"мн. ч. (подстрочник останется в ед. ч.): {' '.join(no3pl)}",
              file=sys.stderr)
    else:
        print(f"Рус. глоссы мн. ч.: все {len(sg3)} форм 3 л. ед. покрыты.",
              file=sys.stderr)

    # --- v0.5.1: формы прош. времени по родам + словарь родов
    past3sg = sorted(collect_terminals(rules, "PredTransPast3sg")
                     | collect_terminals(rules, "PredIntransPast3sg"))
    no_fem = [f for f in past3sg if f not in PAST_FEM]
    no_neut = [f for f in past3sg if f not in PAST_NEUT]
    if no_fem or no_neut:
        print(f"ОШИБКА: формы прош. без родовых вариантов: "
              f"ж={no_fem}, с={no_neut}", file=sys.stderr)
        sys.exit(5)
    print(f"Родовые формы прош.: все {len(past3sg)} форм 3 л. ед. имеют "
          f"ж. р. (-ла) и с. р. (-ло)", file=sys.stderr)
    for f in past3sg:
        print(f"   {f}: «{GLOSSES[f][0]}» -> ж. «{PAST_FEM[f]}», "
              f"с. «{PAST_NEUT[f]}», мн. «{RU_3PL.get(f, '—')}»",
              file=sys.stderr)
    g_dist = {}
    for g in NOUN_GENDER_ALL.values():
        g_dist[g] = g_dist.get(g, 0) + 1
    print(f"Словарь родов NOUN_GENDER_ALL: {len(NOUN_GENDER_ALL)} существительных "
          f"({', '.join(f'{g}: {c}' for g, c in sorted(g_dist.items()))})",
          file=sys.stderr)
    dv = NUM_GENDER_RU.get("дө̄р", {})
    if dv.get("ж") != "две":
        print(f"ОШИБКА: дө̄р не имеет формы «две» для ж. р.: {dv}",
              file=sys.stderr)
        sys.exit(5)
    print(f"Числительные: дө̄р -> два/две/два (м/ж/с), "
          f"илан -> три", file=sys.stderr)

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
            "id": f"v051-{i:05d}",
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
    # v0.5: творительный, мн. ч., числительные
    n_instr = sum(1 for s in sentences
                  if any(t["even"] in instr_forms for t in s["tokens"]))
    n_plcase = sum(1 for s in sentences
                   if any(t["even"] in set(datpl) | set(locpl)
                          for t in s["tokens"]))
    n_num = sum(1 for s in sentences
                if any(t["even"] in NUMERALS for t in s["tokens"]))
    n_num_subj = sum(1 for s in sentences
                     if s["tokens"][0]["even"] in NUMERALS)
    # v0.5.1: согласование в прош. времени (жен./средн. род, мн. ч.);
    # считаем ТОЛЬКО формы 3 л. ед. (PERSON_FORMS['3sg'] ∩ PAST_FORMS),
    # иначе в счётчики попадают формы 3 л. мн. ч. с глоссами на «-ли»
    import re as _re
    def _word_in(word, text):
        return bool(_re.search(r"(?<![\w-])" + _re.escape(word) + r"(?![\w-])",
                               text)) if word else False
    past_3sg_forms = PERSON_FORMS["3sg"] & PAST_FORMS
    past_sents = [s for s in sentences
                  if s["tokens"][-1]["even"] in past_3sg_forms]
    n_past_fem = sum(1 for s in past_sents
                     if _word_in(PAST_FEM.get(s["tokens"][-1]["even"], ""), s["ru"]))
    n_past_neut = sum(1 for s in past_sents
                      if _word_in(PAST_NEUT.get(s["tokens"][-1]["even"], ""), s["ru"]))
    n_past_pl = sum(1 for s in past_sents
                    if s["tokens"][0]["even"] in NUMERALS)

    print(f"Доля прош. времени: {n_past/len(sentences):.1%}", file=sys.stderr)
    print(f"Доля буд. времени:  {n_fut/len(sentences):.1%}", file=sys.stderr)
    print(f"Доля наст.-буд.:    {n_pres/len(sentences):.1%}", file=sys.stderr)
    print(f"Доля притяжательных ИГ: {n_poss/len(sentences):.1%} (цель 8-12%)",
          file=sys.stderr)
    print(f"Предложения с падежными обстоятельствами: {n_case/len(sentences):.1%}",
          file=sys.stderr)
    print(f"Творительный (-ч): {n_instr/len(sentences):.1%} "
          f"({n_instr} предложений)", file=sys.stderr)
    print(f"Дат./местн. мн. ч.: {n_plcase/len(sentences):.1%} "
          f"({n_plcase} предложений)", file=sys.stderr)
    print(f"ИГ с числительными: {n_num/len(sentences):.1%} "
          f"({n_num} предложений, из них в подлежащем {n_num_subj})",
          file=sys.stderr)
    print(f"Прош. время, согласование: ж. р. {n_past_fem} «-ла», "
          f"с. р. {n_past_neut} «-ло», мн. ч. {n_past_pl} "
          f"(из {len(past_sents)} предложений прош. времени)", file=sys.stderr)
    CASE_RU = {"Dat": "дат.", "Dir": "напр.", "Loc": "местн.", "Prodl": "прод.",
               "DirLoc": "напр.-м.", "DirProdl": "напр.-пр.", "Abl": "отлож.",
               "Orig": "исходн.", "Com": "совместн.", "Dest": "назнач.",
               "Instr": "творит.", "DatPl": "дат. мн.", "LocPl": "местн. мн."}
    for k in sorted(case_counts, key=lambda k: -case_counts[k]):
        print(f"   {CASE_RU.get(k, k):<12} {case_counts[k]:>6} употреблений",
              file=sys.stderr)

    try:
        import pyparsing
        pyparsing_version = pyparsing.__version__
    except Exception:
        pyparsing_version = "unknown"

    corpus = {"meta": {
        "language": "even (эвенский, камчатская норма письма)",
        "version": "0.5.1",
        "revision_v051": "ревизия русского подстрочника: (1) род инӈат «с»->"
                         "«ж» (две шерсти); (2) числительное дө̄р по роду "
                         "существительного (две/два, полный словарь родов "
                         "NOUN_GENDER_ALL); (3) глагол прош. времени 3 л. ед. "
                         "согласуется с подлежащим: ж. р. -ла, с. р. -ло, "
                         "числительная ИГ и мн. ч. - мн. ч. глагола; наст./буд. "
                         "время без изменений; эвенский текст и seed те же, "
                         "что в v0.5",
        "grammar": os.path.basename(gram_path),
        "dictionary": os.path.basename(dict_path),
        "generator": "JSGFTools ProbabilisticGenerator "
                     "(github.com/GorbachevaTaisia/JSGFTools__, MIT; "
                     "патчи v0.3 [строка 103] и v0.4 [charset U+0304], "
                     "см. README)",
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
            "cases": "<AdvLoc>: дат./местн. /1.0/, напр./прод./напр.-м./"
                     "напр.-пр./отлож./исходн. /0.2/; <AdvCom> /0.2/, "
                     "<AdvDest> rare, <AdvInstr> (творительный -ч) /0.2/",
            "case_pl": "<AdvLoc>: дат. мн. ч. /0.5/, местн. мн. ч. /0.5/ "
                       "(модель «основа мн. ч. + падежный суффикс»: "
                       "орарду «к оленям», исагардула «в лесах»)",
            "numerals": "<NumNP> = <Numeral> <NounNom> (дө̄р, илан + ед. ч. "
                        "существительного); <Subj3sg>: /8.0/ <NumNP> из суммы "
                        "48 -> P = 1/7 x 8/48 ≈ 2.4%; <Obj>: /1.0/ <NounAcc> "
                        "| /1.0/ <PronounAcc> | /0.5/ <NumNP> -> ~20% "
                        "дополнений",
            "possessive": "<Subj3sg>: /28.0/ <PossNP> из суммы весов 48; "
                          "P = 4/28 x 28/48 ≈ 0.083 (коридор 8-12%)",
        },
        "harmony": "алгоритм гармонии гласных: выбор варианта падежного "
                   "суффикса (-ла/-лэ, -дула/-дулэ, -таки/-тэки, -кла/-клэ, "
                   "-акла/-экла, -акли/-экли, -га/-гэ) по последней гласной "
                   "основы; распределение алломорфов — Таблица 33 Бурыкина; "
                   "мн. ч.: основа мн. ч. + суффикс (ял-ду, ял-дула — "
                   "Таблица 33; примечание к Таблице 62); "
                   "см. meta словаря (note_harmony)",
        "numerals": "дө̄р «два», илан «три» — аттестованы (Бурыкин 2002: "
                    "алф. указатель «илан три»; Таблица 62 — склонение "
                    "числительных «один», «два», «три»); сочетание с "
                    "существительным — ед. ч. (дө̄р оран «два оленя»); "
                    "сказуемое при числительной ИГ — ед. ч. (rule_derived), "
                    "русский подстрочник — форма счёта (ru_count, для ж. р. "
                    "«две») и мн. ч. глагола («Два оленя идут»)",
        "shares_measured": {
            "past_tense": round(n_past / len(sentences), 4),
            "future_tense": round(n_fut / len(sentences), 4),
            "present_tense": round(n_pres / len(sentences), 4),
            "possessive_np": round(n_poss / len(sentences), 4),
            "case_adverbials": round(n_case / len(sentences), 4),
            "instrumental": round(n_instr / len(sentences), 4),
            "case_pl_oblique": round(n_plcase / len(sentences), 4),
            "numeral_np": round(n_num / len(sentences), 4),
            "numeral_np_subj": round(n_num_subj / len(sentences), 4),
            "past_agree_fem": round(n_past_fem / len(sentences), 4),
            "past_agree_neut": round(n_past_neut / len(sentences), 4),
            "past_agree_pl": round(n_past_pl / len(sentences), 4),
            "case_token_counts": case_counts,
        },
        "postprocessing": "capitalize + точка; наречия времени и эчин в "
                          "подстрочнике перед сказуемым; направление, "
                          "падежные обстоятельства (включая творительный и "
                          "мн. ч.) — после",
        "translation": "машинный подстрочник по слотам, SOV->SVO; лицо/число/"
                       "время зашиты в глоссы глагольных форм; согласование "
                       "v0.5.1: дө̄р -> «две» при ж. р. существительного "
                       "(поле g_ru, словарь NOUN_GENDER_ALL); глагол прош. "
                       "времени 3 л. ед. согласуется с подлежащим: ж. р. "
                       "«-ла» («сеть ставила»), с. р. «-ло» («письмо "
                       "ставило»), при числительной ИГ и во мн. ч. — мн. ч. "
                       "(«два оленя ставили»); наст./буд. время и формы "
                       "1-2 л. без родового согласования; падежные "
                       "обстоятельства («в лесу», «с оленем», «из дома», "
                       "«ножом», «в лесах») — из case_forms/case_forms_pl "
                       "словаря; ИГ с числительным — форма счёта (ru_count)",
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
