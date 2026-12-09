"""Учебные задания и проверка решений для курса Python."""

from __future__ import annotations

import ast
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class RunResult:
    """Результат запуска ученического кода в отдельном процессе."""

    output: str
    returncode: int
    timed_out: bool = False
    output_limited: bool = False


@dataclass(frozen=True)
class CheckResult:
    """Итог проверки упражнения."""

    passed: bool
    message: str
    run_result: RunResult | None = None


ExpectedOutput = Callable[[str], str | None]


@dataclass(frozen=True)
class Lesson:
    id: str
    title: str
    subtitle: str
    concept: str
    task: str
    hint: str
    starter_code: str
    sample_input: str
    expected_for_input: ExpectedOutput
    required_nodes: tuple[str, ...] = ()
    required_calls: tuple[str, ...] = ()
    required_names: tuple[str, ...] = ()
    required_assignments: tuple[str, ...] = ()
    required_operators: tuple[str, ...] = ()
    duration: str = "5 минут"
    semantic_check: str = ""
    section: str = "Основы"
    required_if_count: int = 0
    additional_test_inputs: tuple[str, ...] = ()


@dataclass(frozen=True)
class LessonGuide:
    """Подробный разбор с примером, пошаговым объяснением и типичной ошибкой."""

    explanation: str
    example_code: str
    example_input: str
    example_output: str
    steps: tuple[str, ...]
    parts: tuple[tuple[str, str], ...]
    common_mistake: str
    comparison_code: str = ""
    comparison_output: str = ""
    comparison_explanation: str = ""


def _fixed_output(value: str) -> ExpectedOutput:
    return lambda _stdin: value


def _first_line(stdin: str) -> str | None:
    lines = stdin.splitlines()
    return lines[0] if lines else None


def _greeting_output(stdin: str) -> str | None:
    name = _first_line(stdin)
    return None if name is None else f"Привет, {name}!"


def _sum_output(stdin: str) -> str | None:
    parts = stdin.split()
    if len(parts) < 2:
        return None
    try:
        return str(int(parts[0]) + int(parts[1]))
    except ValueError:
        return None


def _division_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        number = int(line)
    except ValueError:
        return None
    return f"{number // 5}\n{number % 5}"


def _age_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        age = int(line)
    except ValueError:
        return None
    return "Доступ разрешён" if age >= 18 else "Пока рано"


def _fahrenheit_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        celsius = float(line)
    except ValueError:
        return None
    if not math.isfinite(celsius):
        return None
    return str(celsius * 9 / 5 + 32)


def _plus_half_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        value = float(line)
    except ValueError:
        return None
    return str(value + 0.5) if math.isfinite(value) else None


def _score_output(stdin: str) -> str | None:
    lines = stdin.splitlines()
    if len(lines) < 2:
        return None
    try:
        score = int(lines[1])
    except ValueError:
        return None
    return f"{lines[0]}: {score} очков"


def _adult_boolean_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        age = int(line)
    except ValueError:
        return None
    return str(age >= 18)


def _grade_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        score = int(line)
    except ValueError:
        return None
    if score >= 90:
        return "Отлично"
    if score >= 70:
        return "Хорошо"
    return "Нужно потренироваться"


def _entry_gate_output(stdin: str) -> str | None:
    lines = stdin.splitlines()
    if len(lines) < 2:
        return None
    try:
        age = int(lines[0])
    except ValueError:
        return None
    has_ticket = lines[1].strip().casefold() in {"да", "yes", "y"}
    return "Проходи!" if age >= 18 and has_ticket else "Нужны билет и возраст 18+"


def _uppercase_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    return None if line is None else line.strip().upper()


def _first_last_character_output(stdin: str) -> str | None:
    word = _first_line(stdin)
    if not word:
        return None
    return f"{word[0]}\n{word[-1]}"


def _product_output(stdin: str) -> str | None:
    lines = stdin.splitlines()
    if len(lines) < 2:
        return None
    try:
        price = float(lines[0])
        count = int(lines[1])
    except ValueError:
        return None
    if not math.isfinite(price):
        return None
    return str(price * count)


def _discount_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    try:
        total = float(line)
    except ValueError:
        return None
    if not math.isfinite(total):
        return None
    return str(total * 0.9 if total >= 1000 else total)


_CORE_LESSONS: tuple[Lesson, ...] = (
    Lesson(
        id="first-print",
        title="Привет, Python!",
        subtitle="Запусти свою первую команду и выведи текст на экран.",
        concept=(
            "Команда print(...) показывает результат в окне программы. "
            "Текст нужно заключить в кавычки: одинарные или двойные."
        ),
        task="Выведи в результат ровно эту фразу: «Привет, мир!»",
        hint='Передай текст в print: print("Привет, мир!").',
        starter_code="# Напиши здесь свою первую команду\n",
        sample_input="",
        expected_for_input=_fixed_output("Привет, мир!"),
        required_calls=("print",),
        duration="3 минуты",
    ),
    Lesson(
        id="variables",
        title="Переменные",
        subtitle="Сохрани значение под именем и используй его в коде.",
        concept=(
            "Переменная — это имя для значения. Например, name = \"Аня\" "
            "сохраняет текст, а print(name) выводит его без кавычек."
        ),
        task='Создай переменную message со значением «Аня» и выведи её.',
        hint='Сначала напиши message = "Аня", затем print(message).',
        starter_code="# Создай переменную message\n\n# Выведи её значение\n",
        sample_input="",
        expected_for_input=_fixed_output("Аня"),
        required_calls=("print",),
        required_names=("message",),
        required_assignments=("message",),
        duration="5 минут",
    ),
    Lesson(
        id="input",
        title="Ввод с клавиатуры",
        subtitle="Научи программу отвечать на то, что вводит человек.",
        concept=(
            "input() читает одну строку ввода. Полученное значение можно "
            "сохранить в переменную, а f-строка помогает вставить его в текст."
        ),
        task="Прочитай имя с помощью input() и выведи приветствие вида «Привет, Мира!».",
        hint='Используй name = input(), затем print(f"Привет, {name}!").',
        starter_code="# input() прочитает строку из поля «Ввод» ниже\n\n",
        sample_input="Мира\n",
        expected_for_input=_greeting_output,
        required_calls=("input", "print"),
        duration="5 минут",
    ),
    Lesson(
        id="math",
        title="Числа и вычисления",
        subtitle="Прочитай два числа, сложи их и покажи ответ.",
        concept=(
            "input() возвращает текст, поэтому для вычислений его нужно "
            "превратить в число. int(input()) читает целое число; оператор + складывает."
        ),
        task="Считай два целых числа (по одному на строку), сложи их и выведи сумму.",
        hint="Два раза используй int(input()), затем выведи первое число + второе.",
        starter_code=(
            "# В поле «Ввод» уже есть два числа: 8 и 5\n"
            "# Прочитай их через int(input()), сложи и выведи сумму\n"
        ),
        sample_input="8\n5\n",
        expected_for_input=_sum_output,
        required_calls=("input", "print"),
        required_operators=("Add",),
        duration="6 минут",
    ),
    Lesson(
        id="conditions",
        title="Условия if и else",
        subtitle="Добавь программе выбор: что делать при разных условиях.",
        concept=(
            "Условие if проверяет выражение. Если оно истинно, выполняется один блок; "
            "иначе срабатывает else. В Python блоки обозначаются отступами."
        ),
        task=(
            "Прочитай возраст. Если ему 18 или больше — выведи сообщение, что можно пройти. "
            "Иначе сообщи, что пока нельзя. Формулировки выбери сам — важен смысл."
        ),
        hint="Сравни age >= 18. После if и else поставь двоеточие, строки кода внутри отступи на 4 пробела.",
        starter_code="age = int(input())\n\n# Добавь условие if / else\n",
        sample_input="20\n",
        expected_for_input=_age_output,
        required_nodes=("If",),
        required_calls=("input", "print"),
        required_operators=("GtE",),
        duration="7 минут",
        semantic_check="age_gate",
    ),
    Lesson(
        id="loops",
        title="Цикл for",
        subtitle="Повтори действие несколько раз без копирования строк.",
        concept=(
            "Цикл for проходит по значениям по очереди. range(1, 6) создаёт числа "
            "от 1 до 5: правая граница не включается."
        ),
        task="С помощью цикла выведи числа от 1 до 5 — каждое на новой строке.",
        hint="Попробуй: for number in range(1, 6): — и внутри цикла напечатай number.",
        starter_code="# Повтори print(...) пять раз с помощью цикла for\n",
        sample_input="",
        expected_for_input=_fixed_output("1\n2\n3\n4\n5"),
        required_nodes=("For",),
        required_calls=("range", "print"),
        duration="6 минут",
    ),
    Lesson(
        id="lists",
        title="Списки",
        subtitle="Собери несколько значений в одну удобную коллекцию.",
        concept=(
            "Список хранит несколько значений в квадратных скобках: numbers = [4, 7, 2]. "
            "Функция sum(numbers) складывает все числа из списка."
        ),
        task="Создай список [4, 7, 2, 9] и выведи сумму его чисел.",
        hint="Назови список numbers, а затем вызови print(sum(numbers)).",
        starter_code="# Создай список numbers и выведи сумму его элементов\n",
        sample_input="",
        expected_for_input=_fixed_output("22"),
        required_nodes=("List",),
        required_calls=("sum", "print"),
        duration="6 минут",
    ),
    Lesson(
        id="functions",
        title="Функции",
        subtitle="Упакуй повторно используемый кусочек программы в функцию.",
        concept=(
            "Функция начинается с def. Параметр получает значение при вызове, "
            "а return возвращает результат туда, где функцию вызвали."
        ),
        task=(
            'Создай функцию greet(name), которая возвращает приветствие. '
            'Вызови её для имени «Мир» и выведи результат.'
        ),
        hint='Напиши def greet(name):, верни f-строку через return, затем print(greet("Мир")).',
        starter_code="# Определи функцию greet(name)\n\n# Верни из неё приветствие и выведи результат вызова\n",
        sample_input="",
        expected_for_input=_fixed_output("Привет, Мир!"),
        required_nodes=("FunctionDef", "Return"),
        required_calls=("greet", "print"),
        duration="7 минут",
    ),
    Lesson(
        id="project",
        title="Мини-проект: температура",
        subtitle="Собери ввод, вычисления и вывод в маленькую программу.",
        concept=(
            "Для чисел с дробной частью используй float(input()). "
            "Формула перевода из градусов Цельсия в Фаренгейты: °F = °C × 9 / 5 + 32."
        ),
        task=(
            "Прочитай температуру в °C, вычисли градусы Fahrenheit по формуле "
            "выше и выведи результат. Пример: 25 °C → 77 °F."
        ),
        hint="Сохрани float(input()) в переменную, вычисли формулу и передай результат в print().",
        starter_code="# Переведи число из °C в °F: умножь на 9, раздели на 5 и прибавь 32\n",
        sample_input="25\n",
        expected_for_input=_fahrenheit_output,
        required_nodes=("BinOp",),
        required_calls=("input", "print"),
        required_operators=("Mult", "Div", "Add"),
        duration="10 минут",
    ),
)


