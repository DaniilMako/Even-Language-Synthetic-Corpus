# -*- coding: utf-8 -*-
"""build_grammar_v05.py — сборка even_v0.5.gram из even_v0.4.gram + dictionary_v0.5.json.

v0.5 «Финальный аккорд морфологии» — закрывает TODO v0.4:
  1. <Numeral> = (дө̄р | илан); <NumNP> = <Numeral> <NounNom>;
     слоты: <Subj3sg> + /8.0/ <NumNP> (сумма весов 40 -> 48, доля PossNP
     остаётся в коридоре 8-12%: 28/48 x 1/7 = 8.3%); <Obj> становится
     взвешенным: /1.0/ <NounAcc> | /1.0/ <PronounAcc> | /0.5/ <NumNP>.
  2. ТВОРИТЕЛЬНЫЙ (-ч): <AdvInstr> = <CaseInstr>; формы из
     case_forms['instr'] 9 модельных существительных (дюч, оранч, ...,
     тө̄рч); вес /0.2/ на уровне <Adv> — как у редких падежей.
  3. КОСВЕННЫЕ ПАДЕЖИ МН. Ч.: <CaseDatPl>/<CaseLocPl> из case_forms_pl
     словаря (орарду «к оленям», исагардула «в лесах», ...); вес /0.5/
     на уровне <AdvLoc>.
  4. Заголовок и TODO переписаны под v0.5.
Ёмкость грамматики пересчитывается и вписывается в meta словаря.
"""
import json, os, re, sys

BASE = "/home/z/my-project/download"
GRAM_SRC = os.path.join(BASE, "even_v0.4.gram")
GRAM_DST = os.path.join(BASE, "even_v0.5.gram")
DICT = os.path.join(BASE, "dictionary_v0.5.json")

d = json.load(open(DICT, encoding="utf-8"))
lex = d["lexicon"]

NOUNS_BY_NOM = {n["even_nom"]: n for n in lex["nouns"]}
MODEL_ORDER = ["дю", "оран", "адал", "куӈа", "тэвтэ", "книга", "турки",
               "исаг", "тө̄р"]
PL_ORDER = ["оран", "куӈа", "турки", "журнал", "исаг"]
# порядок форм в <CaseInstr>: как в v0.4 для прочих <Case*> — по MODEL_ORDER
instr_forms = [NOUNS_BY_NOM[n]["case_forms"]["instr"]["even"]
               for n in MODEL_ORDER]
datpl_forms = [NOUNS_BY_NOM[n]["case_forms_pl"]["dat"]["even"]
               for n in PL_ORDER]
locpl_forms = [NOUNS_BY_NOM[n]["case_forms_pl"]["loc"]["even"]
               for n in PL_ORDER]
NUMERALS = [x["even"] for x in lex["numerals"]]

def case_rule(name, forms):
    return "<%s> = (%s);" % (name, " | ".join(forms))

NEW_CASE_BLOCK = (
    "// Творительный (-ч): орудийное обстоятельство образа действия/орудия\n"
    "// («резать ножом»); формы — case_forms['instr'] словаря (9 модельных\n"
    "// существительных). Вес /0.2/ вынесен на уровень <Adv> (одиночная\n"
    "// взвешенная альтернатива парсером не поддерживается — см. v0.4).\n"
    + case_rule("CaseInstr", instr_forms) + "\n"
    + "// Дательный мн. ч. («к оленям»): основа мн. ч. + -ду.\n"
      "// Аттестация схемы: ял-ду (Таблица 33), дө̄рду (Таблица 62);\n"
      "// основы орар/куӈал/туркил/журналал — [2], Задание 9; исагар —\n"
      "// rule_derived (эпентетический гласный твёрдого ряда).\n"
    + case_rule("CaseDatPl", datpl_forms) + "\n"
    + "// Местный мн. ч. («в лесах»): основа мн. ч. + -дула (согласная основа).\n"
      "// Аттестация схемы: ял-дула (Таблица 33).\n"
    + case_rule("CaseLocPl", locpl_forms) + "\n"
    + "<AdvInstr> = <CaseInstr>;\n")

