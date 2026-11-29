# -*- coding: utf-8 -*-
"""validate_corpus_v05.py — контроль корпуса sample_corpus_v0.5.1.json.

Проверки:
  1. Целостность: n_generated == len(sentences); каждый even-токен имеет
     глоссу и слот; идентификаторы последовательны; meta.seed/grammar.
  2. Доли времён: прош./буд./наст. (цель ~33% каждое, коридор 25-42%).
  3. Доля притяжательных ИГ (цель 8-12%).
  4. Падежные обстоятельства: по каждому падежу Таблицы 32 — число
     употреблений; все 13 падежей представлены.
  5. v0.5:
     a. Творительный (-ч, <AdvInstr>): присутствие (>= 0.3% предложений)
        и суммарно >= 300.
     b. Мн. ч. косвенных падежей (<CaseDatPl>/<CaseLocPl>): присутствие;
        «к оленям» (орарду), «в лесах» (исагардула).
     c. Числительные (<NumNP>): доля >= 2%, в подлежащем >= 1%; «два оленя»,
        «три дома», «две сети»; глагол при числительном — мн. ч.
  6. НОВОЕ В v0.5.1 (согласование подстрочника):
     a. Полный аудит числительных: для КАЖДОЙ пары «дө̄р/илан + существи-
        тельное» проверяется форма в подстрочнике по роду (g_ru): «две
        шерсти»/«две сети», но «два письма»; «три» для илан.
     b. «два шерсти» отсутствуют, «две шерсти» присутствуют.
     c. Полный аудит глагола ПРОШ. времени 3 л. ед.: по подлежащему
        (род/число) вычисляется ожидаемая форма (ж. р. -ла, с. р. -ло,
        числительное подлежащее — мн. ч.) и ищется в подстрочнике.
  7. Репрезентативные примеры на печать.
Выход: exit 0 — корпус валиден, exit 1 — нет.
"""
import json, sys, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "..", "download")
DICT = os.path.join(DL, "dictionary_v0.5.json")

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DL, "sample_corpus_v0.5.1.json")
corpus = json.load(open(path, encoding="utf-8"))
meta = corpus["meta"]
sents = corpus["sentences"]

# словарь ищем: рядом с корпусом -> рядом со скриптом -> ../download
# (запуск из распакованного архива: словарь лежит рядом со скриптом/корпусом)
HERE = os.path.dirname(os.path.abspath(path))
dict_candidates = [
    os.path.join(HERE, meta.get("dictionary", "dictionary_v0.5.json")),
    os.path.join(HERE, "dictionary_v0.5.json"),
    os.path.join(BASE, "dictionary_v0.5.json"),
    DICT,
]
dict_path = next((c for c in dict_candidates if os.path.isfile(c)), dict_candidates[0])
lex = json.load(open(dict_path, encoding="utf-8"))["lexicon"]

fails = []

# --- 1. целостность -----------------------------------------------------------
if meta.get("n_generated") != len(sents):
    fails.append(f"meta.n_generated={meta.get('n_generated')} != {len(sents)}")
ids = [s["id"] for s in sents]
if ids[:3] != ["v051-00001", "v051-00002", "v051-00003"]:
    fails.append(f"идентификаторы v051- не последовательны: {ids[:3]}")
gloss = {}
NOUN_NOM_SET = set()
RU_COUNT = {}
for n in lex["nouns"]:
    gloss[n["even_nom"]] = (n["ru"], "subj")
    NOUN_NOM_SET.add(n["even_nom"])
    RU_COUNT[n["even_nom"]] = n.get("ru_count", n["ru"])
    if n.get("even_acc"): gloss[n["even_acc"]] = (n.get("ru_acc", n["ru"]), "obj")
    if n.get("even_nom_pl"): gloss[n["even_nom_pl"]] = (n["ru_pl"], "subj")
    if n.get("even_acc_pl"): gloss[n["even_acc_pl"]] = (n["ru_acc_pl"], "obj")
    for pf in (n.get("poss_forms") or {}).values():
        gloss.setdefault(pf, (n["ru"], "possnoun"))
    for cf in (n.get("case_forms") or {}).values():
        gloss[cf["even"]] = (cf["ru"], "adv")
    for cf in (n.get("case_forms_pl") or {}).values():
        gloss[cf["even"]] = (cf["ru"], "adv")
