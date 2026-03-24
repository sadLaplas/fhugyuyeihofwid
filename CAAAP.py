LATIN_TO_RU = {
    'a': 'а', 'e': 'е', 'o': 'о', 'p': 'р', 'c': 'с',
    'x': 'х', 'y': 'у', 'k': 'к', 'm': 'м', 't': 'т',
    'b': 'в', 'h': 'н', 'u': 'и', 'n': 'п',
}


def normalize_word(word: str) -> str:
    return ''.join(LATIN_TO_RU.get(ch, ch) for ch in word.lower())


def damerau_lev(a: str, b: str) -> int:
    len_a, len_b = len(a), len(b)
    INF = len_a + len_b + 1
    da: dict[str, int] = {}
    h = [[INF] * (len_b + 2) for _ in range(len_a + 2)]
    for i in range(len_a + 1):
        h[i + 1][0] = INF
        h[i + 1][1] = i
    for j in range(len_b + 1):
        h[0][j + 1] = INF
        h[1][j + 1] = j
    for i in range(1, len_a + 1):
        db = 0
        for j in range(1, len_b + 1):
            i1 = da.get(b[j - 1], 0)
            j1 = db
            cost = 0 if a[i - 1] == b[j - 1] else 1
            if cost == 0:
                db = j
            h[i + 1][j + 1] = min(
                h[i][j] + cost,
                h[i + 1][j] + 1,
                h[i][j + 1] + 1,
                h[i1][j1] + (i - i1 - 1) + 1 + (j - j1 - 1),
            )
        da[a[i - 1]] = i
    return h[len_a + 1][len_b + 1]


def spell_modified(text: str, words_dict: dict[str, int]) -> str:
    corrected = []
    for word in text.split():
        norm = normalize_word(word)
        if norm in words_dict:
            best = max((w for w in words_dict if w == norm), key=lambda w: words_dict[w])
            corrected.append(best)
            continue
        found = False
        for max_dist in (1, 2):
            candidates = [
                (w, freq) for w, freq in words_dict.items()
                if damerau_lev(norm, w) <= max_dist
            ]
            if candidates:
                corrected.append(max(candidates, key=lambda wf: wf[1])[0])
                found = True
                break
        if not found:
            corrected.append(word)
    return ' '.join(corrected)


DEMO_DICT = {
    'по-моему': 1000, 'я': 5000, 'написал': 800, 'всё': 900,
    'правильно': 850, 'привет': 700, 'python': 600,
    'программа': 400, 'слово': 300, 'текст': 200,
}

if __name__ == '__main__':
    tests = [
        'помоему я напесал усё правильна',
        'рrivет',
        'слвоо тексt',
    ]
    for t in tests:
        print(f'{t!r}')
        print(f'  -> {spell_modified(t, DEMO_DICT)!r}')