NUM_BLOCK = (
    "// --- Числительные (v0.5; Бурыкин 2002, Таблица 62) -------------------------\n"
    "// дө̄р «два», илан «три» — аттестованы (алф. указатель: «илан три»;\n"
    "// полные парадигмы склонения — Таблица 62, в словаре lexicon.numerals).\n"
    "// ИГ с числительным: числительное в им. п. + существительное в ЕД. Ч.\n"
    "// (дө̄р оран «два оленя», илан дю «три дома» — эвенская норма).\n"
    "// Сказуемое при числительной ИГ — ед. ч. (rule_derived: ИГ с числ. =\n"
    "// единая именная группа); в русском подстрочнике — мн. ч. глагола.\n"
    "<Numeral> = (%s);\n"
    "<NumNP> = <Numeral> <NounNom>;\n" % " | ".join(NUMERALS))

# ----------------------------------------------------------------------------
HEAD = """// ============================================================================
// even_v0.5.gram — тестовая контекстно-свободная грамматика простого
// предложения эвенского языка (камчатская норма письма).
//
// Версия: 0.5 «Финальный аккорд морфологии» — закрывает TODO грамматики
//         v0.4: творительный падеж (-ч) в орудийном слоте, косвенные
//         падежи мн. ч. (дат., местн.), числительные дө̄р/илан.
// Наследует всё из v0.4: 13 падежей Таблицы 32 Бурыкина 2002, алгоритм
//         гармонии гласных, будущее время -ди-/-дин-, словарь дешифрованного
//         слоя; из v0.3: личные местоимения, наст.-буд./прош. время, мн. ч.,
//         лично-притяжательное склонение (7 лиц), веса притяжательных ИГ.
//
// ЧТО НОВОГО В v0.5:
//   1. ЧИСЛИТЕЛЬНЫЕ: дө̄р «два», илан «три» — аттестованы (Бурыкин 2002,
//      алф. указатель «илан три»; Таблица 62 — склонение числительных
//      «один», «два», «три»; примечание к Таблице 62: «дө̄р склоняется так
//      же, как существительные с основой на -н в формах множественного
//      числа» — прямое подтверждение модели «основа мн. ч. + падеж»).
//      <Numeral> = (дө̄р | илан); <NumNP> = <Numeral> <NounNom>; ИГ с
//      числительным: числ. в им. п. + существительное в ЕД. Ч. (эвенская
//      норма: дө̄р оран «два оленя», илан дю «три дома»). Слоты:
//      <Subj3sg> + /8.0/ <NumNP> (сумма 40 -> 48; PossNP 28/48 x 1/7 =
//      8.3% — в коридоре 8-12%); <Obj> взвешенный: /1.0/ <NounAcc> |
//      /1.0/ <PronounAcc> | /0.5/ <NumNP> (~20% дополнений).
//      Согласование сказуемого с числительной ИГ — ед. ч. (rule_derived);
//      русский подстрочник — форма счёта («два оленя», «две сети») и
//      мн. ч. глагола («два оленя идут»).
//   2. ТВОРИТЕЛЬНЫЙ (-ч): <AdvInstr> = <CaseInstr> — обстоятельство
//      образа действия/орудия («резать ножом»); формы case_forms['instr']
//      9 модельных существительных (дюч, оранч, адалч, куӈач, тэвтэч,
//      книгач, туркич, исагч, тө̄рч); вес /0.2/ на уровне <Adv> — как
//      у редких падежей (совместный, назначительный).
//   3. КОСВЕННЫЕ ПАДЕЖИ МН. Ч.: <CaseDatPl> («к оленям»), <CaseLocPl>
//      («в лесах») — модель «основа мн. ч. + падежный суффикс»: орар-ду,
//      куӈал-ду, туркил-ду, журналал-ду, исагар-ду; ...-дула (местн.).
//      Аттестация схемы: вопросительные формы Таблицы 33 (ял-ду, ял-дула
//      — мн. основа ял + падеж), примечание к Таблице 62 (дө̄рду, дө̄рдулэ);
//      основы орар/куӈал/туркил/журналал — [2], Задание 9; исагар —
//      rule_derived (эпентетический гласный твёрдого ряда -ар, модель
//      вставного гласного я-а-кла/оран-а-кла Таблицы 33). Вес /0.5/ на
//      уровне <AdvLoc>.
//
// Источники:
//   [1] Авак Р. Н. «Изучение глагола в эвенском языке» (Камч. ИРО, 2020).
//   [2] «Изучение местоимения и наречия в эвенском языке» (Камч. ИРО):
//       притяжательные местоимения, наречия времени, мн. ч. (Задание 9).
//   [3] «Особенности изучения глагольных форм эвенского языка» (Камч. ИРО).
//   [4] Бурыкин А. А. «Эвенский язык в таблицах» (СПб., 2002): Таблица 32
//       — 13 падежей; Таблица 33 — распределение алломорфов; Таблицы 61-62
//       — числительные и их склонение. Дешифровка — audit_burykin_2002.md.
//
// Ограничения генератора JSGFTools (GorbachevaTaisia):
//   - операторы Клини и «плюс» запрещены; импорты/теги не поддерживаются;
//   - ВЕСА: альтернатива записывается как /N.N/ выражение; в одной цепочке
//     либо все альтернативы взвешены, либо ни одна; выбор — weightedChoice
//     через random (детерминизм seed сохраняется);
//   - ПАТЧ JSGFParser.py (v0.3): удалена строка 103 «toks.weightedExpression
//     = ...» — несовместима с pyparsing >= 3; ПАТЧ v0.4: в charset токена
//     добавлен U+0304 (знак долготы: тө̄р, нө̄чэ̄, дө̄р);
//   - согласование подлежащего со сказуемым — развёрткой правил;
//   - <PossNP> всегда 3-го лица (сказуемое согласуется с предметом).
//
// TODO (v0.6+):
//   case_dir_itki — вариант направительного -итки (Таблица 32):
//       распределение не аттестовано (в Таблице 33: я-тки, ял-таки).
//   case_abl_tuk — вариант отложительного -тук (Таблица 32):
//       условия распределения не аттестованы; в v0.5 только -дук.
//   pl_more_cases — косвенные падежи мн. ч. шире (прод., отлож., совместн.):
//       модель та же (основа мн. ч. + суффикс), v0.5 — только дат./местн.
//   numerals_more — числительные 4-10 (дыгэн, туннан, ...), склонённые
//       числительные в слоте ИГ (дө̄рду «к двум», Таблица 62 — аттестовано).
//   num_adj — ИГ «числительное + прилагательное + существительное».
//   poss_oblique — притяжательные + косвенные падежи («в моём доме»).
//   poss_pl — притяжательные формы мн. предметов ([2] Зад. 9, 16).
//   past_gadai_odday / past_emey_full / future_gadai_odday — формы
//       неправильных глаголов (гадай, оддай, эмэй), не аттестованы.
//   past_back_stems — варианты -сан/-тан для основ на задний гласный.
//   burykin_f07c_f0af — коды-сироты дешифровки (Таблица 16 и др.).
//   imperative — повелительное наклонение (план audit_burykin_2002.md,
//       «TODO после v0.4»).
//   mut_emey / hikun_meregte / verify_b — наследие v0.2-v0.3.
// ============================================================================

"""