NUM_RU = {}
for x in lex.get("numerals", []):
    NUM_RU[x["even"]] = x["ru"]
    gloss[x["even"]] = (x["ru"], "num")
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
    for k, cf in (nn.get("case_forms_pl") or {}).items():
        CASE_FORMS.setdefault(k + "pl", {})[cf["even"]] = cf["ru"]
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
           "dest": "назнач.", "datpl": "дат. мн.", "locpl": "местн. мн."}
print("падежные обстоятельства (употреблений):")
for k in sorted(counts, key=lambda k: -counts[k]):
    print(f"   {CASE_RU.get(k, k):<12} {counts[k]:>6}", end="")
    if examples.get(k):
        print(f"   напр.: {examples[k][0]} | {examples[k][1]}")
    else:
        print()
for k in CASE_FORMS:
    if counts[k] == 0:
        fails.append(f"падеж {k} не представлен в корпусе")

# --- 5. новое в v0.5 -----------------------------------------------------------
def find(form, ru_sub=None):
    hits = [s for s in sents
            if any(t["even"] == form for t in s["tokens"])
            and (ru_sub is None or ru_sub in s["ru"])]
    return hits

# 5a. творительный
instr_forms = set(CASE_FORMS.get("instr", {}))
n_instr = sum(1 for s in sents
              if any(t["even"] in instr_forms for t in s["tokens"]))
print(f"творительный (-ч): {n_instr} предложений ({n_instr/n:.1%})")
if n_instr < max(300, int(0.003 * n)):
    fails.append(f"творительный падеж: {n_instr} предложений — слишком мало")
instr_ex = find("исагч", "лесом") or find("оранч", "оленем")
if instr_ex:
    print(f"   напр.: {instr_ex[0]['even']} | {instr_ex[0]['ru']}")

# 5b. мн. ч. косвенных падежей
datpl_forms = set(CASE_FORMS.get("datpl", {}))
locpl_forms = set(CASE_FORMS.get("locpl", {}))
n_pl = sum(1 for s in sents
           if any(t["even"] in datpl_forms | locpl_forms for t in s["tokens"]))
print(f"дат./местн. мн. ч.: {n_pl} предложений ({n_pl/n:.1%})")
if n_pl < max(300, int(0.003 * n)):
    fails.append(f"мн. ч. косвенных падежей: {n_pl} предложений — слишком мало")
for nm, form, ru_sub in (("«к оленям»", "орарду", "к оленям"),
                         ("«в лесах»", "исагардула", "в лесах")):
    hits = find(form, ru_sub)
    if not hits:
        fails.append(f"не найдено ни одного предложения {nm} ({form})")
    else:
        print(f"   {nm}: {len(hits)} шт.; напр.: {hits[0]['even']} | {hits[0]['ru']}")

# 5c. числительные
n_num = sum(1 for s in sents
            if any(t["even"] in NUM_RU for t in s["tokens"]))
n_num_subj = sum(1 for s in sents if s["tokens"][0]["even"] in NUM_RU)
print(f"ИГ с числительными: {n_num} предложений ({n_num/n:.1%}), "
      f"в подлежащем {n_num_subj} ({n_num_subj/n:.1%})")
if n_num / n < 0.02:
    fails.append(f"доля числительных ИГ {n_num/n:.1%} < 2%")
if n_num_subj / n < 0.01:
    fails.append(f"доля числительных в подлежащем {n_num_subj/n:.1%} < 1%")

def find_pair(num, noun):
    hits = [s for s in sents
            if any(i < len(s["tokens"]) - 1
                   and s["tokens"][i]["even"] == num
                   and s["tokens"][i + 1]["even"] == noun
                   for i in range(len(s["tokens"])))]
    return hits

