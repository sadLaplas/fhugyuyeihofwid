import re
import random
import textwrap
from typing import Optional

_GENITIVE_DICT: set[str] = {
    'граждан', 'людей', 'детей', 'денег', 'дел', 'слов', 'работ', 'мест',
    'книг', 'стран', 'сторон', 'частей', 'вещей', 'лет', 'нет',
    'эффекта', 'рынка', 'роста', 'текста', 'проекта', 'объекта',
    'субъекта', 'продукта', 'контекста', 'аспекта', 'вопроса',
    'гипотез', 'теорем', 'задач', 'систем', 'норм', 'форм', 'схем',
    'программ', 'платформ', 'компаний', 'рынков', 'данных', 'рисков',
    'целей', 'задач', 'идей', 'ролей', 'сетей', 'моделей',
}

_PREPOSITIONS: set[str] = {
    'в', 'во', 'на', 'с', 'со', 'к', 'ко', 'по', 'для', 'из', 'из-за',
    'от', 'у', 'при', 'об', 'о', 'за', 'под', 'над', 'про', 'через',
    'между', 'перед', 'после', 'вместо', 'ради', 'вокруг', 'без', 'среди',
}

_CONJUNCTIONS: set[str] = {'и', 'или', 'но', 'а', 'да', 'что', 'как', 'чтобы', 'хотя'}


def _clean(word: str) -> str:
    return re.sub(r'[^а-яёА-ЯЁa-zA-Z\-]', '', word)


def is_verb_3sg(word: str) -> bool:
    w = word.lower().replace('ё', 'е')
    _KNOWN = {
        'несет', 'везет', 'ведет', 'берет', 'создает', 'дает',
        'бьет', 'пьет', 'поет', 'ждет', 'живет', 'шьет',
    }
    if w in _KNOWN:
        return True
    if re.match(r'.{3,}ует$', w):
        return True
    if re.match(r'.{3,}[ыи]вает$', w):
        return True
    if re.match(r'.{4,}[ая]ет$', w):
        return True
    if re.match(r'.{4,}[^г][сш]?ит$', w):
        return True
    if re.match(r'.{4,}[^аяоуеи]ет$', w):
        return True
    return False


def is_genitive_adj(word: str) -> bool:
    w = word.lower().replace('ё', 'е')
    parts = w.split('-')
    w = parts[-1]
    _ENDINGS = [
        'ального', 'тического', 'ического', 'нического', 'ального',
        'ского', 'зного', 'рного', 'льного', 'стного',
        'тической', 'ической', 'нальной', 'ской', 'зной', 'рной', 'льной',
        'альных', 'тических', 'ических', 'нских', 'рных', 'льных',
        'ного', 'кого', 'ной', 'ных', 'них', 'ых', 'их', 'ого', 'его',
    ]
    for e in sorted(_ENDINGS, key=len, reverse=True):
        if w.endswith(e) and len(w) > len(e) + 1:
            return True
    return False


def is_genitive_noun(word: str) -> bool:
    w = word.lower().replace('ё', 'е')
    if w in _GENITIVE_DICT:
        return True
    _HIGH = [
        'ования', 'ивации', 'изации', 'ификации', 'иализации',
        'тизации', 'матизации', 'низации', 'ризации',
        'ости', 'ести',
        'ений', 'аний', 'ения', 'ания',
        'ций', 'тий',
        'ства', 'ств',
        'ации', 'ции',
        'ии',
    ]
    for e in sorted(_HIGH, key=len, reverse=True):
        if w.endswith(e) and len(w) > len(e) + 1:
            return True
    _MED = ['ов', 'ев', 'ей', 'ий']
    if not is_verb_3sg(word):
        for e in _MED:
            if w.endswith(e) and len(w) > len(e) + 2:
                return True
    return False


def is_genitive_word(word: str) -> bool:
    return is_genitive_adj(word) or is_genitive_noun(word)