def _password_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    return "Пароль подходит" if len(line) >= 8 else "Слишком короткий пароль"


def _quiz_output(stdin: str) -> str | None:
    line = _first_line(stdin)
    if line is None:
        return None
    return "Верно!" if line.strip() == "42" else "Попробуй ещё раз"


EXTRA_LESSONS: tuple[Lesson, ...] = (
    Lesson(
        id="multiple-lines",
        title="Несколько строк вывода",
        subtitle="Выводи результат аккуратно — по строке за раз.",
        concept="Каждый вызов print() по умолчанию завершает вывод переводом строки. Поэтому несколько команд print показывают несколько отдельных строк.",
        task="Выведи две строки: «Я учу Python» и затем «Шаг за шагом».",
        hint='Напиши два вызова: print("Я учу Python") и print("Шаг за шагом").',
        starter_code="# Выведи две фразы на отдельных строках\n",
        sample_input="",
        expected_for_input=_fixed_output("Я учу Python\nШаг за шагом"),
        required_calls=("print",),
        duration="3 минуты",
        section="Первые шаги",
    ),
    Lesson(
        id="update-variable",
        title="Измени значение переменной",
        subtitle="Используй сохранённое число и обнови его.",
        concept="Знак = присваивает переменной новое значение. В выражении score = score + 3 Python сначала берёт старое значение score, прибавляет 3, а затем сохраняет результат обратно.",
        task="Сохрани 5 в переменной score, прибавь к ней 3 и выведи итог.",
        hint="Сделай два присваивания: score = 5, а затем score = score + 3.",
        starter_code="# Создай score, увеличь его на 3 и выведи\n",
        sample_input="",
        expected_for_input=_fixed_output("8"),
        required_calls=("print",),
        required_names=("score",),
        required_assignments=("score",),
        required_operators=("Add",),
        duration="4 минуты",
        section="Первые шаги",
    ),
    Lesson(
        id="division-remainder",
        title="Деление и остаток",
        subtitle="Узнай, сколько целых групп поместится и что останется.",
        concept="Оператор // делит нацело, а % находит остаток. Например, 17 // 5 равно 3, а 17 % 5 равно 2: три пятёрки занимают 15, ещё 2 остаются.",
        task="Прочитай число и выведи отдельно результат деления на 5 нацело и остаток.",
        hint="Прочитай число через int(input()). Выведи number // 5, затем number % 5.",
        starter_code="# Ввод: 17. Выведи целое частное и остаток при делении на 5\n",
        sample_input="17\n",
        expected_for_input=_division_output,
        required_calls=("input", "int", "print"),
        required_operators=("FloorDiv", "Mod"),
        duration="5 минут",
        section="Числа и ввод",
    ),
    Lesson(
        id="types",
        title="Целые и дробные числа",
        subtitle="Преобразуй ввод, чтобы Python мог считать.",
        concept="input() возвращает текст. int(...) превращает его в целое число, а float(...) — в число с дробной частью. Здесь используем float, чтобы не потерять десятичные значения.",
        task="Прочитай дробное число, прибавь к нему 0.5 и выведи результат.",
        hint="Сохрани float(input()) в value, затем выведи value + 0.5.",
        starter_code="# Для примера введено 2.5. Преобразуй его через float()\n",
        sample_input="2.5\n",
        expected_for_input=_plus_half_output,
        required_calls=("input", "float", "print"),
        required_operators=("Add",),
        required_assignments=("value",),
        duration="5 минут",
        section="Числа и ввод",
        additional_test_inputs=("5.25\n",),
    ),
    Lesson(
        id="formatting",
        title="Собери текст из переменных",
        subtitle="Подставь имя и число в одну понятную строку.",
        concept="Форматированная строка начинается с буквы f перед кавычкой. Внутри фигурных скобок Python подставляет значения переменных — так можно смешать обычный текст и числа.",
        task="Прочитай имя и количество очков, затем выведи: «Лена: 12 очков» (подставь введённые значения).",
        hint='Считай name и points = int(input()), затем используй print(f"{name}: {points} очков").',
        starter_code="# Сначала будет имя, затем число очков\n",
        sample_input="Лена\n12\n",
        expected_for_input=_score_output,
        required_calls=("input", "int", "print"),
        required_names=("name", "points"),
        required_assignments=("name", "points"),
        duration="5 минут",
        section="Числа и ввод",
    ),
    Lesson(
        id="comparisons",
        title="Сравнения дают True или False",
        subtitle="Задай вопрос числу и получи логический ответ.",
        concept="Сравнение — это выражение, которое отвечает True (истина) или False (ложь). Оператор >= означает «больше или равно»: 18 подходит, а 17 — нет.",
        task="Прочитай возраст и выведи результат сравнения: возраст не меньше 18? Напечатай True или False.",
        hint="Вызови print(age >= 18). Здесь if пока не нужен: само сравнение возвращает True или False.",
        starter_code="# Прочитай возраст и выведи результат сравнения\n",
        sample_input="18\n",
        expected_for_input=_adult_boolean_output,
        required_calls=("input", "int", "print"),
        required_operators=("GtE",),
        duration="4 минуты",
        section="Условия и циклы",
        additional_test_inputs=("16\n",),
    ),
    Lesson(
        id="elif",
        title="Несколько вариантов: elif",
        subtitle="Выбери одно действие из нескольких.",
        concept="elif означает «иначе, если». Python проверяет условия сверху вниз и выполняет только первую подходящую ветку. Поэтому более высокий порог оценки нужно проверять раньше.",
        task="Прочитай балл. От 90 выведи «Отлично», от 70 — «Хорошо», иначе — «Нужно потренироваться». Проверка также запускает баллы 95 и 45.",
        hint="Используй if score >= 90, затем elif score >= 70 и в конце else. Для 45 должна выполниться ветка else.",
        starter_code="# В поле ввода стоит 82. Добавь три варианта оценки\n",
        sample_input="82\n",
        expected_for_input=_grade_output,
        required_nodes=("If",),
        required_calls=("input", "int", "print"),
        required_operators=("GtE",),
        required_if_count=2,
        duration="6 минут",
        section="Условия и циклы",
        additional_test_inputs=("95\n", "45\n"),
    ),
    Lesson(
        id="logic",
        title="Объедини условия: and",
        subtitle="Разреши действие, только когда верны оба условия.",
        concept="Оператор and соединяет проверки: результат True только тогда, когда обе части истинны. Для прохода нужны и возраст от 18 лет, и билет.",
        task="Прочитай возраст и наличие билета («да» или «нет»). Разреши проход только взрослому с билетом.",
        hint='Проверь age >= 18 and ticket == "да" внутри if.',
        starter_code="# Ввод: сначала возраст, затем «да» или «нет»\n",
        sample_input="20\nда\n",
        expected_for_input=_entry_gate_output,
        required_nodes=("If",),
        required_calls=("input", "int", "print"),
        required_operators=("GtE", "And", "Eq"),
        duration="7 минут",
        section="Условия и циклы",
        additional_test_inputs=("20\nнет\n", "16\nда\n"),
    ),
    Lesson(
        id="range-step",
        title="Шаг цикла и обратный отсчёт",
        subtitle="Настрой начало, конец и размер шага в range().",
        concept="У range(start, stop, step) три части: начало, невключённая граница и шаг. Отрицательный шаг двигает числа назад; range(10, 0, -2) даёт 10, 8, 6, 4, 2.",
        task="Выведи обратный отсчёт: 10, 8, 6, 4, 2 — каждое число на новой строке.",
        hint="Используй for number in range(10, 0, -2): и выведи number внутри цикла.",
        starter_code="# Выведи обратный отсчёт с шагом 2\n",
        sample_input="",
        expected_for_input=_fixed_output("10\n8\n6\n4\n2"),
        required_nodes=("For",),
        required_calls=("range", "print"),
        duration="5 минут",
        section="Условия и циклы",
    ),
    Lesson(
        id="while",
        title="Цикл while",
        subtitle="Повторяй команды, пока условие остаётся истинным.",
        concept="Цикл while проверяет условие перед каждым повтором. Если условие истинно, выполняется тело цикла. Важно менять счётчик внутри, иначе цикл может не закончиться.",
        task="С помощью while выведи числа от 1 до 5 по порядку.",
        hint="Начни с number = 1. Пока number <= 5, напечатай число и увеличь его на 1.",
        starter_code="# Создай счётчик number и напиши цикл while\n",
        sample_input="",
        expected_for_input=_fixed_output("1\n2\n3\n4\n5"),
        required_nodes=("While",),
        required_calls=("print",),
        required_operators=("LtE", "Add"),
        required_assignments=("number",),
        duration="6 минут",
        section="Условия и циклы",
    ),
    Lesson(
        id="accumulator",
        title="Накопи сумму в цикле",
        subtitle="Используй переменную, которая собирает результат шаг за шагом.",
        concept="Накопитель — переменная, в которой хранится промежуточный итог. Начни с нуля, а на каждом шаге прибавляй очередное число. После цикла в total будет сумма.",
        task="Сложи все числа от 1 до 5 с помощью for и выведи сумму 15.",
        hint="Задай total = 0; внутри for увеличивай total на number.",
        starter_code="# Сложи числа от 1 до 5 через накопитель total\n",
        sample_input="",
        expected_for_input=_fixed_output("15"),
        required_nodes=("For",),
        required_calls=("range", "print"),
        required_names=("number", "total"),
        required_assignments=("total",),
        required_operators=("Add",),
        duration="6 минут",
        section="Условия и циклы",
    ),
    Lesson(
        id="strings",
        title="Измени текст методом",
        subtitle="Преврати введённое слово в заглавные буквы.",
        concept="Строка — это текст. У строк есть методы: upper() возвращает новую строку заглавными буквами, а strip() убирает пробелы по краям. Методы вызывают через точку после строки.",
        task="Прочитай слово, убери случайные пробелы по краям и выведи его заглавными буквами.",
        hint="Используй word = input().strip(), затем print(word.upper()).",
        starter_code="# Попробуй ввод «python»\n",
        sample_input="python\n",
        expected_for_input=_uppercase_output,
        required_calls=("input", "strip", "upper", "print"),
        duration="5 минут",
        section="Текст и коллекции",
        additional_test_inputs=("  Привет  \n",),
    ),
    Lesson(
        id="string-index",
        title="Возьми символ из строки",
        subtitle="Обращайся к символам по их позиции.",
        concept="В Python нумерация начинается с нуля: word[0] — первый символ. Индекс -1 означает последний символ. Квадратные скобки здесь обращаются к элементу строки.",
        task="Прочитай слово и выведи его первую, а затем последнюю букву.",
        hint="Используй print(word[0]) и print(word[-1]).",
        starter_code="# Для слова Python ответом будут P и n\n",
        sample_input="Python\n",
        expected_for_input=_first_last_character_output,
        required_nodes=("Subscript",),
        required_calls=("input", "print"),
        duration="5 минут",
        section="Текст и коллекции",
        additional_test_inputs=("книга\n",),
    ),
    Lesson(
        id="list-edit",
        title="Добавь элемент в список",
        subtitle="Измени список после создания.",
        concept="Список можно менять. Метод append(value) добавляет один элемент в конец. Важно: append изменяет исходный список, поэтому после вызова можно вывести уже обновлённый список.",
        task="Создай numbers = [3, 5, 8], добавь число 13 методом append и выведи весь список.",
        hint="Напиши numbers.append(13), а затем print(numbers).",
        starter_code="# Создай список, добавь 13 и выведи его\n",
        sample_input="",
        expected_for_input=_fixed_output("[3, 5, 8, 13]"),
        required_nodes=("List",),
        required_calls=("append", "print"),
        duration="5 минут",
        section="Текст и коллекции",
    ),
    Lesson(
        id="list-loop",
        title="Перебери список циклом",
        subtitle="Выполни действие для каждого элемента коллекции.",
        concept="Цикл for может обходить список напрямую. На каждом шаге переменная цикла получает следующий элемент, поэтому не нужно вручную считать индексы.",
        task="Создай список цветов и выведи каждый цвет на отдельной строке в том же порядке.",
        hint='Используй for color in colors: и внутри цикла print(color).',
        starter_code="# Выведи каждый элемент списка по очереди\n",
        sample_input="",
        expected_for_input=_fixed_output("красный\nзелёный\nсиний"),
        required_nodes=("List", "For"),
        required_calls=("print",),
        required_names=("colors",),
        duration="5 минут",
        section="Текст и коллекции",
    ),
    Lesson(
        id="dictionaries",
        title="Словарь: ключ и значение",
        subtitle="Свяжи названия с данными и найди значение по ключу.",
        concept="Словарь хранит пары «ключ: значение» в фигурных скобках. По ключу можно быстро найти соответствующее значение: prices[\"груша\"] вернёт цену груши.",
        task="Создай словарь цен: яблоко — 30, груша — 25. Выведи цену груши.",
        hint='Используй prices = {"яблоко": 30, "груша": 25}, затем print(prices["груша"]).',
        starter_code="# Создай словарь prices и найди цену груши\n",
        sample_input="",
        expected_for_input=_fixed_output("25"),
        required_nodes=("Dict", "Subscript"),
        required_calls=("print",),
        duration="6 минут",
        section="Текст и коллекции",
    ),
    Lesson(
        id="collection-tools",
        title="Полезные функции для списка",
        subtitle="Узнай длину, минимум и максимум коллекции.",
        concept="len(list) возвращает количество элементов. min(list) находит наименьший элемент, а max(list) — наибольший. Это готовые встроенные функции Python.",
        task="Для списка [3, 8, 4, 10] выведи количество, наименьшее и наибольшее числа через пробел.",
        hint="Вызови print(len(numbers), min(numbers), max(numbers)).",
        starter_code="# Создай numbers = [3, 8, 4, 10] и используй три функции\n",
        sample_input="",
        expected_for_input=_fixed_output("4 3 10"),
        required_nodes=("List",),
        required_calls=("len", "min", "max", "print"),
        duration="5 минут",
        section="Текст и коллекции",
    ),
    Lesson(
        id="function-parameters",
        title="Функция с двумя параметрами",
        subtitle="Передай функции несколько значений для вычисления.",
        concept="У функции может быть несколько параметров, разделённых запятыми. При вызове аргументы передаются в том же порядке. Здесь width и height получат числа и станут сторонами прямоугольника.",
        task="Создай rectangle_area(width, height), которая возвращает площадь. Выведи площадь прямоугольника 4 на 3.",
        hint="Верни width * height из функции, затем выведи rectangle_area(4, 3).",
        starter_code="# Определи функцию площади прямоугольника\n",
        sample_input="",
        expected_for_input=_fixed_output("12"),
        required_nodes=("FunctionDef", "Return"),
        required_calls=("rectangle_area", "print"),
        required_operators=("Mult",),
        duration="6 минут",
        section="Функции и проекты",
    ),
    Lesson(
        id="function-return",
        title="Верни логический результат",
        subtitle="Пусть функция не только считает числа, но и отвечает на вопрос.",
        concept="Функция может вернуть не только текст или число, но и True/False. Выражение number % 2 == 0 истинно для чётного числа: остаток от деления на 2 равен нулю.",
        task="Напиши is_even(number), которая возвращает True для чётного числа. Проверь её на 10 и 9.",
        hint="Верни из функции выражение number % 2 == 0, затем выведи два вызова.",
        starter_code="# Определи функцию is_even(number) и проверь два значения\n",
        sample_input="",
        expected_for_input=_fixed_output("True\nFalse"),
        required_nodes=("FunctionDef", "Return"),
        required_calls=("is_even", "print"),
        required_operators=("Mod", "Eq"),
        duration="6 минут",
        section="Функции и проекты",
    ),
    Lesson(
        id="project-receipt",
        title="Проект: стоимость покупки",
        subtitle="Собери ввод, умножение и итоговую сумму.",
        concept="В небольшой программе удобно разделить данные по переменным: цена может быть дробной, а количество — целым. Общая стоимость равна цене одного товара, умноженной на количество.",
        task="Прочитай цену товара и количество (по одному на строку), вычисли и выведи стоимость покупки.",
        hint="Используй price = float(input()), count = int(input()), затем print(price * count).",
        starter_code="# Ввод: цена 12.5, затем количество 3\n",
        sample_input="12.5\n3\n",
        expected_for_input=_product_output,
        required_calls=("input", "float", "int", "print"),
        required_operators=("Mult",),
        duration="7 минут",
        section="Функции и проекты",
        additional_test_inputs=("5\n4\n",),
    ),
    Lesson(
        id="project-password",
        title="Проект: проверка пароля",
        subtitle="Соедини строку, len() и условие.",
        concept="len(text) считает символы строки. Сравнив длину с порогом внутри if/else, можно принять достаточно длинный пароль или объяснить, чего не хватает.",
        task="Прочитай пароль. Если в нём 8 или больше символов — выведи «Пароль подходит», иначе попроси сделать его длиннее.",
        hint="Проверь len(password) >= 8 и добавь обе ветки if/else.",
        starter_code="# В примере пароль python123\n",
        sample_input="python123\n",
        expected_for_input=_password_output,
        required_nodes=("If",),
        required_calls=("input", "len", "print"),
        required_operators=("GtE",),
        duration="7 минут",
        section="Функции и проекты",
        additional_test_inputs=("abc\n",),
    ),
    Lesson(
        id="project-quiz",
        title="Проект: мини-викторина",
        subtitle="Проверь ответ и сообщи результат игроку.",
        concept="Программа может сравнить введённый текст с правильным ответом. Метод strip() убирает случайные пробелы по краям, а if/else выбирает сообщение в зависимости от сравнения.",
        task="Задай вопрос «Сколько будет 6 × 7?». Прочитай ответ: выведи «Верно!» для 42 и другое сообщение для неправильного ответа.",
        hint='Сравни answer = input().strip() с текстом "42".',
        starter_code="# В примере правильный ответ — 42\n",
        sample_input="42\n",
        expected_for_input=_quiz_output,
        required_nodes=("If",),
        required_calls=("input", "strip", "print"),
        required_operators=("Eq",),
        duration="7 минут",
        section="Функции и проекты",
        additional_test_inputs=("41\n",),
    ),
    Lesson(
        id="project-discount",
        title="Проект: скидка в магазине",
        subtitle="Примени процентную скидку только при выполнении условия.",
        concept="Условия помогают менять расчёт: если сумма не меньше 1000, применяется скидка 10%; иначе покупатель платит исходную сумму. Умножение на 0.9 оставляет 90% цены.",
        task="Прочитай сумму покупки. При сумме от 1000 уменьши её на 10%, иначе оставь без изменений. Выведи итог.",
        hint="Если total >= 1000, присвой total = total * 0.9. В конце выведи total.",
        starter_code="# Ввод: 1200. Для суммы 500 скидки быть не должно\n",
        sample_input="1200\n",
        expected_for_input=_discount_output,
        required_nodes=("If",),
        required_calls=("input", "float", "print"),
        required_operators=("GtE", "Mult"),
        duration="8 минут",
        section="Функции и проекты",
        additional_test_inputs=("500\n",),
    ),
)