for nm, num, noun, ru_sub in (("«два оленя»", "дө̄р", "оран", "два оленя"),
                              ("«три дома»", "илан", "дю", "три дома"),
                              ("«две сети»", "дө̄р", "адал", "две сети")):
    hits = find_pair(num, noun)
    ok = any(ru_sub in h["ru"] for h in hits)
    if not (hits and ok):
        fails.append(f"ИГ «{nm}»: не найдено (пар {len(hits)}, "
                     f"с подстрочником «{ru_sub}»: {sum(1 for h in hits if ru_sub in h['ru'])})")
    else:
        h = [x for x in hits if ru_sub in x["ru"]][0]
        print(f"   {nm}: {len(hits)} пар; напр.: {h['even']} | {h['ru']}")

# глагол во мн. ч. при числительном подлежащем (рус. норма)
RU_3PL = {}
for g in ("verbs_transitive", "verbs_intransitive"):
    for v in lex[g]:
        for dk in ("forms", "forms_past", "forms_future"):
            fd = v.get(dk) or {}
            ks = list(fd.keys())
            if len(ks) == 7:
                RU_3PL[ks[2]] = fd[ks[6]]
RU_3PL.update({"эмурэн": "приносят", "эмун": "принесли",
               "эмэнин": "принесли", "гиркаддан": "идут",
               "дурурэн": "держат", "эмрэн": "приходят"})
bad_verb_ru = []
for s in sents:
    if s["tokens"][0]["even"] in NUM_RU and len(s["tokens"]) >= 2:
        verb = s["tokens"][-1]["even"]
        if verb in RU_3PL and RU_3PL[verb] not in s["ru"]:
            bad_verb_ru.append((s["id"], s["even"], s["ru"]))
if bad_verb_ru:
    fails.append(f"числительное-подлежащее без мн. ч. глагола в подстрочнике: "
                 f"{len(bad_verb_ru)} (примеры: {bad_verb_ru[:3]})")
else:
    subj_hits = [s for s in sents if s["tokens"][0]["even"] in NUM_RU][:2]
    for h in subj_hits:
        print(f"   мн. ч. глагола: {h['even']} | {h['ru']}")

# --- 6. целевые примеры пользователя (наследие v0.4) ---------------------------
targets = {
    "«в лесу» (исагдула)": ("исагдула", "в лесу"),
    "«с оленем» (ораннюн)": ("ораннюн", "с оленем"),
    "«от дома» (дюдук)": ("дюдук", "от дома"),
    "«из дома» (дюгич)": ("дюгич", "из дома"),
    "«на земле» (тө̄рлэ̄)": ("тө̄рлэ̄", "на земле"),
}
print("целевые примеры v0.4:")
for nm, (form, ru_sub) in targets.items():
    hits = find(form, ru_sub)
    if not hits:
        fails.append(f"не найдено ни одного предложения {nm} ({form})")
    else:
        print(f"   {nm}: {len(hits)} шт.; напр.: {hits[0]['even']} | {hits[0]['ru']}")
fut_hits = [s for s in sents if s["tokens"][-1]["even"] in FUT]
if fut_hits:
    print(f"   будущее время: {len(fut_hits)} предложений; напр.: "
          f"{fut_hits[0]['even']} | {fut_hits[0]['ru']}")
else:
    fails.append("будущее время отсутствует")
attested = [s for s in sents if s["tokens"][-1]["even"] == "гиркаддан"]
if attested:
    print(f"   аттестованная форма гиркаддан «идёт»: {len(attested)} предложений")

# --- 7. v0.5.1: аудит согласования подстрочника --------------------------------
def _word_in(word, text):
    if not word:
        return False
    # IGNORECASE: слово в начале предложения капитализируется («Два льда»)
    return re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])",
                     text, re.IGNORECASE) is not None

# род существительных (поле g_ru) и род обладаемого в притяжательных формах
GENDER_MAP, POSS_META = {}, {}
for nn in lex["nouns"]:
    GENDER_MAP[nn["even_nom"]] = nn.get("g_ru", "м")
    for pf in (nn.get("poss_forms") or {}).values():
        POSS_META[pf] = (nn["ru"], nn.get("g_ru", "м"))
NUM_EXPECT = {"дө̄р": {"м": "два", "ж": "две", "с": "два"},
              "илан": {"м": "три", "ж": "три", "с": "три"}}