try:
    import pymorphy2 as _pymorphy2

    _morph = _pymorphy2.MorphAnalyzer()


    def is_verb_3sg(word: str) -> bool:
        p = _morph.parse(word)[0]
        return (p.tag.POS == 'VERB'
                and p.tag.person == '3per'
                and p.tag.number == 'sing')


    def is_genitive_word(word: str) -> bool:
        p = _morph.parse(word)[0]
        return p.tag.case in ('gent', 'gen2')


    def is_genitive_adj(word: str) -> bool:
        p = _morph.parse(word)[0]
        return p.tag.case in ('gent', 'gen2') and p.tag.POS in ('ADJF', 'PRTF')


    def is_genitive_noun(word: str) -> bool:
        p = _morph.parse(word)[0]
        return p.tag.case in ('gent', 'gen2') and p.tag.POS == 'NOUN'


    print("[INFO] pymorphy2 найден — используется точный морфоанализ.")
except ImportError:
    print("[INFO] pymorphy2 не найден — используется суффиксный анализ.")


def split_into_sentences(text: str) -> list[str]:
    try:
        from razdel import sentenize
        return [s.text.strip() for s in sentenize(text) if s.text.strip()]
    except ImportError:
        pass
    parts = re.split(r'(?<=[.!?])\s+(?=[А-ЯЁA-Z])', text.strip())
    result = []
    for part in parts:
        part = part.strip()
        if part:
            result.append(part)
    return result