_CORE_BY_ID = {lesson.id: lesson for lesson in _CORE_LESSONS}
_EXTRA_BY_ID = {lesson.id: lesson for lesson in EXTRA_LESSONS}


def _core_lesson(lesson_id: str, section: str) -> Lesson:
    return replace(_CORE_BY_ID[lesson_id], section=section)


LESSONS: tuple[Lesson, ...] = (
    _core_lesson("first-print", "Первые шаги"),
    _EXTRA_BY_ID["multiple-lines"],
    _core_lesson("variables", "Первые шаги"),
    _EXTRA_BY_ID["update-variable"],
    _core_lesson("math", "Числа и ввод"),
    _EXTRA_BY_ID["division-remainder"],
    _core_lesson("input", "Числа и ввод"),
    _EXTRA_BY_ID["types"],
    _EXTRA_BY_ID["formatting"],
    _EXTRA_BY_ID["comparisons"],
    _core_lesson("conditions", "Условия и циклы"),
    _EXTRA_BY_ID["elif"],
    _EXTRA_BY_ID["logic"],
    _core_lesson("loops", "Условия и циклы"),
    _EXTRA_BY_ID["range-step"],
    _EXTRA_BY_ID["while"],
    _EXTRA_BY_ID["accumulator"],
    _EXTRA_BY_ID["strings"],
    _EXTRA_BY_ID["string-index"],
    _core_lesson("lists", "Текст и коллекции"),
    _EXTRA_BY_ID["list-edit"],
    _EXTRA_BY_ID["list-loop"],
    _EXTRA_BY_ID["dictionaries"],
    _EXTRA_BY_ID["collection-tools"],
    _core_lesson("functions", "Функции и проекты"),
    _EXTRA_BY_ID["function-parameters"],
    _EXTRA_BY_ID["function-return"],
    _EXTRA_BY_ID["project-receipt"],
    _EXTRA_BY_ID["project-password"],
    _EXTRA_BY_ID["project-quiz"],
    _EXTRA_BY_ID["project-discount"],
    _core_lesson("project", "Функции и проекты"),
)

