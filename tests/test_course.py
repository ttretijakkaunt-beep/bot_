import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from python_learning_app.course import (
    LESSON_BY_ID,
    LESSONS,
    LESSON_GUIDES,
    RunResult,
    check_solution,
    run_python,
)


SOLUTIONS = {
    "first-print": 'print("Привет, мир!")',
    "variables": 'message = "Аня"\nprint(message)',
    "input": 'name = input()\nprint(f"Привет, {name}!")',
    "math": 'first = int(input())\nsecond = int(input())\nprint(first + second)',
    "conditions": (
        'age = int(input())\n'
        'if age >= 18:\n'
        '    print("Доступ разрешён")\n'
        'else:\n'
        '    print("Пока рано")'
    ),
    "loops": 'for number in range(1, 6):\n    print(number)',
    "lists": 'numbers = [4, 7, 2, 9]\nprint(sum(numbers))',
    "functions": (
        'def greet(name):\n'
        '    return f"Привет, {name}!"\n'
        'print(greet("Мир"))'
    ),
    "project": (
        'celsius = float(input())\n'
        'fahrenheit = celsius * 9 / 5 + 32\n'
        'print(fahrenheit)'
    ),
}


class CourseTests(unittest.TestCase):
    def test_course_has_nine_python_lessons(self):
        self.assertEqual(len(LESSONS), 9)
        self.assertEqual(len(LESSON_BY_ID), len(LESSONS))

    def test_every_lesson_has_a_detailed_explanation(self):
        self.assertEqual(set(LESSON_GUIDES), set(LESSON_BY_ID))
        for lesson_id, guide in LESSON_GUIDES.items():
            with self.subTest(lesson=lesson_id):
                self.assertTrue(guide.explanation.strip())
                self.assertTrue(guide.example_code.strip())
                self.assertTrue(guide.example_output.strip())
                self.assertGreaterEqual(len(guide.steps), 3)
                self.assertGreaterEqual(len(guide.parts), 3)
                self.assertTrue(guide.common_mistake.strip())

    def test_f_string_lesson_explains_the_prefix_and_braces_directly(self):
        guide = LESSON_GUIDES["input"]
        details = " ".join(explanation for _part, explanation in guide.parts)
        self.assertIn("префикс форматируемой строки", details)
        self.assertIn("фигурных скобках", details)
        self.assertIn("Без f", details)
        self.assertTrue(guide.comparison_code)
        self.assertTrue(guide.comparison_output)

    def test_all_reference_solutions_pass(self):
        for lesson_id, source in SOLUTIONS.items():
            with self.subTest(lesson=lesson_id):
                lesson = LESSON_BY_ID[lesson_id]
                result = check_solution(lesson, source, lesson.sample_input)
                self.assertTrue(result.passed, result.message)
                self.assertIsNotNone(result.run_result)

    def test_age_checker_accepts_free_wording_and_e_or_yo(self):
        source = (
            'age = int(input())\n'
            'if age >= 18:\n'
            '    print("Проходи, разрешен!")\n'
            'else:\n'
            '    print("Зайди позже")'
        )
        result = check_solution(LESSON_BY_ID["conditions"], source, "15\n")
        self.assertTrue(result.passed, result.message)
        self.assertIn("18", result.run_result.output)
        self.assertIn("17", result.run_result.output)

    def test_age_checker_accepts_a_free_form_prohibition(self):
        source = (
            'age = int(input())\n'
            'if age >= 18:\n'
            '    print("Проход разрешен")\n'
            'else:\n'
            '    print("Не входи")'
        )
        result = check_solution(LESSON_BY_ID["conditions"], source, "18\n")
        self.assertTrue(result.passed, result.message)

    def test_age_checker_rejects_reversed_permission_meaning(self):
        source = (
            'age = int(input())\n'
            'if age >= 18:\n'
            '    print("Нельзя")\n'
            'else:\n'
            '    print("Можно")'
        )
        result = check_solution(LESSON_BY_ID["conditions"], source, "20\n")
        self.assertFalse(result.passed)
        self.assertIn("запрет", result.message)

    def test_age_checker_rejects_same_answer_in_both_branches(self):
        source = (
            'age = int(input())\n'
            'if age >= 18:\n'
            '    print("Можно")\n'
            'else:\n'
            '    print("Можно")'
        )
        result = check_solution(LESSON_BY_ID["conditions"], source, "20\n")
        self.assertFalse(result.passed)
        self.assertIn("одинаковый ответ", result.message)

    def test_runner_reads_program_input(self):
        result = run_python('value = input()\nprint("Ответ:", value)', "42\n")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.output.strip(), "Ответ: 42")

    def test_exe_worker_entry_point_runs_code_without_opening_the_gui(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            script = Path(temporary_directory) / "lesson.py"
            script.write_text('name = input()\nprint(f"Привет, {name}!")', encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "learn_python.py",
                    "--python-start-worker",
                    str(script),
                ],
                input="Мира\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=5,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "Привет, Мира!")

    def test_checker_gives_a_useful_hint_for_missing_loop(self):
        lesson = LESSON_BY_ID["loops"]
        result = check_solution(lesson, 'print("1\\n2\\n3\\n4\\n5")', "")
        self.assertFalse(result.passed)
        self.assertIn("цикл for", result.message)
        self.assertIsNone(result.run_result)

    def test_checker_reports_syntax_errors_before_running(self):
        result = check_solution(LESSON_BY_ID["first-print"], "print(", "")
        self.assertFalse(result.passed)
        self.assertIn("Синтаксическая ошибка", result.message)
        self.assertIsNone(result.run_result)

    def test_runner_stops_output_flood(self):
        result = run_python('print("x" * 100000)', "")
        self.assertTrue(result.output_limited)
        self.assertIn("лимит", result.output)

    def test_check_accepts_integer_or_decimal_temperature_output(self):
        lesson = LESSON_BY_ID["project"]
        source = (
            'celsius = float(input())\n'
            'fahrenheit = celsius * 9 / 5 + 32\n'
            'print(int(fahrenheit))'
        )
        result = check_solution(lesson, source, "25\n")
        self.assertTrue(result.passed, result.message)

    def test_unusable_test_input_is_explained(self):
        lesson = LESSON_BY_ID["math"]
        result = check_solution(lesson, SOLUTIONS["math"], "8\n")
        self.assertFalse(result.passed)
        self.assertIn("входные данные", result.message)


if __name__ == "__main__":
    unittest.main()
