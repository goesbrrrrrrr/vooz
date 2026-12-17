"""Воспроизводимый пример работы с обычным меню ЛР6."""
from unittest.mock import patch
from lab6 import run

# Каждый список — один сеанс. Ноль в конце сеанса возвращает к выбору имени.
SESSIONS = [
    ["Nobody", "4", "5", "1", "1", "3", "2", "0"],  # Boris проверяет доступ к матрице и объектам
    ["1", "5", "3", "1", "1", "4", "5", "0"],   # Admin даёт чтение
    ["4", "1", "1", "2", "1", "3", "3", "1",   # Boris проверяет права
     "2", "2", "0"],
    ["1", "1", "2", "3", "3", "1", "4", "0"],   # Admin проверяет чтение Object2
    ["4", "3", "3", "1", "2", "0"],              # Boris даёт чтение Ивану
    ["2", "1", "3", "0"],                           # Ivan читает Object3
    ["0"],
]


def demo_input(prompt):
    answer = next(answers)
    print(prompt + answer)
    return answer


if __name__ == "__main__":
    answers = iter(answer for session in SESSIONS for answer in session)
    with patch("builtins.input", demo_input):
        run(seed=26)