# формы 3 л. ед. прош. времени — из грамматики (PredTransPast3sg/PredIntransPast3sg)
gram_candidates = [
    os.path.join(HERE, meta.get("grammar", "even_v0.5.gram")),
    os.path.join(HERE, "even_v0.5.gram"),
    os.path.join(BASE, "even_v0.5.gram"),
    os.path.join(DL, "even_v0.5.gram"),
]
gram_path = next((c for c in gram_candidates if os.path.isfile(c)), gram_candidates[0])
gram_text = open(gram_path, encoding="utf-8").read()
PAST_3SG = set()
for rname in ("PredTransPast3sg", "PredIntransPast3sg"):
    m = re.search(r"<" + rname + r">\s*=\s*(.*?);", gram_text, re.S)
    if m:
        body = m.group(1).split("//")[0]
        PAST_3SG |= set(re.findall(r"([а-яёө̄ӈа-яё\w-]+)", re.sub(r"[()/|]", " ", body)))
PAST_3SG -= {""}

# родовые формы прош. времени (та же логика, что в generate_sample_v05.py)
PAST_GENDER_MANUAL = {"принёс": ("принесла", "принесло")}
def _ru_past_fem(m):
    if m in PAST_GENDER_MANUAL: return PAST_GENDER_MANUAL[m][0]
    if m.endswith("лся"): return m[:-2] + "ась"
    if m.endswith("л"): return m + "а"
    return m
def _ru_past_neut(m):
    if m in PAST_GENDER_MANUAL: return PAST_GENDER_MANUAL[m][1]
    if m.endswith("лся"): return m[:-2] + "ось"
    if m.endswith("л"): return m + "о"
    return m
FEM = {f: _ru_past_fem(gloss[f][0]) for f in PAST_3SG if f in gloss}
NEUT = {f: _ru_past_neut(gloss[f][0]) for f in PAST_3SG if f in gloss}

# 7a. полный аудит числительных «две/два/три» по роду (g_ru)
bad_num, n_num_pairs = [], 0
for s in sents:
    toks = [t["even"] for t in s["tokens"]]
    for i in range(len(toks) - 1):
        if toks[i] in NUM_EXPECT and toks[i + 1] in GENDER_MAP:
            n_num_pairs += 1
            exp = NUM_EXPECT[toks[i]][GENDER_MAP[toks[i + 1]]]
            if not _word_in(exp, s["ru"]):
                bad_num.append((s["id"], s["even"], s["ru"],
                                f"ожидалось «{exp}»"))
if bad_num:
    fails.append(f"числительное не согласовано с родом: {len(bad_num)} из "
                 f"{n_num_pairs} пар (примеры: {bad_num[:3]})")
else:
    print(f"согласование числительных: все {n_num_pairs} пар «дө̄р/илан + "
          f"сущ.» согласованы по роду (две/два/три)")

# 7b. «две шерсти» / «два шерсти»
n_dve_w = sum(1 for s in sents if "две шерсти" in s["ru"])
n_dva_w = sum(1 for s in sents if "два шерсти" in s["ru"])
if n_dva_w:
    fails.append(f"«два шерсти» найдено {n_dva_w} раз (род инӈат не исправлен?)")
if not n_dve_w:
    fails.append("«две шерсти» не найдено ни разу")
else:
    print(f"«две шерсти»: {n_dve_w} предложений, «два шерсти»: {n_dva_w}")

# 7c. полный аудит глагола прош. времени 3 л. ед. (род/число подлежащего)
# ACC_FORMS/TRANS_FORMS — для различения омонимии «книгав» (вин. «книгу» /
# притяж. «(моя) книга») так же, как это делает translate() генератора
ACC_FORMS = set()
for nn in lex["nouns"]:
    if nn.get("even_acc"): ACC_FORMS.add(nn["even_acc"])
    if nn.get("even_acc_pl"): ACC_FORMS.add(nn["even_acc_pl"])
for p in lex["pronouns"]:
    ACC_FORMS |= set(p.get("even_acc_list", []))
