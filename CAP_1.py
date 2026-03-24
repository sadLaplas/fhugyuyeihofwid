import sys

def get_levenshtein_distance(target, source):
    SIMILAR_CHARS = str.maketrans('aceopxy', 'асеорху')
    s1 = target.lower().translate(SIMILAR_CHARS)
    s2 = source.lower().translate(SIMILAR_CHARS)
    n, m = len(s1), len(s2)
    matrix = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1): matrix[i][0] = i
    for j in range(m + 1): matrix[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if s1[i - 1] == s2[j - 1] else 1
            matrix[i][j] = min(
                matrix[i - 1][j] + 1,
                matrix[i][j - 1] + 1,
                matrix[i - 1][j - 1] + cost
            )
            if i > 1 and j > 1 and s1[i - 1] == s2[j - 2] and s1[i - 2] == s2[j - 1]:
                matrix[i][j] = min(matrix[i][j], matrix[i - 2][j - 2] + 1)
    return matrix[n][m]

class SpellChecker:
    def __init__(self, dict_path):
        self.vocabulary = {}
        try:
            with open(dict_path, 'r', encoding='utf-8') as f:
                for line in f:
                    data = line.strip().split()
                    if len(data) == 2:
                        self.vocabulary[data[0]] = int(data[1])
        except FileNotFoundError:
            pass

    def fix_text(self, input_string):
        tokens = input_string.split()
        final_result = []
        for token in tokens:
            if token.lower() in self.vocabulary:
                final_result.append(token)
                continue
            candidates_d1 = []
            candidates_d2 = []
            for word, freq in self.vocabulary.items():
                distance = get_levenshtein_distance(token, word)
                if distance == 1:
                    candidates_d1.append((word, freq))
                elif distance == 2:
                    candidates_d2.append((word, freq))
            if candidates_d1:
                best_word = max(candidates_d1, key=lambda x: x[1])[0]
                final_result.append(best_word)
            elif candidates_d2:
                best_word = max(candidates_d2, key=lambda x: x[1])[0]
                final_result.append(best_word)
            else:
                final_result.append(token)
        return " ".join(final_result)

if __name__ == "__main__":
    checker = SpellChecker('dict.txt')
    test_phrase = "помоему я напесал усё правильна"
    print(checker.fix_text(test_phrase))