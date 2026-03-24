import re
import random
from typing import Optional

DISCOURSE_MARKERS = sorted([
    'в то же время', 'с другой стороны', 'тем не менее', 'вместе с тем',
    'с одной стороны', 'в свою очередь', 'наряду с этим', 'помимо этого',
    'кроме того', 'при этом', 'в частности', 'таким образом', 'тем самым',
    'следовательно', 'соответственно', 'разумеется', 'безусловно',
    'несомненно', 'очевидно', 'действительно', 'например', 'однако',
    'коллеги', 'итак',
], key=lambda x: -len(x))

GOVERNING_NOUNS = {
    'возможности', 'возможность', 'требования', 'требование',
    'риски', 'риск', 'горизонты', 'горизонт', 'варианты', 'вариант',
    'вероятность', 'проблему', 'проблема', 'шанса', 'шанс',
    'угрозу', 'угрозы', 'задачу', 'задачи', 'условия', 'перспективы',
    'эффективность', 'качество', 'уровень', 'степень', 'необходимость',
    'потребность', 'принципы', 'механизмы', 'основы', 'пути',
    'способы', 'темпы', 'масштабы', 'последствия', 'результаты', 'цели',
}
GOVERNING_PREPS = {'для', 'против', 'ради'}

VERB_ENDINGS = [
    'ывает', 'ивает', 'овает', 'евает',
    'яет', 'ает', 'ует', 'ёт', 'ет', 'ит', 'ят', 'ат', 'ют', 'тся',
]


def try_extract_marker(sentence: str) -> tuple[Optional[str], str]:
    m = re.match(r'^([^,]+),\s*(.*)', sentence.strip(), re.DOTALL)
    if not m:
        return None, sentence
    candidate = m.group(1).strip().lower()
    if candidate in DISCOURSE_MARKERS:
        return m.group(1).strip() + ',', m.group(2).strip()
    return None, sentence


def find_verb(words: list[str]) -> Optional[int]:
    for i, word in enumerate(words):
        w = word.lower().rstrip('.,;:!?»')
        for ending in VERB_ENDINGS:
            if w.endswith(ending) and len(w) >= len(ending) + 2:
                return i
    return None


def find_governing_word(words: list[str]) -> Optional[int]:
    result = None
    for i, word in enumerate(words):
        w = word.lower().rstrip('.,;:!?»')
        if w in GOVERNING_NOUNS or w in GOVERNING_PREPS:
            result = i
    return result


def parse_sentence(sentence: str) -> Optional[list[str]]:
    sentence = sentence.strip().rstrip('.')

    marker, rest = try_extract_marker(sentence)
    if not marker:
        return None

    words = rest.split()
    if len(words) < 6:
        return None

    verb_idx = find_verb(words)
    if verb_idx is None or verb_idx == 0:
        return None

    post_verb = words[verb_idx:]
    gov_rel = find_governing_word(post_verb)
    if gov_rel is None:
        gov_rel = 2 if len(post_verb) >= 5 else None
    if gov_rel is None:
        return None

    gov_abs = verb_idx + gov_rel
    subject   = words[:verb_idx]
    predicate = words[verb_idx : gov_abs + 1]
    tail      = words[gov_abs + 1:]
    if len(tail) < 2:
        return None

    obj1 = ' '.join(tail[:2])
    obj2 = ' '.join(tail[2:]) if len(tail) > 2 else tail[-1]

    slots = [marker, ' '.join(subject), ' '.join(predicate), obj1, obj2 + '.']
    return slots if all(s.strip() for s in slots) else None


def build_table(text: str) -> list[list[str]]:
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    table = [[] for _ in range(5)]
    ok = 0
    for sent in sentences:
        slots = parse_sentence(sent.strip())
        if slots:
            ok += 1
            for i, val in enumerate(slots):
                if val not in table[i]:
                    table[i].append(val)
    n_combinations = 1
    for col in table:
        n_combinations *= max(len(col), 1)
    print(f"Разобрано: {ok}/{len(sentences)} предложений")
    print(f"Размер столбцов: {[len(c) for c in table]}")
    print(f"Возможных предложений: {n_combinations:,}")
    return table