LESSON_GUIDES: dict[str, LessonGuide] = {
    "first-print": LessonGuide(
        explanation=(
            "Python выполняет команды сверху вниз. print(...) показывает значение в окне "
            "«Результат». Круглые скобки после print обязательны. Если хочешь вывести текст, "
            "заключи его в кавычки."
        ),
        example_code='print("Я учусь!")',
        example_input="",
        example_output="Я учусь!",
        steps=(
            "Напиши команду print и открой круглые скобки: print(...).",
            "Внутри скобок поставь текст в кавычках.",
            "Нажми «Запустить»: текст появится в окне «Результат».",
            "Когда получится нужная фраза, нажми «Проверить»."
        ),
        parts=(
            ("print", "Встроенная команда для вывода на экран. Её не нужно брать в кавычки: Python должен распознать команду."),
            ("(", "Открывает вызов команды. Всё между круглыми скобками — значение, которое print получит для вывода."),
            ('"Я учусь!"', "Это текст. Кавычки показывают Python, где текст начинается и заканчивается; на экран они не выводятся."),
            (")", "Закрывает вызов print. Если забыть закрывающую скобку, Python сообщит о синтаксической ошибке."),
        ),
        common_mistake="Частая ошибка: написать print без скобок или забыть кавычки вокруг текста. Проверь, что у каждой открывающей скобки есть закрывающая.",
    ),
    "variables": LessonGuide(
        explanation=(
            "Представь подписанную коробку: имя переменной — это подпись, а значение — то, "
            "что лежит внутри. Знак = сохраняет значение в переменную. Чтобы вывести значение, "
            "напиши имя без кавычек: Python подставит содержимое коробки."
        ),
        example_code='message = "Привет!"\nprint(message)',
        example_input="",
        example_output="Привет!",
        steps=(
            'Создай переменную message и сохрани в неё текст «Аня»: message = "Аня".',
            "На следующей строке напиши print(message). Имя переменной здесь без кавычек.",
            "Нажми «Запустить» и проверь, что на экране появилось «Аня».",
            "Если результат верный, нажми «Проверить»."
        ),
        parts=(
            ("message", "Имя переменной. Его придумываешь ты; оно помогает обратиться к сохранённому значению."),
            ("=", "Знак присваивания: значение справа сохраняется под именем слева. Здесь это не вопрос «равно ли?»."),
            ('"Аня"', "Строка — текст между кавычками. Если кавычки убрать, Python решит, что Аня — имя другой переменной."),
            (
                "print(message)",
                "print выводит значение переменной. message без кавычек означает «возьми содержимое коробки». "
                'А print("message") вывел бы само слово message.',
            ),
        ),
        common_mistake='Частая ошибка: написать print("message"). Тогда программа напечатает слово message, а не значение «Аня». Убери кавычки вокруг имени переменной.',
    ),
    "input": LessonGuide(
        explanation=(
            "input() останавливает программу и ждёт строку от пользователя. В этой мастерской "
            "ввод уже подготовлен в поле под редактором справа. input() возвращает текст, "
            "а f-строка позволяет вставить значение переменной в приветствие: фигурные скобки "
            "показывают, где вывести значение."
        ),
        example_code='name = input()\nprint(f"Привет, {name}!")',
        example_input="Саша",
        example_output="Привет, Саша!",
        steps=(
            "В примере программа читает одну строку и сохраняет её в name.",
            'Напиши name = input(), чтобы прочитать имя из поля «Ввод для input()».',
            'Выведи приветствие через print(f"Привет, {name}!").',
            "Нажми «Запустить», посмотри результат, затем нажми «Проверить»."
        ),
        parts=(
            ("print(...) — вызов команды", "print отвечает за вывод. Скобки после него содержат один аргумент — значение, которое нужно показать."),
            (
                "f перед кавычкой",
                "Это не отдельная команда и не переменная. Буква f — префикс форматируемой строки; она стоит прямо перед кавычкой и говорит Python искать внутри строки выражения в фигурных скобках. Поэтому print(f\"...\") означает: передай print готовый текст, в котором сначала подставь значения.",
            ),
            ('"Привет, ...!"', "Кавычки ограничивают текст. Слова «Привет, » и знак ! — обычный текст, который будет показан как написан."),
            (
                "{name}",
                "Фигурные скобки в f-строке обозначают место подстановки. Python находит переменную name и вставляет её значение. Если name равно «Саша», получится «Привет, Саша!». Без f скобки и слово name вывелись бы буквально.",
            ),
            (
                "name = input()",
                "input() читает строку из поля «Ввод для input()». Знак = сохраняет прочитанное значение в переменную name; затем f-строка может его использовать.",
            ),
        ),
        common_mistake="Частая ошибка — забыть f перед кавычкой. Тогда Python не заменит {name} значением переменной и напечатает фигурные скобки как обычные символы.",
        comparison_code='print("Привет, {name}!")',
        comparison_output="Привет, {name}!",
        comparison_explanation="Здесь нет префикса f, поэтому фигурные скобки не обрабатываются — это просто текст.",
    ),
    "math": LessonGuide(
        explanation=(
            "Хотя человек вводит цифры, input() сначала получает их как текст. int(...) "
            "превращает этот текст в целое число, с которым можно считать. Каждый вызов "
            "input() читает следующую строку из поля ввода. Оператор + складывает числа."
        ),
        example_code="first = int(input())\nsecond = int(input())\nprint(first + second)",
        example_input="2\n3",
        example_output="5",
        steps=(
            "Прочитай первое число: first = int(input()).",
            "Прочитай второе число на следующей строке: second = int(input()).",
            "Сложи их и покажи ответ: print(first + second).",
            "В поле ввода числа должны стоять на отдельных строках. Попробуй пример 8 и 5."
        ),
        parts=(
            (
                "input()",
                "Считывает одну строку из поля ввода. Первый вызов забирает первую строку, второй — следующую.",
            ),
            (
                "int(...) ",
                "Преобразует введённый текст в целое число. Без int Python увидел бы строки «8» и «5», а не числа.",
            ),
            ("+", "Складывает два целых числа. После int(input()) результат будет 13, а не склеенный текст 85."),
            ("print(...) ", "Выводит вычисленную сумму в окно «Результат». Внутри скобок находится выражение first + second."),
        ),
        common_mistake="Частая ошибка: использовать input() без int(). Тогда значения остаются текстом: «8» + «5» даст «85», а не 13.",
    ),
    "conditions": LessonGuide(
        explanation=(
            "Условие отвечает на вопрос «правда это или нет?». Выражение age >= 18 проверяет, "
            "не меньше ли возраст 18. Если ответ «да», выполняется блок после if; если «нет» — "
            "блок после else. После if и else нужны двоеточия, а команды внутри блока надо "
            "сдвинуть вправо на четыре пробела."
        ),
        example_code=(
            'age = int(input())\n'
            'if age >= 18:\n'
            '    print("Можно")\n'
            'else:\n'
            '    print("Пока рано")'
        ),
        example_input="20",
        example_output="Можно",
        steps=(
            "В стартовом коде уже есть строка, которая читает возраст.",
            "Добавь строку if age >= 18:.",
            'С новой строки и с отступом в четыре пробела выведи своё сообщение о разрешении, например print("Можно проходить").',
            'Добавь else: и выведи другое сообщение о запрете, например print("Пока рано"). Текст может быть любым, если он ясно передаёт смысл.',
            "Для ручного запуска введи 20 или 15. Кнопка «Проверить» сама проверит 18 и 17 — вводить их не нужно."
        ),
        parts=(
            ("if", "Начинает проверку. Команды под ним выполняются только если выражение справа истинно."),
            (">=", "Оператор «больше или равно». Возраст 18 подходит; 17 — уже нет."),
            (":", "Двоеточие завершает строку условия и открывает блок команд, который относится к if."),
            ("отступ в 4 пробела", "Отступ показывает границы блока. Команды с одинаковым отступом после if выполняются вместе."),
            ("else", "Ветка «иначе»: выполняется, когда проверка после if ложна."),
        ),
        common_mistake="Частые ошибки: забыть двоеточие после if/else или не поставить отступ перед print. В Python отступ — часть структуры программы.",
    ),
    "loops": LessonGuide(
        explanation=(
            "Цикл for повторяет команды для каждого значения по очереди. range(1, 4) даёт "
            "числа 1, 2 и 3: число справа (4) служит границей и в последовательность не входит. "
            "Команда с отступом внутри цикла повторяется на каждом шаге."
        ),
        example_code="for number in range(1, 4):\n    print(number)",
        example_input="",
        example_output="1\n2\n3",
        steps=(
            "Начни цикл строкой for number in range(1, 6):.",
            "На следующей строке нажми Tab (или поставь 4 пробела) и напиши print(number).",
            "Почему 6? range не включает правую границу, поэтому получатся числа 1, 2, 3, 4, 5.",
            "Нажми «Запустить», чтобы увидеть каждое число на новой строке."
        ),
        parts=(
            ("for", "Ключевое слово, которое начинает цикл — повторение действий."),
            ("number", "Переменная цикла. На каждом повторе в неё по очереди записывается очередное число."),
            ("in", "Читается как «из»: дальше указана последовательность значений для перебора."),
            ("range(1, 6)", "Создаёт 1, 2, 3, 4, 5. Первое число — начало, второе — граница, которая не включается."),
            (": и отступ", "Двоеточие начинает тело цикла; строка с отступом показывает, что print повторяется на каждом шаге."),
        ),
        common_mistake="Частая ошибка: написать range(1, 5) и ждать число 5. Правая граница не входит в результат, поэтому для 1–5 нужно range(1, 6).",
    ),
    "lists": LessonGuide(
        explanation=(
            "Список хранит несколько значений в одном месте. Его записывают в квадратных "
            "скобках, а значения разделяют запятыми. Например, numbers — это имя списка. "
            "Функция sum(numbers) складывает все числа внутри него."
        ),
        example_code="points = [2, 3, 4]\nprint(sum(points))",
        example_input="",
        example_output="9",
        steps=(
            "Создай список numbers со значениями 4, 7, 2 и 9 в квадратных скобках.",
            "Запятые отделяют числа друг от друга: [4, 7, 2, 9].",
            "Покажи сумму командой print(sum(numbers)).",
            "Проверь, что программа вывела 22."
        ),
        parts=(
            ("numbers", "Имя переменной, в которой хранится весь список."),
            ("[ ]", "Квадратные скобки показывают начало и конец списка."),
            ("запятая", "Разделяет элементы списка: Python понимает, где заканчивается одно число и начинается следующее."),
            ("sum(numbers)", "Функция sum получает список и складывает все его числа. Для [4, 7, 2, 9] сумма равна 22."),
            ("print(...) ", "Показывает число, которое вернула sum."),
        ),
        common_mistake="Частая ошибка: забыть запятую между числами или одну из квадратных скобок. Запись списка должна выглядеть как [4, 7, 2, 9].",
    ),
    "functions": LessonGuide(
        explanation=(
            "Функция — это именованный набор команд, который можно вызывать. def создаёт "
            "функцию, а name в скобках — параметр, то есть место для передаваемого значения. "
            "return возвращает готовый результат. Чтобы запустить функцию, вызови её по имени "
            "и передай аргумент в скобках."
        ),
        example_code=(
            'def greet(name):\n'
            '    return f"Привет, {name}!"\n'
            'print(greet("Саша"))'
        ),
        example_input="",
        example_output="Привет, Саша!",
        steps=(
            "Создай функцию строкой def greet(name):.",
            'Внутри функции с отступом верни текст: return f"Привет, {name}!".',
            'После функции вызови её и выведи ответ: print(greet("Мир")).',
            "Обрати внимание: отступ показывает, какие строки принадлежат функции."
        ),
        parts=(
            ("def", "Ключевое слово, которое объявляет новую функцию."),
            ("greet", "Имя функции. По этому имени её можно вызвать позднее."),
            ("name в скобках", "Параметр — имя для значения, которое передадут функции при вызове."),
            ("return", "Возвращает результат. Это не то же самое, что print: return отдаёт значение программе, а print показывает его человеку."),
            (
                "greet(\"Мир\")",
                "Вызов функции. Строка «Мир» передаётся параметру name, после чего функция возвращает готовое приветствие.",
            ),
            ("отступ", "Строки с отступом после def составляют тело функции. Без отступа Python не поймёт, какие команды к ней относятся."),
        ),
        common_mistake="Частая ошибка: написать функцию, но не вызвать её. Строка def только создаёт функцию; чтобы она выполнилась, нужно написать greet(\"Мир\").",
    ),
    "project": LessonGuide(
        explanation=(
            "Для температуры может понадобиться дробное число, поэтому здесь нужен float(input()), "
            "а не int(input()). Формула перевода: Fahrenheit = Celsius × 9 / 5 + 32. "
            "Python сначала выполняет умножение и деление, затем сложение."
        ),
        example_code=(
            "celsius = float(input())\n"
            "fahrenheit = celsius * 9 / 5 + 32\n"
            "print(fahrenheit)"
        ),
        example_input="0",
        example_output="32.0",
        steps=(
            "Прочитай температуру: celsius = float(input()).",
            "Создай fahrenheit по формуле celsius * 9 / 5 + 32.",
            "Выведи результат через print(fahrenheit).",
            "Для задания введи 25: должно получиться 77 (или 77.0)."
        ),
        parts=(
            ("float(input())", "input() читает текст из поля ввода, а float(...) превращает его в дробное число."),
            ("celsius", "Переменная, в которой мы храним введённую температуру в градусах Цельсия."),
            ("* 9 / 5", "Умножение и деление из формулы перевода. Python выполняет их раньше сложения."),
            ("+ 32", "Добавляет 32 — так устроена формула перевода Цельсия в Фаренгейты."),
            ("print(fahrenheit)", "Показывает вычисленную температуру. Имя fahrenheit без кавычек означает значение переменной."),
        ),
        common_mistake="Частая ошибка: взять int(input()). int отбрасывает дробную часть, а для температуры нужна точность — используй float(input()).",
    ),
}


