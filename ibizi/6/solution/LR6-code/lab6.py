"""ЛР6. Дискреционная модель доступа. Вариант 26."""
import argparse
import random

USERS = ("Admin", "Ivan", "Sergey", "Boris")
NAMES = {name: name for name in USERS}
OBJECTS = ("Object1", "Object2", "Object3")
RIGHTS = {"read": "Чтение", "write": "Запись", "grant": "Передача прав"}
ACTION_MENU = {
    "read": "Прочитать",
    "write": "Записать",
    "grant": "Передать право",
    "rights": "Мои права",
    "matrix": "Матрица прав",
}

# Все восемь вариантов для одной ячейки матрицы.
COMBINATIONS = [
    [], ["read"], ["write"], ["read", "write"],
    ["grant"], ["read", "grant"], ["write", "grant"], ["read", "write", "grant"],
]


def create_matrix(seed=None):
    rng = random.Random(seed)
    matrix = {}
    for user in USERS:
        matrix[user] = {}
        for obj in OBJECTS:
            # У каждой пары свой набор прав. Изменения не затронут другие ячейки.
            if user == "Admin":
                matrix[user][obj] = set(RIGHTS)
            else:
                matrix[user][obj] = set(rng.choice(COMBINATIONS))
    return matrix


def describe(rights):
    if not rights:
        return "Нет прав"
    if rights == set(RIGHTS):
        return "Все права"
    return ", ".join(RIGHTS[key] for key in RIGHTS if key in rights)


def choose(prompt, options, zero="Назад"):
    """Можно ввести номер пункта или его исходное имя, например Boris или read."""
    choices = {key: key for key in options}
    for number, key in enumerate(options, 1):
        choices[str(number)] = key
        print(f"  {number}. {options[key]}")
    print(f"  0. {zero}")
    while True:
        answer = input(prompt + " > ").strip()
        if answer == "exit":
            raise SystemExit
        if answer in ("0", "quit"):
            return None
        if answer in choices:
            return choices[answer]
        if options == NAMES:
            print("Пользователь не найден. Выберите имя из списка.")
        else:
            print(f"Введите номер от 0 до {len(options)}.")


def show_rights(matrix, user):
    print(f"\nПрава пользователя {user}")
    for obj in OBJECTS:
        print(f"  {obj}  —  {describe(matrix[user][obj])}")


def show_matrix(matrix, user):
    if user != "Admin":
        print("Отказ. Матрица прав доступна только администратору.")
        return
    print("Имя".ljust(10) + "".join(obj.ljust(24) for obj in OBJECTS))
    for name in USERS:
        cells = [describe(matrix[name][obj]) for obj in OBJECTS]
        print(name.ljust(10) + "".join(cell.ljust(24) for cell in cells))


def operate(matrix, user, action):
    obj = choose("Выберите объект", {name: name for name in OBJECTS})
    if not obj:
        return

    # Для любой операции сначала проверяем право на выбранный объект.
    rights = matrix[user][obj]
    if action not in rights:
        print(f"Отказ. {obj} — нет права «{RIGHTS[action]}».")
        return

    # Чтение и запись моделируем без хранения содержимого объектов.
    if action in ("read", "write"):
        print("Операция прошла успешно.")
    elif action == "grant":
        right = choose("Выберите право", RIGHTS)
        if not right:
            return
        if right not in rights:
            print("Отказ. Нельзя передать право, которого у вас нет.")
            return

        recipient = choose("Выберите получателя", NAMES)
        if not recipient:
            return
        # Добавляем одно право. Все прежние права обоих пользователей сохраняются.
        target = matrix[recipient][obj]
        if right in target:
            print(f"У {recipient} уже есть это право.")
            return
        target.add(right)
        print(f"{recipient} получил право «{RIGHTS[right]}» на {obj}.")


def run(seed=None):
    # Создаём матрицу один раз, чтобы права сохранялись при смене пользователя.
    matrix = create_matrix(seed)
    while True:
        print("\nВход в систему")
        user = choose("Номер или имя", NAMES, "Завершить программу")
        if not user:
            return
        show_rights(matrix, user)

        while True:
            print(f"\n{user} · Действия")
            action = choose("Ваш выбор", ACTION_MENU, "Сменить пользователя")
            if not action:
                break
            if action == "rights":
                show_rights(matrix, user)
            elif action == "matrix":
                show_matrix(matrix, user)
            else:
                operate(matrix, user, action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, help="Число для повторения той же матрицы прав")
    try:
        run(parser.parse_args().seed)
    except (EOFError, KeyboardInterrupt):
        print("\nРабота завершена.")