# ----------------------------------------------------------------------------
text = open(GRAM_SRC, encoding="utf-8").read()
body = text.split("public <S> = <SimpleDecl>;", 1)[1]

def sub_rule(pattern, repl, name, count=1):
    global body
    new, n = re.subn(pattern, repl, body, count=count, flags=re.S)
    if n != count:
        raise SystemExit(f"ЗАМЕНА НЕ НАЙДЕНА: {name} (найдено {n})")
    body = new
    print(f"  ок: {name}")

# 0. устаревшие комментарии блока падежей v0.4 -> актуальные формулировки v0.5
sub_rule(r"// Веса \(план v0\.4\): дат\. и местн\. — /1\.0/ \(частые\), остальные /0\.2/ \(редкие\)\.\n"
         r"// Творительный \(-ч\) — только словарная парадигма \(TODO: instr slot\)\.",
         "// Веса: дат. и местн. — /1.0/ (частые), остальные /0.2/ (редкие);\n"
         "// в v0.5 добавлены дат. и местн. МН. Ч. (/0.5/) и творительный\n"
         "// (-ч) — <AdvInstr> = <CaseInstr> (/0.2/ на уровне <Adv>).",
         "комментарий весов падежей")
sub_rule(r"// v0\.4: ПАДЕЖНЫЕ ОБСТОЯТЕЛЬСТВА — 13 падежей Таблицы 32 Бурыкина 2002",
         "// ПАДЕЖНЫЕ ОБСТОЯТЕЛЬСТВА — 13 падежей Таблицы 32 Бурыкина 2002\n"
         "// (v0.4; в v0.5 + творительный слот <AdvInstr>, дат./местн. мн. ч.)",
         "заголовок блока падежей")