def parse_sentence(sentence: str) -> Optional[list[str]]:
    sentence = sentence.strip().rstrip('.!?').strip()
    if len(sentence) < 20:
        return None
    m = re.match(r'^([^,]{3,50}),\s+(.+)$', sentence, re.UNICODE)
    if not m:
        return None
    connector_raw = m.group(1).strip()
    rest = m.group(2).strip()
    if len(connector_raw.split()) > 5:
        return None
    col1 = connector_raw + ','
    tokens = rest.split()
    verb_idx: Optional[int] = None
    for i, tok in enumerate(tokens):
        cw = _clean(tok)
        if not cw:
            continue
        if cw.lower() == 'не' and i + 1 < len(tokens):
            next_cw = _clean(tokens[i + 1])
            if is_verb_3sg(next_cw):
                verb_idx = i
                break
        elif is_verb_3sg(cw):
            verb_idx = i
            break
    if verb_idx is None or verb_idx == 0:
        return None
    col2 = ' '.join(tokens[:verb_idx])
    verb_tokens = tokens[verb_idx:]
    gen_start: Optional[int] = None
    past_object = False
    _HIGH_GENT = [
        'ования', 'ивации', 'изации', 'ификации', 'иализации',
        'ости', 'ести', 'ений', 'аний', 'ения', 'ания',
        'ций', 'тий', 'ств', 'ации', 'ции',
    ]
    for i, tok in enumerate(verb_tokens):
        cw = _clean(tok)
        if not cw:
            continue
        cw_l = cw.lower().replace('ё', 'е')
        if i == 0:
            past_object = True
            continue
        if i == 1 and verb_tokens[0].lower() == 'не' and is_verb_3sg(cw):
            past_object = True
            continue
        if cw_l in _PREPOSITIONS:
            if i + 1 < len(verb_tokens):
                nxt = _clean(verb_tokens[i + 1])
                if is_genitive_word(nxt) and past_object:
                    gen_start = i + 1
                    break
            continue
        if cw_l in _CONJUNCTIONS:
            continue
        if is_genitive_adj(cw) and past_object:
            gen_start = i
            break
        if past_object and is_genitive_noun(cw) and not is_verb_3sg(cw):
            if any(cw_l.endswith(e) and len(cw_l) > len(e) + 1
                   for e in _HIGH_GENT) or cw_l in _GENITIVE_DICT:
                gen_start = i
                break
        past_object = True
    if gen_start is None:
        if len(verb_tokens) >= 4:
            gen_start = max(1, len(verb_tokens) - 4)
        else:
            return None
    col3 = ' '.join(verb_tokens[:gen_start])
    gen_tokens = verb_tokens[gen_start:]
    if len(gen_tokens) < 2:
        return None
    split_at: Optional[int] = None
    noun_count = 0
    for i, tok in enumerate(gen_tokens):
        cw = _clean(tok)
        if not cw or _clean(tok).lower() in _CONJUNCTIONS:
            continue
        if is_genitive_noun(cw) and not is_verb_3sg(cw):
            noun_count += 1
            if noun_count >= 1 and i + 1 < len(gen_tokens):
                nxt = _clean(gen_tokens[i + 1])
                if nxt and nxt.lower() not in _CONJUNCTIONS:
                    if is_genitive_adj(nxt) or is_genitive_noun(nxt):
                        split_at = i + 1
                        break
    if split_at is None:
        split_at = max(1, len(gen_tokens) // 2)
    col4 = ' '.join(gen_tokens[:split_at])
    col5 = ' '.join(gen_tokens[split_at:])
    if not col4 or not col5:
        return None
    col5 = re.sub(r'[.!?,]+$', '', col5).strip() + '.'
    return [col1, col2, col3, col4, col5]


Table = list[list[str]]


def build_table(text: str, min_rows: int = 3) -> Optional[Table]:
    sentences = split_into_sentences(text)
    rows: list[list[str]] = []
    for sent in sentences:
        result = parse_sentence(sent)
        if result:
            rows.append(result)
    if len(rows) < min_rows:
        return None
    table: Table = [[] for _ in range(5)]
    for row in rows:
        for col_idx, cell in enumerate(row):
            table[col_idx].append(cell)
    return table


def generate_sentence(table: Table, first: bool = False) -> str:
    cols = table
    if first:
        col1 = cols[0][0]
    else:
        col1 = random.choice(cols[0])
    col2 = random.choice(cols[1])
    col3 = random.choice(cols[2])
    col4 = random.choice(cols[3])
    col5 = random.choice(cols[4])
    return ' '.join([col1, col2, col3, col4, col5])


def generate_report(table: Table, n_paragraphs: int = 3, sentences_per_paragraph: int = 3) -> str:
    paragraphs: list[str] = []
    first = True
    for _ in range(n_paragraphs):
        sents = []
        for _ in range(sentences_per_paragraph):
            sents.append(generate_sentence(table, first=first))
            first = False
        paragraphs.append(' '.join(sents))
    return '\n\n'.join(paragraphs)


def print_table(table: Table, title: str = "Таблица") -> None:
    print(f"\n{'─' * 72}")
    print(f"  {title}")
    print(f"{'─' * 72}")
    headers = ['Кол.1 (коннектор)', 'Кол.2 (субъект)',
               'Кол.3 (предикат)', 'Кол.4 (Р.п.)', 'Кол.5 (Р.п.)']
    n_rows = len(table[0])
    for row_i in range(n_rows):
        print(f"  Строка {row_i + 1}:")
        for col_i, header in enumerate(headers):
            cell = table[col_i][row_i] if row_i < len(table[col_i]) else ''
            print(f"    [{col_i + 1}] {cell}")
        print()


def _test_original_table() -> None:
    print("=" * 72)
    print("ТЕСТ 1")
    print("=" * 72)
    original_text = """
    Коллеги, парадигма цифровой экономики открывает новые возможности для дальнейшего углубления знаний и компетенций.
    В то же вр, контекст цифровой трансформации выдвигает новые требования бюджетного финансирования непроверенных гипотез.
    Однако, диджитализация бизнес-процессов несёт в себе риски синергетического эффекта волатильных активов.
    Тем не менее,агматичный подход к цифровым платформам расширяет горизонты компрометации конфиденциальных опасных экспериментов.
    Следовательно, супность сквозных технологий заставляет искать варианты универсальной коммодитизации государственно-частных партнёрств.
    Соответственно, прогет шанса для несанкционированной кастомизации цифровых следов граждан.
    Вместе с тем, ускорение блокчейн-транзакций повышает вероятность нормативного регулирования нежелательных последствий.
    С другой стороны, экспоненциальный рост Big Data обостряет проблему практического применения внезапных открытий.
    """
    sentences = split_into_sentences(original_text.strip())
    ok_count = 0
    for sent in sentences:
        result = parse_sentence(sent)
        status = '+' if result else '-'
        if result:
            ok_count += 1
        print(f"  {status} {sent}")  # Изменено: полный вывод предложения
        if result:
            for i, col in enumerate(result, 1):
                print(f"        col{i}: {col}")
    print(f"\n  Разобрано: {ok_count}/{len(sentences)}")


def _test_new_text() -> None:
    print("\n" + "=" * 72)
    print("ТЕСТ 2")
    print("=" * 72)
    new_text = """
    Коллеги, стремительное развитие технологий создаёт новые возможности для цифровой трансформации государственного управления.
    Вместе с тем, внедрение искусственного интеллекта повышает вероятность автоматизированного контроля конфиденциальных данных граждан.
    Следовательно, модернизация государственных институтов формирует условия нормативного регулирования инновационных процессов.
    Однако, интеграция облачных сервисов несёт в себе риски несанкционированного доступа к персональным данным пользователей.
    Соответственно, ускорение цифровых транзакций обостряет проблему правового регулирования трансграничных информационных потоков.
    Тем не менее, развитие квантовых вычислений открывает перспективы глубокой трансформации традиционных отраслей экономики.
    """
    table = build_table(new_text.strip(), min_rows=3)
    if table:
        print_table(table, "Построенная таблица")
        random.seed(42)
        report = generate_report(table, n_paragraphs=2, sentences_per_paragraph=3)
        print("  Сгенерированный доклад:")
        # Изменено: вывод полного доклада с переносом строк по ширине
        for para in report.split('\n\n'):
            print(textwrap.fill(para, 80, initial_indent="  ", subsequent_indent="  "))
            print()
    else:
        print("  Недостаточно предложений.")


def _test_economics_text() -> None:
    print("\n" + "=" * 72)
    print("ТЕСТ 3")
    print("=" * 72)
    eco_text = """
    Безусловно, глобализация финансовых рынков увеличивает риски системного кризиса традиционных банковских институтов.
    Таким образом, волатильность валютных курсов обостряет проблему долгосрочного планирования инвестиционных стратегий компаний.
    Очевидно, технологическая модернизация производства расширяет горизонты автоматизированного управления производственными процессами.
    Вместе с тем, цифровизация финансового сектора создаёт предпосылки ускоренного внедрения децентрализованных платёжных систем.
    Следовательно, концентрация капитала в технологических секторах повышает вероятность монополизации ключевых цифровых инфраструктур.
    Соответственно, ужесточение регуляторных требований не оставляет шанса для бесконтрольного распространения криптографических активов.
    """
    table = build_table(eco_text.strip(), min_rows=3)
    if table:
        print_table(table, "Построенная таблица")
        random.seed(7)
        report = generate_report(table, n_paragraphs=2, sentences_per_paragraph=3)
        print("  Сгенерированный доклад:")
        for para in report.split('\n\n'):
            print(textwrap.fill(para, 80, initial_indent="  ", subsequent_indent="  "))
            print()
    else:
        print("  Недостаточно предложений.")


def _test_verify_combinations(table: Table, n_samples: int = 20) -> None:
    print("\n" + "=" * 72)
    print("ТЕСТ 4")
    print("=" * 72)
    errors = 0
    for _ in range(n_samples):
        sent = generate_sentence(table)
        words = sent.split()
        has_verb = any(is_verb_3sg(_clean(w)) for w in words[2:])
        tail = words[-4:]
        has_genitive = any(is_genitive_word(_clean(w)) for w in tail)
        if not has_verb or not has_genitive:
            print(f"  - Ошибка: {sent}")  # Изменено: полный вывод
            errors += 1
        else:
            print(f"  + {sent}")  # Изменено: полный вывод
    print(f"\n  Проверено: {n_samples}, ошибок: {errors}")


def main() -> None:
    _test_original_table()
    _test_new_text()
    _test_economics_text()
    print("\n" + "=" * 72)
    original_text = """
    
    """
    table = build_table(original_text.strip())
    if table:
        random.seed(99)
        _test_verify_combinations(table, n_samples=15)

    print("\n" + "=" * 72)
    print("ИНТЕРАКТИВНЫЙ РЕЖИМ (Введите текст и нажмите Enter дважды)")
    print("=" * 72)
    user_lines: list[str] = []
    while True:
        try:
            line = input(">>> ")
        except EOFError:
            break
        if not line.strip():
            break
        user_lines.append(line)
    if user_lines:
        user_text = ' '.join(user_lines)
        table = build_table(user_text, min_rows=2)
        if table:
            print_table(table, "Результат")
            report = generate_report(table, n_paragraphs=2, sentences_per_paragraph=3)
            print("\nСГЕНЕРИРОВАННЫЙ ТЕКСТ:\n")
            for para in report.split('\n\n'):
                print(textwrap.fill(para, 80))
                print()
        else:
            print("Ошибка извлечения данных.")


if __name__ == '__main__':
    main()