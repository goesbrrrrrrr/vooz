"""ЛР №1: шифрование и расшифровка двойной перестановкой."""

import argparse


SIZE = 5
MESSAGE = "ШИФРОВАНИЕ_ПЕРЕСТАНОВКОЙ_"

# Номер в списке 26, а в таблице 25 вариантов: (26 - 1) % 25 + 1 = 1.
ROW_KEY = "13524"
COLUMN_KEY = "24153"


def key_to_indices(key):
    """Проверяем ключ и переводим номера 1..5 в индексы Python 0..4."""
    if sorted(key) != list("12345"):
        raise ValueError(f"Ключ {key} должен содержать цифры 1–5 по одному разу.")
    return [int(number) - 1 for number in key]


def encrypt(message, row_key, column_key):
    """Пишем текст по строкам в порядке K1, читаем столбцы в порядке K2."""
    rows = key_to_indices(row_key)
    columns = key_to_indices(column_key)
    if len(message) != SIZE * SIZE:
        raise ValueError("Для матрицы 5×5 нужны ровно 25 символов.")

    matrix = [[] for _ in range(SIZE)]
    for position, row in enumerate(rows):
        start = position * SIZE
        matrix[row] = list(message[start : start + SIZE])

    encrypted = []
    for column in columns:
        for row in range(SIZE):
            encrypted.append(matrix[row][column])
    return "".join(encrypted), matrix


def decrypt(encrypted, row_key, column_key):
    """Заполняем столбцы по K2 и восстанавливаем строки по K1."""
    rows = key_to_indices(row_key)
    columns = key_to_indices(column_key)
    if len(encrypted) != SIZE * SIZE:
        raise ValueError("Шифртекст должен содержать ровно 25 символов.")

    matrix = [[""] * SIZE for _ in range(SIZE)]
    position = 0
    for column in columns:
        for row in range(SIZE):
            matrix[row][column] = encrypted[position]
            position += 1

    message = []
    for row in rows:
        message.extend(matrix[row])
    return "".join(message)


def main():
    parser = argparse.ArgumentParser(description="Двойная перестановка на матрице 5×5")
    parser.add_argument("--keys", nargs=2, metavar=("K1", "K2"), help="два ключа вручную")
    args = parser.parse_args()
    row_key, column_key = args.keys or (ROW_KEY, COLUMN_KEY)
    label = "Ключи введены вручную" if args.keys else "Вариант 1"

    try:
        encrypted, matrix = encrypt(MESSAGE, row_key, column_key)
        decrypted = decrypt(encrypted, row_key, column_key)
    except ValueError as error:
        parser.error(str(error))

    print(label)
    print(f"K1 = {row_key}; K2 = {column_key}")
    print("Открытый текст:       ", MESSAGE)
    print("Матрица после записи по K1:")
    for row in matrix:
        print("  " + " ".join(row))
    print("Зашифрованный текст:  ", encrypted)
    print("Расшифрованный текст: ", decrypted)
    print("Проверка:              ", "тексты совпадают." if decrypted == MESSAGE else "ошибка.")


if __name__ == "__main__":
    main()