_EXTRA_GUIDES: dict[str, LessonGuide] = {
    "multiple-lines": LessonGuide(
        explanation="Команда print() обычно добавляет перевод строки после текста. Если вызвать print два раза, результат появится на двух отдельных строках.",
        example_code='print("Я учусь Python")\nprint("Шаг за шагом")',
        example_input="",
        example_output="Я учусь Python\nШаг за шагом",
        steps=(
            "Начни с команды print(...).",
            'Внутри кавычек напиши первую фразу: "Я учусь Python".',
            'На следующей строке вызови print("Шаг за шагом").',
            "Запусти код и убедись, что фразы стоят на разных строках.",
        ),
        parts=(
            ("print", "Команда, которая показывает значение человеку."),
            ("кавычки", "Ограничивают текст; сами кавычки в результат не попадают."),
            ("два вызова", "Каждый вызов print начинает вывод с новой строки по умолчанию."),
        ),
        common_mistake="Если написать обе фразы в одном print без разделителя, между ними может не быть нужного переноса строки. Для этого задания проще использовать два print.",
    ),
    "update-variable": LessonGuide(
        explanation="Присваивание сохраняет новое значение в переменную. В строке score = score + 3 Python сначала вычисляет правую часть со старым score, затем заменяет значение переменной.",
        example_code="score = 5\nscore = score + 3\nprint(score)",
        example_input="",
        example_output="8",
        steps=(
            "Создай переменную score со значением 5.",
            "Добавь к текущему значению 3 и сохрани результат снова в score.",
            "Выведи новое значение через print(score).",
            "Проверь: после обновления score равно 8.",
        ),
        parts=(
            ("score", "Имя переменной, в которой хранится текущий счёт."),
            ("=", "Присваивает переменной результат справа; это не знак сравнения."),
            ("score + 3", "Берёт старое значение score и прибавляет три."),
            ("print(score)", "Показывает сохранённый результат."),
        ),
        common_mistake="Не пиши score = + 3: это просто присвоит переменной число 3. Используй score = score + 3, чтобы прибавить к старому значению.",
    ),
    "division-remainder": LessonGuide(
        explanation="Целочисленное деление // отвечает, сколько полных групп помещается. Остаток % показывает, сколько осталось после этих групп.",
        example_code="number = int(input())\nprint(number // 5)\nprint(number % 5)",
        example_input="17",
        example_output="3\n2",
        steps=(
            "Прочитай число и преобразуй текст в целое: number = int(input()).",
            "На первой строке результата выведи number // 5.",
            "На следующей строке выведи остаток: number % 5.",
            "Для 17 полных пятёрок три, остаток равен двум.",
        ),
        parts=(
            ("int(input())", "Считывает строку и превращает её в целое число."),
            ("//", "Делит нацело: дробная часть отбрасывается."),
            ("%", "Находит остаток после деления."),
            ("print", "Каждый вызов показывает один из двух результатов."),
        ),
        common_mistake="Оператор / выдаёт обычное деление с дробью. Для количества полных групп нужен именно //, а для остатка — %.",
    ),
    "types": LessonGuide(
        explanation="input() возвращает текст, даже если человек ввёл цифры. float(...) превращает его в число с дробной частью, поэтому после преобразования можно прибавить 0.5.",
        example_code="value = float(input())\nprint(value + 0.5)",
        example_input="2.5",
        example_output="3.0",
        steps=(
            "Прочитай ввод командой input().",
            "Оберни input() в float(...), чтобы получить дробное число.",
            "Прибавь к value число 0.5.",
            "Выведи вычисление через print(value + 0.5).",
        ),
        parts=(
            ("input()", "Читает строку из поля ввода."),
            ("float(...) ", "Преобразует текст в число, которое может иметь дробную часть."),
            ("+ 0.5", "Складывает числа, а не соединяет строки."),
            ("print(...) ", "Показывает вычисленный результат."),
        ),
        common_mistake="Если написать input() + 0.5 без преобразования, Python не сможет складывать текст с числом. Преобразуй ввод через float().",
    ),
    "formatting": LessonGuide(
        explanation="f-строка позволяет вставлять значения переменных прямо в текст. Буква f ставится перед кавычкой, а имя переменной помещается в фигурные скобки.",
        example_code='name = input()\npoints = int(input())\nprint(f"{name}: {points} очков")',
        example_input="Лена\n12",
        example_output="Лена: 12 очков",
        steps=(
            "Первой строкой прочитай имя и сохрани его в name.",
            "Второй строкой прочитай целое число очков в points.",
            'Начни вывод с f перед кавычкой: print(f"...").',
            "Поставь {name} и {points} в те места строки, где нужны значения.",
        ),
        parts=(
            ("f перед кавычкой", "Включает подстановку значений в строку."),
            ("{name}", "Заменяется содержимым переменной name."),
            ("{points}", "Заменяется числом из переменной points."),
            ("int(input())", "Преобразует введённые очки из текста в целое число."),
        ),
        common_mistake="Без буквы f Python напечатает {name} и {points} буквально. Проверь, что f стоит сразу перед открывающей кавычкой.",
    ),
    "comparisons": LessonGuide(
        explanation="Сравнение чисел создаёт логическое значение. >= читается «больше или равно» и возвращает True или False — это можно сразу передать в print().",
        example_code="age = int(input())\nprint(age >= 18)",
        example_input="18",
        example_output="True",
        steps=(
            "Считай возраст из поля ввода.",
            "Преобразуй его в целое число с помощью int().",
            "Сравни age с 18 оператором >=.",
            "Выведи само сравнение: print(age >= 18).",
        ),
        parts=(
            (">=", "Проверяет, больше ли левое число правого или равно ему."),
            ("True", "Английское слово Python для истины: условие выполнено."),
            ("False", "Результат, если сравнение неверно."),
            ("print(...) ", "Показывает логический результат сравнения."),
        ),
        common_mistake="Один знак = сохраняет значение, а два знака == сравнивают на равенство. Для проверки возраста используй >=.",
    ),
    "elif": LessonGuide(
        explanation="if проверяет первый вариант, elif — следующий, а else выполняется, если предыдущие проверки не подошли. Python останавливается на первой истинной ветке.",
        example_code='score = int(input())\nif score >= 90:\n    print("Отлично")\nelif score >= 70:\n    print("Хорошо")\nelse:\n    print("Нужно потренироваться")',
        example_input="82",
        example_output="Хорошо",
        steps=(
            "Прочитай балл как целое число.",
            "Сначала проверь высокий результат: score >= 90.",
            "Следующей веткой elif проверь score >= 70.",
            "Добавь else для всех оставшихся баллов и отступи команды внутрь веток.",
            "Проверка запускает ещё 95 и 45: для 45 должно получиться «Нужно потренироваться».",
        ),
        parts=(
            ("if", "Начинает первую проверку."),
            ("elif", "Проверяется только тогда, когда предыдущий if был ложным."),
            ("else", "Запасная ветка, если ни одно условие выше не подошло."),
            (">=", "Сравнивает балл с порогом."),
        ),
        common_mistake="Поставь самый высокий порог первым. Если сначала проверить score >= 70, оценка 95 попадёт в эту ветку и до «Отлично» программа не дойдёт.",
    ),
    "logic": LessonGuide(
        explanation="and соединяет два условия. Взрослому можно пройти только при наличии билета, поэтому нужны одновременно возраст >= 18 и ticket == «да».",
        example_code='age = int(input())\nticket = input()\nif age >= 18 and ticket == "да":\n    print("Проходи!")\nelse:\n    print("Нужны билет и возраст 18+")',
        example_input="20\nда",
        example_output="Проходи!",
        steps=(
            "Прочитай возраст как целое число.",
            "Прочитай ответ о билете отдельным input().",
            'Соедини сравнения через and: age >= 18 and ticket == "да".',
            "В if напечатай разрешение, в else — объяснение отказа.",
        ),
        parts=(
            ("and", "Возвращает True, только если истинны обе части."),
            ("age >= 18", "Первая проверка: посетителю должно быть не меньше 18."),
            ('ticket == "да"', "Вторая проверка: введён ответ о наличии билета."),
            ("else", "Срабатывает, если возраста или билета недостаточно."),
        ),
        common_mistake="Если заменить and на or, проход откроется и взрослому без билета, и обладателю билета младше 18. Здесь требуются оба условия.",
    ),
    "range-step": LessonGuide(
        explanation="range(start, stop, step) задаёт последовательность чисел. stop не включается, а отрицательный step уменьшает число на каждом повторе.",
        example_code="for number in range(10, 0, -2):\n    print(number)",
        example_input="",
        example_output="10\n8\n6\n4\n2",
        steps=(
            "Начни цикл: for number in range(...):.",
            "Укажи начало 10 и границу 0, которая не включается.",
            "Поставь шаг -2, чтобы считать назад через одно число.",
            "С отступом выведи number внутри цикла.",
        ),
        parts=(
            ("for", "Повторяет тело цикла для каждого числа."),
            ("10", "Первое значение последовательности."),
            ("0", "Граница остановки; само число 0 не выводится."),
            ("-2", "Отрицательный шаг уменьшает значение на два."),
        ),
        common_mistake="Если забыть отрицательный знак у шага, цикл пойдёт вверх, а не вниз. Правая граница range всё равно не включается.",
    ),
    "while": LessonGuide(
        explanation="while повторяет блок, пока условие истинно. Счётчик нужно менять внутри цикла, чтобы условие в конце концов стало ложным.",
        example_code="number = 1\nwhile number <= 5:\n    print(number)\n    number += 1",
        example_input="",
        example_output="1\n2\n3\n4\n5",
        steps=(
            "Создай счётчик number со значением 1.",
            "Поставь условие while number <= 5:.",
            "Внутри цикла выведи число.",
            "Там же увеличь number на 1, чтобы цикл завершился после пяти.",
        ),
        parts=(
            ("while", "Начинает цикл с условием."),
            ("number <= 5", "Пока сравнение истинно, выполняются команды с отступом."),
            ("print(number)", "Показывает текущее значение счётчика."),
            ("number += 1", "Увеличивает счётчик на один; без этого цикл повторялся бы бесконечно."),
        ),
        common_mistake="Не забывай изменять счётчик. Если number всё время остаётся равным 1, условие number <= 5 никогда не станет ложным.",
    ),
    "accumulator": LessonGuide(
        explanation="Переменная total накапливает результат. Начни с нуля и на каждом повторе прибавляй очередное число из range(1, 6).",
        example_code="total = 0\nfor number in range(1, 6):\n    total += number\nprint(total)",
        example_input="",
        example_output="15",
        steps=(
            "Задай начальную сумму total = 0 до цикла.",
            "Перебери числа от 1 до 5 циклом for.",
            "На каждом шаге прибавь number к total.",
            "После цикла выведи накопленную сумму.",
        ),
        parts=(
            ("total = 0", "Начальное значение; перед сложением в сумме пока ничего нет."),
            ("range(1, 6)", "Создаёт числа 1, 2, 3, 4, 5; граница 6 не включается."),
            ("total += number", "Короткая запись для total = total + number."),
            ("print(total)", "Показывает итог после завершения цикла."),
        ),
        common_mistake="Если создать total = 0 внутри цикла, сумма будет сбрасываться при каждом повторе. Инициализируй её перед циклом.",
    ),
    "strings": LessonGuide(
        explanation="Строковые методы вызываются после точки. strip() убирает пробелы по краям, а upper() создаёт строку с заглавными буквами.",
        example_code="word = input().strip()\nprint(word.upper())",
        example_input="python",
        example_output="PYTHON",
        steps=(
            "Считай слово через input().",
            "Вызови strip(), чтобы убрать пробелы слева и справа.",
            "Вызови upper(), чтобы сделать буквы заглавными.",
            "Передай получившуюся строку в print().",
        ),
        parts=(
            ("input()", "Читает строку от пользователя."),
            (".strip()", "Метод строки, который очищает пробелы по краям."),
            (".upper()", "Возвращает строку с заглавными буквами."),
            ("точка", "Через точку вызывают метод у конкретного значения строки."),
        ),
        common_mistake="Методы нужно вызвать со скобками: upper(). Запись word.upper без скобок лишь обращается к методу, но не запускает его.",
    ),
    "string-index": LessonGuide(
        explanation="Строка — это последовательность символов. Индексы начинаются с нуля, а отрицательный индекс -1 обозначает последний символ.",
        example_code="word = input()\nprint(word[0])\nprint(word[-1])",
        example_input="Python",
        example_output="P\nn",
        steps=(
            "Прочитай непустое слово в переменную word.",
            "Напиши word[0], чтобы получить символ с начала.",
            "Напиши word[-1], чтобы получить последний символ.",
            "Выведи каждый символ отдельной командой print().",
        ),
        parts=(
            ("[ ]", "Квадратные скобки выбирают элемент по индексу."),
            ("0", "Индекс первого символа в Python."),
            ("-1", "Специальный индекс последнего символа."),
            ("print", "Показывает выбранный символ."),
        ),
        common_mistake="Первый символ имеет индекс 0, а не 1. Для последнего символа не нужно вычислять длину — можно написать -1.",
    ),
    "list-edit": LessonGuide(
        explanation="Список изменяемый: append(value) добавляет новое значение в конец того же списка. После изменения переменная numbers ссылается уже на обновлённую коллекцию.",
        example_code="numbers = [3, 5, 8]\nnumbers.append(13)\nprint(numbers)",
        example_input="",
        example_output="[3, 5, 8, 13]",
        steps=(
            "Создай список из чисел 3, 5 и 8.",
            "Вызови numbers.append(13), чтобы добавить элемент в конец.",
            "Выведи обновлённый список.",
        ),
        parts=(
            ("[3, 5, 8]", "Литерал списка; элементы разделены запятыми."),
            ("append", "Метод изменяет список, добавляя один элемент в конец."),
            ("13", "Значение, которое добавляется."),
            ("print(numbers)", "Показывает весь список после изменения."),
        ),
        common_mistake="append меняет список на месте и возвращает None. Не сохраняй результат numbers = numbers.append(13); просто вызови numbers.append(13).",
    ),
    "list-loop": LessonGuide(
        explanation="Цикл for может получать элементы списка по очереди. Переменная color временно содержит текущий элемент на каждом повторе.",
        example_code='colors = ["красный", "зелёный", "синий"]\nfor color in colors:\n    print(color)',
        example_input="",
        example_output="красный\nзелёный\nсиний",
        steps=(
            "Создай список colors с тремя названиями цветов.",
            "Начни цикл: for color in colors:.",
            "Поставь отступ и выведи color внутри цикла.",
            "Запусти программу: каждый цвет появится на своей строке.",
        ),
        parts=(
            ("colors", "Имя списка со всеми значениями."),
            ("for", "Запускает повтор для каждого элемента."),
            ("in", "Указывает, из какой коллекции брать значения."),
            ("color", "Переменная цикла, которая меняется на каждом шаге."),
        ),
        common_mistake="Если забыть отступ перед print(color), команда окажется вне цикла и будет выполнена только один раз либо Python сообщит об ошибке.",
    ),
    "dictionaries": LessonGuide(
        explanation="Словарь связывает уникальные ключи со значениями. Ключом часто служит строка с названием, а квадратные скобки помогают получить связанное с ней значение.",
        example_code='prices = {"яблоко": 30, "груша": 25}\nprint(prices["груша"])',
        example_input="",
        example_output="25",
        steps=(
            "Открой словарь фигурной скобкой {.",
            'Запиши пары ключ: значение, например "яблоко": 30.',
            'Раздели пары запятой и закрой словарь }.',
            'Обратись к нужной цене: prices["груша"].',
        ),
        parts=(
            ("{ }", "Фигурные скобки обозначают словарь."),
            ("ключ", "Имя, по которому ищут данные; здесь ключи — названия фруктов."),
            (":", "Связывает ключ с его значением."),
            ("prices[\"груша\"]", "Возвращает значение, сохранённое под ключом «груша»."),
        ),
        common_mistake="Ключ-строка пишется в кавычках. Без кавычек Python воспримет груша как имя переменной.",
    ),
    "collection-tools": LessonGuide(
        explanation="Встроенные функции принимают список и возвращают полезные сведения: len считает элементы, min ищет наименьший, max — наибольший.",
        example_code="numbers = [3, 8, 4, 10]\nprint(len(numbers), min(numbers), max(numbers))",
        example_input="",
        example_output="4 3 10",
        steps=(
            "Создай список numbers с четырьмя числами.",
            "Вызови len(numbers), чтобы посчитать элементы.",
            "Добавь min(numbers) и max(numbers) для границ списка.",
            "Передай все три результата в один print().",
        ),
        parts=(
            ("len", "Возвращает количество элементов."),
            ("min", "Находит наименьшее значение."),
            ("max", "Находит наибольшее значение."),
            ("запятые в print", "Разделяют значения; print сам добавит между ними пробелы."),
        ),
        common_mistake="Передавай функции сам список — len(numbers), а не число в квадратных скобках. Пустые скобки numbers() не создают список.",
    ),
    "function-parameters": LessonGuide(
        explanation="Параметры — имена для данных, которые функция получает при вызове. width и height подставляются в тело функции, а return отдаёт вычисленную площадь наружу.",
        example_code="def rectangle_area(width, height):\n    return width * height\nprint(rectangle_area(4, 3))",
        example_input="",
        example_output="12",
        steps=(
            "Объяви функцию def rectangle_area(width, height):.",
            "С отступом верни произведение width * height.",
            "После функции вызови rectangle_area(4, 3).",
            "Передай вызов в print(), чтобы увидеть результат.",
        ),
        parts=(
            ("def", "Начинает определение функции."),
            ("width, height", "Параметры, которые получают значения сторон."),
            ("return", "Возвращает результат вычисления."),
            ("rectangle_area(4, 3)", "Аргументы 4 и 3 передаются параметрам в том же порядке."),
        ),
        common_mistake="Соблюдай порядок аргументов. Если перепутать ширину и высоту, для площади это не повлияет, но в других функциях порядок может быть важен.",
    ),
    "function-return": LessonGuide(
        explanation="Функция может вернуть результат сравнения. Для чётности остаток от деления на 2 должен быть равен нулю; выражение вернёт True или False.",
        example_code="def is_even(number):\n    return number % 2 == 0\nprint(is_even(10))\nprint(is_even(9))",
        example_input="",
        example_output="True\nFalse",
        steps=(
            "Объяви функцию is_even(number).",
            "Внутри верни выражение number % 2 == 0.",
            "Вызови функцию для 10 и для 9.",
            "Выведи оба результата, чтобы увидеть True и False.",
        ),
        parts=(
            ("% 2", "Находит остаток от деления на два."),
            ("== 0", "Проверяет, равен ли остаток нулю."),
            ("return", "Передаёт True или False из функции вызывающему коду."),
            ("is_even(10)", "Вызов с аргументом 10; для 9 результат будет противоположным."),
        ),
        common_mistake="Не используй один знак = в выражении return: он присваивает значение. Для сравнения с нулём нужны два знака ==.",
    ),
    "project-receipt": LessonGuide(
        explanation="Сначала прочитай цену как дробное число, затем количество как целое. Умножение цены на количество даёт общую стоимость.",
        example_code="price = float(input())\ncount = int(input())\ntotal = price * count\nprint(total)",
        example_input="12.5\n3",
        example_output="37.5",
        steps=(
            "Прочитай цену через float(input()), чтобы сохранить копейки.",
            "Прочитай количество товаров через int(input()).",
            "Умножь цену на количество и сохрани total.",
            "Выведи общую стоимость.",
        ),
        parts=(
            ("float(input())", "Преобразует строку цены в дробное число."),
            ("int(input())", "Преобразует строку количества в целое число."),
            ("*", "Умножает цену одного товара на количество."),
            ("total", "Переменная для общей стоимости покупки."),
        ),
        common_mistake="Если прочитать цену через int(), дробная часть будет потеряна. Для цены используй float().",
    ),
    "project-password": LessonGuide(
        explanation="len(password) считает символы. Условие сравнивает длину с минимумом 8 и выбирает сообщение в одной из двух веток.",
        example_code='password = input()\nif len(password) >= 8:\n    print("Пароль подходит")\nelse:\n    print("Слишком короткий пароль")',
        example_input="python123",
        example_output="Пароль подходит",
        steps=(
            "Считай пароль как строку — преобразовывать его в число не нужно.",
            "Проверь len(password) >= 8.",
            "Внутри if выведи сообщение о подходящем пароле.",
            "В else сообщи, что короткий пароль нужно удлинить.",
        ),
        parts=(
            ("len(...) ", "Возвращает число символов строки."),
            (">= 8", "Проверяет, достигнута ли минимальная длина."),
            ("if", "Выполняет ветку при истинном сравнении."),
            ("else", "Выполняет альтернативную ветку для короткого пароля."),
        ),
        common_mistake="Не сравнивай сам пароль с числом 8. Сначала посчитай символы: len(password) >= 8.",
    ),
    "project-quiz": LessonGuide(
        explanation="Викторина читает ответ игрока и сравнивает его с правильной строкой. strip() убирает пробелы вокруг ответа; if/else показывает разные сообщения.",
        example_code='answer = input().strip()\nif answer == "42":\n    print("Верно!")\nelse:\n    print("Попробуй ещё раз")',
        example_input="42",
        example_output="Верно!",
        steps=(
            "Задай вопрос в комментарии или сообщении программы.",
            "Прочитай ответ и очисти края методом strip().",
            'Сравни ответ с текстом "42" через ==.',
            "Добавь сообщение для правильного ответа и другое для ошибки.",
        ),
        parts=(
            ("input()", "Получает ответ игрока."),
            ("strip()", "Удаляет пробелы в начале и конце строки."),
            ("==", "Сравнивает ответ с правильным значением."),
            ("if/else", "Выбирает, какое сообщение показать."),
        ),
        common_mistake='Ответ input() — это текст. Сравнивай его с "42", а не с числом 42.',
    ),
    "project-discount": LessonGuide(
        explanation="Скидка применяется только при достаточной сумме. 10% от цены — одна десятая; после скидки остаётся 90%, поэтому можно умножить сумму на 0.9.",
        example_code="total = float(input())\nif total >= 1000:\n    total = total * 0.9\nprint(total)",
        example_input="1200",
        example_output="1080.0",
        steps=(
            "Прочитай сумму как float, чтобы программа работала и с дробными ценами.",
            "Проверь, достигла ли сумма 1000.",
            "Только внутри if умножь total на 0.9.",
            "После условия выведи итог в обоих случаях.",
        ),
        parts=(
            (">= 1000", "Условие для получения скидки."),
            ("0.9", "Доля цены после скидки 10%: остаётся 90%."),
            ("отступ", "Показывает, что пересчёт цены делается только при выполнении if."),
            ("print(total)", "Показывает изменённую или исходную сумму."),
        ),
        common_mistake="Если поставить print(total) только внутрь if, при покупке меньше 1000 программа ничего не покажет. Выведи итог после блока условия.",
    ),
}

