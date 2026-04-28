import random
import itertools

column1 = [
    "Коллеги,",
    "В современных условиях",
    "Таким образом,",
    "Следовательно,"
]

column2 = [
    "цифровая трансформация",
    "парадигма устойчивого развития",
    "инновационная стратегия предприятия",
    "система управленческих решений"
]

column3 = [
    "обеспечивает",
    "формирует",
    "предполагает",
    "стимулирует"
]

column4 = [
    "эффективное развитие",
    "качественное совершенствование",
    "планомерное расширение",
    "устойчивое функционирование"
]

column5 = [
    "ключевых бизнес-процессов.",
    "корпоративной инфраструктуры.",
    "профессиональных компетенций персонала.",
    "стратегических направлений деятельности."
]

table = [column1, column2, column3, column4, column5]

def generate_sentence(table):
    parts = [random.choice(column) for column in table]
    return " ".join(parts)

def generate_n_sentences(table, n=5):
    return [generate_sentence(table) for _ in range(n)]

def generate_all_sentences(table):
    all_combinations = itertools.product(*table)
    return [" ".join(parts) for parts in all_combinations]

if __name__ == "__main__":
    print("Случайные предложения:\n")
    for sentence in generate_n_sentences(table, 3):
        print(sentence)

    print("\nВсего возможных комбинаций:",
          len(list(itertools.product(*table))))