TRANS_FORMS = set()
for v in lex.get("verbs_transitive", []):
    for dk in ("forms", "forms_past", "forms_future"):
        TRANS_FORMS |= set((v.get(dk) or {}).keys())

bad_agree = {"ж": [], "с": [], "pl": []}
n_agree = {"ж": 0, "с": 0, "pl": 0, "м": 0}
for s in sents:
    toks = [t["even"] for t in s["tokens"]]
    verb = toks[-1]
    if verb not in PAST_3SG:
        continue
    g = None
    if toks[0] in NUM_EXPECT:                      # числительная ИГ-подлежащее
        exp = RU_3PL.get(verb)
        if exp:
            n_agree["pl"] += 1
            if not _word_in(exp, s["ru"]):
                bad_agree["pl"].append((s["id"], s["even"], s["ru"],
                                        f"ожидалось «{exp}»"))
        continue
    i = 0
    while i < len(toks) - 1:
        t, nxt = toks[i], (toks[i + 1] if i + 1 < len(toks) - 1 else None)
        if t in NUM_EXPECT:                        # числ. пара — пропустить
            i += 2; continue                       # (род сущ. в паре — не род подлежащего)
        if t in POSS_PRONS and nxt in POSS_META:
            # та же логика, что в translate(): «ноӈан книгав ... сэврин» —
            # «Он ставил книгу» (личное + объект), а не «Его книга ставила»
            poss_forced = (nxt not in ACC_FORMS) or (verb not in TRANS_FORMS)
            if poss_forced or t != "ноӈан":
                g = POSS_META[nxt][1]; break       # притяжательная ИГ-подлежащее
            i += 1; continue                       # личное «он» — м. р.
        if t in ACC_FORMS:                         # вин. п. — дополнение
            i += 1; continue
        if t in GENDER_MAP:                        # существительное (им. п.)
            g = GENDER_MAP[t]; break
        if t in POSS_META and t not in ACC_FORMS:  # самостоят. притяж. форма
            g = POSS_META[t][1]; break
        i += 1
    if g == "ж":
        exp = FEM.get(verb)
        n_agree["ж"] += 1
        if exp and not _word_in(exp, s["ru"]):
            bad_agree["ж"].append((s["id"], s["even"], s["ru"],
                                   f"ожидалось «{exp}»"))
    elif g == "с":
        exp = NEUT.get(verb)
        n_agree["с"] += 1
        if exp and not _word_in(exp, s["ru"]):
            bad_agree["с"].append((s["id"], s["even"], s["ru"],
                                   f"ожидалось «{exp}»"))
    else:
        n_agree["м"] += 1          # м. р./имена/местоимения — глосса без правки
n_bad = sum(len(v) for v in bad_agree.values())
if n_bad:
    fails.append(f"глагол прош. не согласован с подлежащим: {n_bad} "
                 f"(примеры: {bad_agree['ж'][:2] + bad_agree['с'][:2] + bad_agree['pl'][:2]})")
else:
    print(f"согласование глагола прош.: ж. р. {n_agree['ж']} (-ла), "
          f"с. р. {n_agree['с']} (-ло), мн. ч. {n_agree['pl']}, "
          f"м. р. {n_agree['м']} — расхождений нет")

# примеры на печать
for s in sents:
    if s["tokens"][-1]["even"] == "сэврин" and "ставила" in s["ru"]:
        print(f"   напр. ж. р.: {s['even']} | {s['ru']}")
        break
for s in sents:
    if s["tokens"][-1]["even"] in PAST_3SG and re.search(r"(?<![\w-])\w+ло(?![\w-])", s["ru"]):
        print(f"   напр. с. р.: {s['even']} | {s['ru']}")
        break

# --- отчёт ---------------------------------------------------------------------
print()
if fails:
    print("ПРОВАЛЫ:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print(f"ВАЛИДАЦИЯ ПРОЙДЕНА: {n} предложений, {len(gloss)} глосс в словаре, "
      f"meta: seed={meta['seed']}, grammar={meta['grammar']}, "
      f"dictionary={meta['dictionary']}, capacity={meta.get('grammar_capacity')}")
