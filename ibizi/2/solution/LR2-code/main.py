"""ЛР № 2: шифрование и расшифрование шифром Виженера."""

import argparse


ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DEFAULT_TEXT = "SHIFROVANIE"
DEFAULT_VARIANT = 1  # № 26 в списке: после 25 вариантов отсчёт начинается снова.
# Порядок ключей совпадает с номерами в таблице вариантов (от 1 до 25).
VARIANT_KEYS = (
    "MAGIC", "PRICE", "ALPHA", "EARTH", "DOZER",
    "AMBER", "CABLE", "VIGER", "BOARD", "CHAIR",
    "BARBI", "CRAZY", "HYDRA", "BRIAN", "ENTER",
    "AMEBA", "FALSE", "BIKER", "ADOBE", "CIVIC",
    "BASIS", "FIORD", "GNOME", "HORSE", "FOCUS",
)


def latin_word(value, field_name):
    """Проверяем, что ввод состоит только из латинских букв."""
    value = value.strip()
    if not value or any(letter not in ALPHABET + ALPHABET.lower() for letter in value):
        raise ValueError(f"{field_name}: нужны только латинские буквы A–Z.")
    return value.upper()


def apply_cipher(text, key, *, decrypt=False):
    """Возвращаем новый текст, не меняя исходную строку."""
    text = latin_word(text, "Текст")
    key = latin_word(key, "Ключ")
    result = ""

    for position, letter in enumerate(text):
        # Остаток от деления возвращает нас к началу ключа после его конца.
        key_letter = key[position % len(key)]
        letter_index = ALPHABET.index(letter)
        key_index = ALPHABET.index(key_letter)

        # При шифровании сдвигаемся вперёд, при расшифровании — назад.
        if decrypt:
            result_index = (letter_index - key_index) % len(ALPHABET)
        else:
            result_index = (letter_index + key_index) % len(ALPHABET)

        result += ALPHABET[result_index]

    return result


def make_result(text, key):
    text = latin_word(text, "Текст")
    key = latin_word(key, "Ключ")
    encrypted = apply_cipher(text, key)
    decrypted = apply_cipher(encrypted, key, decrypt=True)
    repeated_key = "".join(key[i % len(key)] for i in range(len(text)))
    status = "совпадает" if text == decrypted else "не совпадает"
    return (
        f"Открытый текст:      {text}\n"
        f"Ключ:                {key}\n"
        f"Повторённый ключ:    {repeated_key}\n"
        f"Зашифрованный текст: {encrypted}\n"
        f"Расшифрованный текст: {decrypted}\n"
        f"Проверка: расшифрованный текст {status} с исходным."
    )


def main():
    parser = argparse.ArgumentParser(description="ЛР № 2. Шифр Виженера")
    parser.add_argument("--text", default=DEFAULT_TEXT, help="Открытый текст")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--variant", type=int, choices=range(1, len(VARIANT_KEYS) + 1))
    group.add_argument("--key", help="Ключ из латинских букв")
    args = parser.parse_args()

    variant = args.variant
    key = args.key
    if key is None:
        if variant is None:
            variant = DEFAULT_VARIANT
        key = VARIANT_KEYS[variant - 1]

    try:
        result = make_result(args.text, key)
    except ValueError as error:
        parser.error(str(error))

    if variant is not None:
        print(f"Вариант: {variant}")
    print(result)


if __name__ == "__main__":
    main()