def print_table(table: list[list[str]]) -> None:
    labels = ['Маркер  ', 'Подлеж. ', 'Сказуем.', 'Слот 4  ', 'Слот 5  ']
    print()
    for lbl, col in zip(labels, table):
        print(f"  {lbl}:")
        for v in col:
            print(f"    · {v}")
    print()


def generate_report(
    table: list[list[str]],
    n_paragraphs: int = 3,
    sentences_per_paragraph: int = 3,
    seed: Optional[int] = None
) -> str:
    if not all(table):
        return "[Ошибка: таблица неполная]"
    if seed is not None:
        random.seed(seed)
    paras = []
    for p in range(n_paragraphs):
        sents = []
        for s in range(sentences_per_paragraph):
            parts = [random.choice(col) for col in table]
            if p == 0 and s == 0:
                k = next((m for m in table[0] if 'коллеги' in m.lower()), None)
                if k:
                    parts[0] = k
            sent = ' '.join(parts)
            if not sent.rstrip().endswith(('.', '!', '?')):
                sent += '.'
            sents.append(sent)
        paras.append(' '.join(sents))
    return '\n\n'.join(paras)


TEXT_61 = """
Коллеги, парадигма цифровой экономики открывает новые возможности для дальнейшего углубления знаний и компетенций.
В то же время, контекст цифровой трансформации выдвигает новые требования бюджетного финансирования непроверенных гипотез.
Однако, диджитализация бизнес-процессов несёт в себе риски синергетического эффекта волатильных активов.
Тем не менее, прагматичный подход к цифровым платформам расширяет горизонты компрометации конфиденциальных опасных экспериментов.
Следовательно, совокупность сквозных технологий заставляет искать варианты универсальной коммодитизации государственно-частных партнёрств.
Соответственно, программа прорывных исследований не оставляет шанса для несанкционированной кастомизации цифровых следов граждан.
Вместе с тем, ускорение блокчейн-транзакций повышает вероятность нормативного регулирования нежелательных последствий.
С другой стороны, экспоненциальный рост Big Data обостряет проблему практического применения внезапных открытий.
"""

TEXT_NEW = """
Коллеги, внедрение систем искусственного интеллекта открывает новые возможности для автоматизации рутинных задач технического персонала.
В то же время, цифровизация государственного управления выдвигает новые требования кибербезопасности критической инфраструктуры страны.
Однако, интеграция облачных платформ несёт в себе риски утечки персональных данных рядовых пользователей.
Тем не менее, развитие квантовых вычислений расширяет горизонты криптографической защиты корпоративных коммуникаций.
Следовательно, распространение интернета вещей заставляет искать варианты надёжной защиты промышленных сетей.
Соответственно, акселерация стартап-экосистем не оставляет шанса для планомерного тестирования инновационных решений.
Вместе с тем, рост объёмов неструктурированных данных повышает вероятность систематических ошибок алгоритмических моделей.
С другой стороны, автоматизация производственных линий обостряет проблему массовой переквалификации промышленных рабочих.
"""

print("=" * 68)
print("Таблица из текста 6.1")
print("=" * 68)
table_61 = build_table(TEXT_61)
print_table(table_61)
print("Доклад из таблицы 6.1:")
print("─" * 68)
print(generate_report(table_61, seed=42))
print()
print("=" * 68)
print("Таблица из нового текста (задание 6.2)")
print("=" * 68)
table_new = build_table(TEXT_NEW)
print_table(table_new)
print("Доклад из новой таблицы:")
print("─" * 68)
print(generate_report(table_new, seed=7))
print()
print("=" * 68)
print("Объединённая таблица (6.1 + новый текст)")
print("=" * 68)
def merge_tables(*tables):
    merged = [[] for _ in range(5)]
    for tbl in tables:
        for i, col in enumerate(tbl):
            for val in col:
                if val not in merged[i]:
                    merged[i].append(val)
    return merged

table_merged = merge_tables(table_61, table_new)
n = 1
for c in table_merged: n *= len(c)
print(f"Столбцы: {[len(c) for c in table_merged]}, предложений: {n:,}")
print()
print(generate_report(table_merged, n_paragraphs=4, sentences_per_paragraph=3, seed=2025))