LESSON_GUIDES.update(_EXTRA_GUIDES)


LESSON_BY_ID = {lesson.id: lesson for lesson in LESSONS}


MAX_RUNTIME_SECONDS = 4
MAX_SOURCE_CHARACTERS = 20_000
MAX_INPUT_BYTES = 16_000
MAX_OUTPUT_BYTES = 24_000
_OUTPUT_LIMIT_MESSAGE = "\n\n[Вывод остановлен: достигнут лимит 24 КБ.]\n"


def run_python(source: str, stdin: str = "") -> RunResult:
    """Запускает код отдельным процессом с таймаутом и ограничением вывода.

    Это не полноценная песочница: ученический код всё ещё запускается с правами
    текущего пользователя. В приложении и README это явно отмечено.
    """
    if len(source) > MAX_SOURCE_CHARACTERS:
        return RunResult(
            "Код слишком длинный для одного запуска. Сократи его до 20 000 символов.",
            returncode=1,
        )

    input_bytes = stdin.encode("utf-8", errors="replace")
    if len(input_bytes) > MAX_INPUT_BYTES:
        return RunResult(
            "Слишком много входных данных. Используй не больше 16 КБ.",
            returncode=1,
        )

    captured = bytearray()
    output_limited = threading.Event()
    process: subprocess.Popen[bytes] | None = None
    reader_thread: threading.Thread | None = None
    writer_thread: threading.Thread | None = None
    timed_out = False

    try:
        with tempfile.TemporaryDirectory(prefix="python-start-") as work_dir:
            script_path = Path(work_dir) / "lesson.py"
            script_path.write_text(source, encoding="utf-8")

            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            if getattr(sys, "frozen", False):
                # В .exe нельзя передать скрипт обычному python.exe: sys.executable — это
                # само приложение. Запускаем его второй раз в скрытом worker-режиме.
                command = [sys.executable, "--python-start-worker", str(script_path)]
            else:
                command = [sys.executable, "-I", "-X", "utf8", str(script_path)]
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=work_dir,
                creationflags=creationflags,
                bufsize=0,
            )

            def drain_output() -> None:
                assert process is not None and process.stdout is not None
                while True:
                    chunk = process.stdout.read(4096)
                    if not chunk:
                        break
                    remaining = MAX_OUTPUT_BYTES - len(captured)
                    if remaining > 0:
                        captured.extend(chunk[:remaining])
                    if len(chunk) > max(remaining, 0):
                        if not output_limited.is_set():
                            output_limited.set()
                            captured.extend(_OUTPUT_LIMIT_MESSAGE.encode("utf-8"))
                            try:
                                process.kill()
                            except OSError:
                                pass

            def send_input() -> None:
                assert process is not None and process.stdin is not None
                try:
                    process.stdin.write(input_bytes)
                    process.stdin.flush()
                except (BrokenPipeError, OSError):
                    pass
                finally:
                    try:
                        process.stdin.close()
                    except OSError:
                        pass

            reader_thread = threading.Thread(target=drain_output, daemon=True)
            writer_thread = threading.Thread(target=send_input, daemon=True)
            reader_thread.start()
            writer_thread.start()

            try:
                process.wait(timeout=MAX_RUNTIME_SECONDS)
            except subprocess.TimeoutExpired:
                timed_out = True
                process.kill()
                process.wait(timeout=2)

            writer_thread.join(timeout=0.2)
            reader_thread.join(timeout=1.5)
            if process.stdout is not None:
                process.stdout.close()
            returncode = process.returncode if process.returncode is not None else 1

    except (OSError, subprocess.SubprocessError) as exc:
        if process is not None and process.poll() is None:
            try:
                process.kill()
                process.wait(timeout=1)
            except (OSError, subprocess.SubprocessError):
                pass
        return RunResult(
            f"Не удалось запустить Python: {exc}",
            returncode=1,
        )

    output = captured.decode("utf-8", errors="replace")
    return RunResult(
        output=output,
        returncode=returncode,
        timed_out=timed_out,
        output_limited=output_limited.is_set(),
    )