# 1. <Numeral> + <NumNP> — после <NounNomPl>
m = re.search(r"<NounNomPl> = [^;]+;\n", body)
if not m:
    raise SystemExit("не найден <NounNomPl>")
body = body[:m.end()] + "\n" + NUM_BLOCK + body[m.end():]
print("  ок: <Numeral>/<NumNP> вставлены")

# 2. <Subj3sg>: + /8.0/ <NumNP>
sub_rule(r"(\| /28\.0/ <PossNP>);", r"\1\n          | /8.0/ <NumNP>;",
         "<Subj3sg> +NumNP /8.0/")

# 3. <Obj> становится взвешенным: + /0.5/ <NumNP>
sub_rule(r"<Obj> = <NounAcc> \| <PronounAcc>;",
         "<Obj> = /1.0/ <NounAcc> | /1.0/ <PronounAcc> | /0.5/ <NumNP>;",
         "<Obj> взвешенный +NumNP /0.5/")

# 4. <Adv>: + /0.2/ <AdvInstr>
sub_rule(r"\| /0\.2/ <AdvDest>\);", "| /0.2/ <AdvDest> | /0.2/ <AdvInstr>);",
         "<Adv> +AdvInstr /0.2/")

# 5. <AdvLoc>: + /0.5/ <CaseDatPl> | /0.5/ <CaseLocPl>
sub_rule(r"\| /0\.2/ <CaseAbl> \| /0\.2/ <CaseOrig>;",
         "| /0.2/ <CaseAbl> | /0.2/ <CaseOrig>\n         | /0.5/ <CaseDatPl> "
         "| /0.5/ <CaseLocPl>;",
         "<AdvLoc> +DatPl/LocPl /0.5/")

# 6. блок новых падежных правил — после <CaseDest>
anchor = "<CaseDest> = "
i = body.index(anchor)
j = body.index(";", i) + 1
body = body[:j] + "\n" + NEW_CASE_BLOCK + body[j:]
print("  ок: <CaseInstr>/<CaseDatPl>/<CaseLocPl>/<AdvInstr> вставлены")

out = HEAD + "public <S> = <SimpleDecl>;" + body
open(GRAM_DST, "w", encoding="utf-8").write(out)
print(f"OK: {GRAM_DST}")

# ----------------------------------------------------------------------------
# проверки: покрытие терминалов глоссами + ёмкость + непересечение времён
# ----------------------------------------------------------------------------
WEIGHT_RE = re.compile(r"/\d+(?:\.\d+)?/")

def strip_comments(t):
    res = []
    for line in t.splitlines():
        s = line.split("//")[0].rstrip()
        if s.strip():
            res.append(s.strip())
    return " ".join(res)

def strip_outer(s):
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
    out_ = [p for p in parts if p]
    if len(out_) == 1:
        stripped = strip_outer(out_[0])
        if stripped != out_[0]:
            return split_top(stripped, sep)
    return out_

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

def parse_gram(t):
    rules = {}
    t = strip_comments(t)
    for m in re.finditer(r"<([\w]+)>\s*=\s*(.*?);", t):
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

rules = parse_gram(out)
cap = capacity(rules)
print(f"Ёмкость грамматики v0.5: {cap} предложений (v0.4: {d['meta'].get('grammar_capacity')})")

# глоссы
GLOSS = {}
for n in lex["nouns"]:
    GLOSS[n["even_nom"]] = n["ru"]
    if n.get("even_acc"): GLOSS[n["even_acc"]] = n.get("ru_acc", n["ru"])
    if n.get("even_nom_pl"): GLOSS[n["even_nom_pl"]] = n["ru_pl"]
    if n.get("even_acc_pl"): GLOSS[n["even_acc_pl"]] = n["ru_acc_pl"]
    for f in (n.get("poss_forms") or {}).values():
        GLOSS.setdefault(f, n["ru"])
    for cf in (n.get("case_forms") or {}).values():
        GLOSS[cf["even"]] = cf["ru"]
    for cf in (n.get("case_forms_pl") or {}).values():
        GLOSS[cf["even"]] = cf["ru"]
