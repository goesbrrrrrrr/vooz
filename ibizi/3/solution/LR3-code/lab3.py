"""ЛР №3. Учебная реализация RSA без криптографических библиотек."""

import argparse

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Номер варианта → (p, q, открытое сообщение), по таблице преподавателя.
VARIANTS = {
    1: (3, 19, "MAGIC"),
    2: (5, 17, "PRICE"),
    3: (7, 13, "ALPHA"),
    4: (11, 7, "EARTH"),
    5: (13, 5, "DOZER"),
    6: (17, 3, "AMBER"),
    7: (19, 5, "CABLE"),
    8: (3, 17, "VIGER"),
    9: (5, 19, "BOARD"),
    10: (7, 11, "CHAIR"),
    11: (11, 3, "BARBI"),
    12: (13, 5, "CRAZY"),
    13: (17, 5, "HYDRA"),
    14: (19, 3, "BRIAN"),
    15: (3, 11, "ENTER"),
    16: (5, 13, "AMEBA"),
    17: (7, 11, "FALSE"),
    18: (11, 5, "BIKER"),
    19: (13, 3, "ADOBE"),
    20: (17, 5, "CIVIC"),
    21: (19, 3, "BASIS"),
    22: (3, 17, "FIORD"),
    23: (5, 19, "GNOME"),
    24: (7, 13, "HORSE"),
    25: (11, 7, "FOCUS"),
}


def gcd(a: int, b: int) -> int:
    """НОД по алгоритму Евклида."""
    while b != 0:
        remainder = a % b
        a = b
        b = remainder
    return a


def is_prime(number: int) -> bool:
    """Проверка простоты перебором делителей до квадратного корня."""
    if number < 2:
        return False

    divisor = 2
    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 1
    return True


def make_keys(p: int, q: int) -> tuple[int, int, int, int]:
    """Вычисляет n, φ(n), e и d по двум разным простым числам."""
    if p == q or not is_prime(p) or not is_prime(q):
        raise ValueError("p и q должны быть разными простыми числами.")

    n = p * q
    phi = (p - 1) * (q - 1)
    if n <= len(ALPHABET):
        raise ValueError("n должно быть больше максимального кода буквы (26).")

    # Ищем наименьшее допустимое e: 1 < e < φ(n), НОД(e, φ(n)) = 1.
    for e in range(2, phi):
        if gcd(e, phi) == 1:
            break
    else:
        raise ValueError("Не удалось подобрать открытую экспоненту e.")

    # Табличные числа малы: проще всего проверить d по определению.
    for d in range(1, phi):
        if (e * d) % phi == 1:
            return n, phi, e, d
    raise ValueError("Не удалось найти обратное число d.")


def modular_power(base: int, exponent: int, modulus: int) -> int:
    """Вычисляет степень по модулю через последовательное умножение."""
    result = 1
    for _ in range(exponent):
        # Остаток можно брать на каждом шаге: итоговый остаток не меняется.
        result = (result * base) % modulus
    return result


def encode(message: str) -> list[int]:
    """A → 1, B → 2, …, Z → 26, как в примере из методички."""
    if not message or any(letter not in ALPHABET for letter in message):
        raise ValueError("Сообщение должно содержать только буквы A–Z.")
    return [ALPHABET.index(letter) + 1 for letter in message]


def decode(codes: list[int]) -> str:
    """Обратное преобразование кодов в буквы."""
    if any(not 1 <= code <= len(ALPHABET) for code in codes):
        raise ValueError("Коды букв должны лежать в пределах от 1 до 26.")
    return "".join(ALPHABET[code - 1] for code in codes)


def encrypt(codes: list[int], e: int, n: int) -> list[int]:
    """Шифрует каждый числовой блок: C = M**e % n."""
    return [modular_power(code, e, n) for code in codes]


def decrypt(ciphertext: list[int], d: int, n: int) -> list[int]:
    """Расшифровывает каждый числовой блок: M = C**d % n."""
    return [modular_power(block, d, n) for block in ciphertext]


def main() -> None:
    parser = argparse.ArgumentParser(description="ЛР №3: учебный алгоритм RSA.")
    parser.add_argument("variant", type=int, choices=VARIANTS, nargs="?",
                        default=1, metavar="1–25",
                        help="номер варианта из таблицы (по умолчанию 1)")
    variant = parser.parse_args().variant

    p, q, message = VARIANTS[variant]
    n, phi, e, d = make_keys(p, q)
    codes = encode(message)
    ciphertext = encrypt(codes, e, n)
    restored = decode(decrypt(ciphertext, d, n))

    print(f"Лабораторная работа №3. RSA. Вариант {variant}")
    print(f"p = {p}, q = {q}")
    print(f"n = {n}, φ(n) = {phi}, e = {e}, d = {d}")
    print(f"Открытый ключ (e, n): ({e}, {n})")
    print(f"Закрытый ключ (d, n): ({d}, {n})")
    print(f"Открытое сообщение:       {message}")
    print("Коды букв:", *codes)
    print("Зашифрованное сообщение:", *ciphertext)
    print(f"Расшифрованное сообщение: {restored}")
    print("Проверка:", "сообщение совпало" if restored == message else "не совпало")


if __name__ == "__main__":
    main()
