"""Проверки матрицы прав и диалога ЛР6."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from lab6 import OBJECTS, RIGHTS, USERS, create_matrix, operate, run


def dialog(function, answers, *args):
    output = io.StringIO()
    with patch("builtins.input", side_effect=answers), redirect_stdout(output):
        function(*args)
    return output.getvalue()


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.matrix = create_matrix(26)

    def action(self, user, command, *answers):
        return dialog(operate, answers, self.matrix, user, command)

    def test_variant_and_admin(self):
        self.assertEqual(len(self.matrix), 4)
        for user in USERS:
            self.assertEqual(len(self.matrix[user]), 3)
        for obj in OBJECTS:
            self.assertEqual(self.matrix["Admin"][obj], set(RIGHTS))

    def test_all_eight_initial_combinations(self):
        seen = set()
        for seed in range(100):
            rights = create_matrix(seed)["Ivan"]["Object1"]
            self.assertTrue(rights.issubset(RIGHTS))
            seen.add(frozenset(rights))
        self.assertEqual(len(seen), 8)

    def test_read_and_write(self):
        self.assertIn("Отказ", self.action("Boris", "read", "1"))
        self.assertIn("Отказ", self.action("Boris", "write", "1"))
        self.assertIn("Операция прошла успешно.", self.action("Boris", "write", "2"))
        self.assertIn("Операция прошла успешно.", self.action("Admin", "read", "2"))
        self.assertEqual(self.matrix, create_matrix(26))

    def test_grant_preserves_other_rights(self):
        self.action("Admin", "grant", "2", "1", "4")
        self.assertEqual(self.matrix["Boris"]["Object2"], {"read", "write"})
        self.assertEqual(self.matrix["Admin"]["Object2"], set(RIGHTS))
        self.assertEqual(self.matrix["Sergey"]["Object2"], {"write"})
        self.assertIn("уже есть", self.action("Admin", "grant", "2", "1", "4"))

    def test_grant_denials_do_not_change_matrix(self):
        self.assertIn("Отказ", self.action("Boris", "grant", "2"))
        self.assertIn("Отказ", self.action("Boris", "grant", "3", "1"))
        self.assertEqual(self.matrix, create_matrix(26))

    def test_delegation_of_grant(self):
        self.action("Admin", "grant", "2", "3", "4")
        self.action("Boris", "grant", "2", "2", "Sergey")
        self.assertEqual(self.matrix["Sergey"]["Object2"], {"write"})
        self.action("Boris", "grant", "2", "3", "Sergey")
        self.assertEqual(self.matrix["Sergey"]["Object2"], {"write", "grant"})

    def test_back_and_invalid_choice(self):
        self.action("Admin", "write", "9", "0")
        self.action("Admin", "grant", "1", "0")
        self.action("Admin", "grant", "1", "1", "0")
        self.assertEqual(self.matrix, create_matrix(26))

    def test_switch_user_and_read(self):
        answers = ["1", "3", "1", "1", "4", "0",
                   "4", "1", "1", "0", "0"]
        output = dialog(run, answers, 26)
        self.assertIn("Boris получил", output)
        self.assertEqual(output.count("Операция прошла успешно."), 1)

    def test_admin_only_matrix_and_old_commands(self):
        output = dialog(run, ["Nobody", "Boris", "matrix", "rights", "quit", "0"], 26)
        self.assertIn("Пользователь не найден", output)
        self.assertIn("Матрица прав доступна только администратору", output)
        self.assertNotIn("Sergey    ", output)
        output = dialog(run, ["Admin", "matrix", "read", "1", "quit", "0"], 26)
        self.assertIn("Sergey    ", output)
        self.assertIn("Операция прошла успешно.", output)

    def test_rights_once_per_login_and_on_request(self):
        output = dialog(run, ["Boris", "1", "1", "2", "0", "3", "2", "5", "0", "0"], 26)
        self.assertEqual(output.count("Права пользователя Boris"), 1)
        self.assertEqual(output.count("Object1  —  Нет прав"), 1)
        self.assertLess(output.index("Права пользователя Boris"), output.index("1. Прочитать"))
        output = dialog(run, ["Boris", "4", "0", "Ivan", "0", "Boris", "0", "0"], 26)
        self.assertEqual(output.count("Права пользователя Boris"), 3)
        self.assertEqual(output.count("Права пользователя Ivan"), 1)

    def test_menu_after_each_action(self):
        output = dialog(run, ["Admin", "4", "1", "1", "2", "0", "0", "0"], 26)
        self.assertEqual(output.count("1. Прочитать"), 4)
        self.assertNotIn("6. Список действий", output)
        self.assertEqual(output.count("Права пользователя Admin"), 2)

    def test_matrix_option_for_every_user(self):
        for user in USERS:
            with self.subTest(user=user):
                output = dialog(run, [user, "5", "0", "0"], 26)
                self.assertEqual(output.count("5. Матрица прав"), 2)
                self.assertEqual("Имя       Object1" in output, user == "Admin")
                self.assertEqual("Отказ." in output, user != "Admin")


if __name__ == "__main__":
    unittest.main(verbosity=2)