_NODE_HINTS = {
    "If": "Добавь условие if / else.",
    "For": "Добавь цикл for, чтобы повторить действие.",
    "List": "Создай список в квадратных скобках, например [4, 7, 2, 9].",
    "FunctionDef": "Определи функцию с помощью def.",
    "Return": "Верни результат из функции с помощью return.",
    "BinOp": "Добавь математическое выражение.",
    "While": "Добавь цикл while и проверь, что счётчик меняется внутри цикла.",
    "Dict": "Создай словарь в фигурных скобках из пар ключ: значение.",
    "Subscript": "Обратись к символу или значению коллекции через квадратные скобки.",
}
_CALL_HINTS = {
    "input": "Прочитай данные с помощью input().",
    "print": "Покажи ответ с помощью print().",
    "range": "Используй range(), чтобы получить последовательность чисел.",
    "sum": "Используй sum(), чтобы сложить элементы списка.",
    "greet": "Вызови свою функцию greet().",
    "int": "Преобразуй ввод в целое число через int(input()).",
    "float": "Преобразуй ввод в дробное число через float(input()).",
    "len": "Используй len(), чтобы узнать длину текста или списка.",
    "append": "Добавь элемент методом списка append(...).",
}
_OPERATOR_HINTS = {
    "Add": "Добавь оператор сложения +.",
    "Mult": "Добавь оператор умножения *.",
    "Div": "Добавь оператор деления /.",
    "FloorDiv": "Используй // для деления нацело.",
    "Mod": "Используй % для получения остатка от деления.",
    "LtE": "Используй <=, чтобы проверить верхнюю границу счётчика.",
    "And": "Соедини оба условия оператором and.",
    "Eq": "Используй == для сравнения двух значений.",
    "GtE": "Сравни возраст с помощью оператора >=.",
}