for x in lex["numerals"]:
    GLOSS[x["even"]] = x["ru"]
for p in lex["pronouns"]:
    GLOSS[p["even_nom"]] = p["ru"]
    for f in p.get("even_acc_list", []):
        GLOSS[f] = p["ru_acc"]
for p in lex["possessive_pronouns"]:
    GLOSS.setdefault(p["even"], p["ru"])
for x in lex["names"]:
    GLOSS[x["even_nom"]] = x["ru"]
for a in lex["adjectives"]:
    GLOSS[a["even"]] = a["ru"]
for a in lex["adverbs"]:
    GLOSS[a["even"]] = a["ru"]
for g in ("verbs_transitive", "verbs_intransitive"):
    for v in lex[g]:
        for f, ru in v.get("forms", {}).items(): GLOSS[f] = ru
        for f, ru in v.get("forms_past", {}).items(): GLOSS[f] = ru
        for f, ru in v.get("forms_future", {}).items(): GLOSS[f] = ru

terminals = collect_terminals(rules, "S")
missing = sorted(t for t in terminals if t not in GLOSS)
if missing:
    print("ОШИБКА: нет глосс для терминалов:", file=sys.stderr)
    for t in missing:
        print("   ", t)
    raise SystemExit(2)
print(f"Покрытие: все {len(terminals)} терминалов имеют глоссы в словаре.")

# новые правила присутствуют (терминалы считаются с разыменованием ссылок)
EXPECT = {"CaseInstr": len(instr_forms), "CaseDatPl": len(datpl_forms),
          "CaseLocPl": len(locpl_forms), "AdvInstr": len(instr_forms),
          "Numeral": len(NUMERALS),
          "NumNP": len(NUMERALS) + len(collect_terminals(rules, "NounNom"))}
for rn, expect in EXPECT.items():
    if rn not in rules:
        raise SystemExit(f"правило <{rn}> не найдено")
    n_t = len(collect_terminals(rules, rn))
    if n_t != expect:
        raise SystemExit(f"<{rn}>: терминалов {n_t}, ожидалось {expect}")
print("Новые правила на месте: <CaseInstr> 9 форм, <CaseDatPl> 5, "
      "<CaseLocPl> 5, <AdvInstr> -> <CaseInstr>, <Numeral> 2, "
      f"<NumNP> ({EXPECT['NumNP']} терминалов).")

# NumNP входит в <Subj3sg> и <Obj>
subj3 = rules.get("Subj3sg")
if not any("<NumNP>" in seq for seq in subj3):
    raise SystemExit("<NumNP> не входит в <Subj3sg>")
obj_seqs = rules.get("Obj")
if not any("<NumNP>" in seq for seq in obj_seqs):
    raise SystemExit("<NumNP> не входит в <Obj>")
raw_obj = re.search(r"<Obj> = [^;]+;", body).group(0)
for w in ("/1.0/ <NounAcc>", "/1.0/ <PronounAcc>", "/0.5/ <NumNP>"):
    if w not in raw_obj:
        raise SystemExit(f"<Obj>: нет взвешенной альтернативы {w}")
print("<NumNP>: в <Subj3sg> (/8.0/) и <Obj> (/0.5/) — на месте.")

# пересечение форм наст./прош./буд.
pres, past, fut = set(), set(), set()
for name in rules:
    if re.fullmatch(r"Pred(?:Trans|Intrans)Pres\w*", name):
        pres |= collect_terminals(rules, name)
    if re.fullmatch(r"Pred(?:Trans|Intrans)Past\w*", name):
        past |= collect_terminals(rules, name)
    if re.fullmatch(r"Pred(?:Trans|Intrans)Fut\w*", name):
        fut |= collect_terminals(rules, name)
for a, b_, nm in ((pres, past, "наст/прош"), (pres, fut, "наст/буд."),
                  (past, fut, "прош./буд.")):
    inter = sorted(a & b_)
    if inter:
        raise SystemExit(f"ПЕРЕСЕЧЕНИЕ {nm}: {inter}")
print(f"Наст.-буд.: {len(pres)} форм; прош.: {len(past)}; буд.: {len(fut)}; "
      f"пересечений нет.")

# вписываем ёмкость в meta словаря
d["meta"]["grammar_capacity"] = cap
json.dump(d, open(DICT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"meta.grammar_capacity -> {cap}")