def _called_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _assignment_targets(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
            targets = [node.target]
        else:
            continue
        for target in targets:
            names.update(child.id for child in ast.walk(target) if isinstance(child, ast.Name))
    return names


def _operator_names(tree: ast.AST) -> set[str]:
    operators: set[str] = set()
    for node in ast.walk(tree):
        operator = getattr(node, "op", None)
        if operator is not None:
            operators.add(type(operator).__name__)
        for operator in getattr(node, "ops", ()):
            operators.add(type(operator).__name__)
    return operators


_LATIN_CYRILLIC_LOOKALIKES = str.maketrans(
    {
        "A": "А",
        "a": "а",
        "B": "В",
        "C": "С",
        "c": "с",
        "E": "Е",
        "e": "е",
        "H": "Н",
        "K": "К",
        "k": "к",
        "M": "М",
        "m": "м",
        "O": "О",
        "o": "о",
        "P": "Р",
        "p": "р",
        "T": "Т",
        "X": "Х",
        "x": "х",
        "Y": "У",
        "y": "у",
    }
)


def _normalize_output_for_comparison(output: str) -> str:
    output = unicodedata.normalize("NFKC", output).replace("\r\n", "\n").replace("\r", "\n")
    output = "".join(character for character in output if unicodedata.category(character) != "Cf")
    output = "\n".join(line.rstrip(" \t") for line in output.split("\n")).rstrip("\n")
    return output


def _outputs_match(actual: str, expected: str) -> bool:
    actual = _normalize_output_for_comparison(actual)
    expected = _normalize_output_for_comparison(expected)
    if actual == expected:
        return True

    contains_cyrillic = any("\u0400" <= character <= "\u052F" for character in expected)
    if contains_cyrillic:
        if actual.translate(_LATIN_CYRILLIC_LOOKALIKES) == expected.translate(
            _LATIN_CYRILLIC_LOOKALIKES
        ):
            return True

    # Для дробного результата 77 и 77.0 считаются равными.
    if "\n" not in actual and "\n" not in expected:
        try:
            left, right = float(actual), float(expected)
        except ValueError:
            return False
        return math.isfinite(left) and math.isfinite(right) and math.isclose(
            left, right, rel_tol=1e-9, abs_tol=1e-9
        )
    return False


def _normalize_age_message(output: str) -> str:
    """Сводит регистр, ё/е, пробелы и пунктуацию к удобному виду."""
    normalized = unicodedata.normalize("NFKC", output).casefold().replace("ё", "е")
    normalized = re.sub(r"[^\w\s]", " ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _age_message_kind(output: str) -> str | None:
    normalized = _normalize_age_message(output)
    negative_phrases = (
        "запрещ",
        "нельзя",
        "отказ",
        "недоступ",
        "не доступ",
        "не разреш",
        "не допущ",
        "не допуска",
        "не вход",
        "не проход",
        "не пуск",
        "не впуск",
        "не мож",
        "не пропуск",
        "недопуст",
        "воспрещ",
        "отклон",
        "несовершеннолет",
        "пока рано",
        "рано",
        "позже",
        "закрыт",
        "невозмож",
        "denied",
        "not allowed",
        "access denied",
        "blocked",
        "no entry",
    )
    if any(phrase in normalized for phrase in negative_phrases):
        return "deny"
    if set(normalized.split()) & {"нет", "no"}:
        return "deny"

    positive_phrases = (
        "разреш",
        "доступ",
        "можно",
        "допущ",
        "допуска",
        "проход",
        "впущ",
        "входи",
        "войти",
        "добро пожал",
        "совершеннолет",
        "взросл",
        "открыт",
        "welcome",
        "allowed",
        "access granted",
        "enter",
    )
    if any(phrase in normalized for phrase in positive_phrases):
        return "allow"
    if set(normalized.split()) & {"да", "yes", "ok", "okay"}:
        return "allow"
    return None


def _check_age_gate(
    source: str,
    tree: ast.AST,
    runner: Callable[[str, str], RunResult],
) -> CheckResult:
    if not any(isinstance(node, ast.If) and node.orelse for node in ast.walk(tree)):
        return CheckResult(False, "Добавь ветку else: в ней должна быть команда для возраста меньше 18 лет.")

    outputs: list[tuple[int, str]] = []
    for age in (18, 17):
        result = runner(source, f"{age}\n")
        if result.timed_out:
            return CheckResult(False, "Программа выполнялась слишком долго. Проверь условие и циклы.", result)
        if result.output_limited:
            return CheckResult(False, "Слишком много вывода. Проверь, не печатает ли цикл без остановки.", result)
        if result.returncode != 0:
            return CheckResult(False, "Python нашёл ошибку при запуске. Посмотри подробности в окне результата.", result)
        outputs.append((age, result.output.strip()))

    adult_output = outputs[0][1]
    underage_output = outputs[1][1]
    combined = RunResult(
        output=(
            "Проверка двух случаев:\n"
            f"Возраст 18 → {adult_output or '(ничего не выведено)'}\n\n"
            f"Возраст 17 → {underage_output or '(ничего не выведено)'}"
        ),
        returncode=0,
    )
    adult_normalized = _normalize_age_message(adult_output)
    underage_normalized = _normalize_age_message(underage_output)
    if not adult_normalized or not underage_normalized:
        return CheckResult(False, "Добавь понятный вывод и в ветку if, и в ветку else.", combined)
    if adult_normalized == underage_normalized:
        return CheckResult(
            False,
            "Для 18 и 17 лет получился одинаковый ответ. Ветви if и else должны давать разные ответы.",
            combined,
        )
    if _age_message_kind(adult_output) == "deny":
        return CheckResult(
            False,
            "Для возраста 18 ответ звучит как запрет. В этой ветке должно быть разрешение.",
            combined,
        )
    if _age_message_kind(underage_output) == "allow":
        return CheckResult(
            False,
            "Для возраста 17 ответ звучит как разрешение. В ветке else должно быть отказано или сказано, что пока рано.",
            combined,
        )

    return CheckResult(
        True,
        "Зачёт! Ветви дают разные ответы для 18 и 17 лет. Формулировки свободные; ё и е считаются одинаковыми.",
        combined,
    )


def check_solution(
    lesson: Lesson,
    source: str,
    stdin: str,
    runner: Callable[[str, str], RunResult] = run_python,
) -> CheckResult:
    """Проверяет синтаксис, наличие нужных конструкций и результат программы."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        line = exc.lineno or 1
        detail = exc.msg or "проверь синтаксис"
        return CheckResult(False, f"Синтаксическая ошибка в строке {line}: {detail}.")

    node_names = {type(node).__name__ for node in ast.walk(tree)}
    missing_node = next((name for name in lesson.required_nodes if name not in node_names), None)
    if missing_node:
        return CheckResult(False, _NODE_HINTS.get(missing_node, "Добавь нужную конструкцию Python."))

    if lesson.required_if_count:
        if_count = sum(isinstance(node, ast.If) for node in ast.walk(tree))
        if if_count < lesson.required_if_count:
            return CheckResult(False, "Добавь ещё одну ветку elif, чтобы обработать все варианты.")

    calls = {
        name
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        if (name := _called_name(node.func)) is not None
    }
    missing_call = next((name for name in lesson.required_calls if name not in calls), None)
    if missing_call:
        return CheckResult(False, _CALL_HINTS.get(missing_call, f"Добавь вызов {missing_call}()."))

    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    missing_name = next((name for name in lesson.required_names if name not in names), None)
    if missing_name:
        return CheckResult(False, f"Используй переменную {missing_name} в коде.")

    assignments = _assignment_targets(tree)
    missing_assignment = next(
        (name for name in lesson.required_assignments if name not in assignments), None
    )
    if missing_assignment:
        return CheckResult(False, f"Создай переменную {missing_assignment} и присвой ей значение.")

    operators = _operator_names(tree)
    missing_operator = next(
        (name for name in lesson.required_operators if name not in operators), None
    )
    if missing_operator:
        return CheckResult(
            False,
            _OPERATOR_HINTS.get(missing_operator, "Проверь математическое выражение."),
        )

    if lesson.semantic_check == "age_gate":
        return _check_age_gate(source, tree, runner)

    test_inputs = (stdin, *lesson.additional_test_inputs)
    successful_runs: list[tuple[str, str]] = []
    last_result: RunResult | None = None
    for index, test_input in enumerate(test_inputs):
        expected = lesson.expected_for_input(test_input)
        if expected is None:
            return CheckResult(False, "Проверь входные данные: для этого задания нужны значения из примера.")

        result = runner(source, test_input)
        last_result = result
        if result.timed_out:
            return CheckResult(False, "Программа выполнялась слишком долго. Проверь, не получился ли бесконечный цикл.", result)
        if result.output_limited:
            return CheckResult(False, "Слишком много вывода. Проверь, не печатает ли цикл без остановки.", result)
        if result.returncode != 0:
            return CheckResult(False, "Python нашёл ошибку при запуске. Посмотри подробности в окне результата.", result)
        if not _outputs_match(result.output, expected):
            input_label = test_input.strip().replace("\r\n", "\n").replace("\n", " / ")
            input_label = input_label or "без ввода"
            case_label = (
                f"вводе {input_label}"
                if index == 0
                else f"дополнительном тесте с вводом {input_label}"
            )
            actual = result.output.rstrip("\r\n")
            details = RunResult(
                output=(
                    f"Проверка не пройдена при {case_label}.\n"
                    f"Ввод: {input_label}\n"
                    f"Ожидалось: {expected!r}\n"
                    f"Получено: {actual!r}"
                ),
                returncode=result.returncode,
            )
            return CheckResult(
                False,
                f"Ответ не совпал при {case_label}; ожидание и результат показаны ниже.",
                details,
            )
        successful_runs.append((test_input, result.output.strip()))

    if len(successful_runs) == 1:
        combined_result = last_result
    else:
        reports = []
        for index, (test_input, output) in enumerate(successful_runs, start=1):
            input_label = test_input.strip() or "без ввода"
            reports.append(f"Пример {index} · ввод: {input_label}\\n{output}")
        combined_result = RunResult(
            output="Проверены разные варианты ввода:\\n\\n" + "\\n\\n".join(reports),
            returncode=0,
        )

    count_text = f" Проверено вариантов: {len(successful_runs)}." if len(successful_runs) > 1 else ""
    return CheckResult(
        True,
        f"Отлично! Задание выполнено — урок пройден.{count_text}",
        combined_result,
    )
